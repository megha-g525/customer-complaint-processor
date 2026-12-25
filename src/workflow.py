import asyncio
import logging
from google import genai
from google.genai import types
from src.schemas import ExtractedComplaintData

logger = logging.getLogger(__name__)

PRIMARY_MODEL = "gemini-3.5-flash-lite"
FALLBACK_MODEL = "gemini-3.1-flash-lite"


async def call_gemini_with_retry(
    client: genai.Client,
    contents: str,
    config: types.GenerateContentConfig,
    max_retries: int = 3,
):
    models_to_try = [PRIMARY_MODEL, PRIMARY_MODEL, FALLBACK_MODEL]

    for attempt in range(max_retries):
        model_id = models_to_try[attempt]
        try:
            return await client.aio.models.generate_content(
                model=model_id,
                contents=contents,
                config=config,
            )
        except Exception as exc:
            transient = any(code in str(exc) for code in ("503", "429", "UNAVAILABLE"))
            if transient and attempt < max_retries - 1:
                delay = 3 * (attempt + 1)
                logger.warning(
                    "Transient error on %s, retrying in %ds with %s",
                    model_id,
                    delay,
                    models_to_try[attempt + 1],
                )
                await asyncio.sleep(delay)
            else:
                raise


async def extract_structured_data(
    client: genai.Client, document_text: str
) -> ExtractedComplaintData:
    prompt = (
        "Extract customer case fields strictly from the document below. "
        "Use 'Not provided' or 'None' if a detail is missing; do not guess.\n\n"
        f"{document_text}"
    )
    response = await call_gemini_with_retry(
        client=client,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ExtractedComplaintData,
            temperature=0.0,
        ),
    )
    return ExtractedComplaintData.model_validate_json(response.text)


async def generate_customer_email(
    client: genai.Client, document_text: str, extracted: ExtractedComplaintData
) -> str:
    greeting = (
        f"Dear {extracted.customer_name},"
        if extracted.customer_name != "Not provided"
        else "Dear Valued Customer,"
    )
    prompt = (
        f"Draft a polite customer support reply starting with '{greeting}'. "
        "Summarize the reported issue and state the current status/resolution using only the verified facts below. "
        "Do not invent timelines, refunds, or policy details not present in the source text. "
        "Always end the email with a blank line followed by:\n"
        "Best regards,\n"
        "Customer Support Team\n\n"
        f"Extracted Fields:\n{extracted.model_dump_json(indent=2)}\n\n"
        f"Source Document:\n{document_text}"
    )
    response = await call_gemini_with_retry(
        client=client,
        contents=prompt,
        config=types.GenerateContentConfig(temperature=0.2),
    )
    email_text = response.text.strip()

    # Guarantee consistent sign-off if omitted by the model
    if "Customer Support Team" not in email_text:
        email_text = f"{email_text}\n\nBest regards,\nCustomer Support Team"

    return email_text


async def generate_management_summary(
    client: genai.Client, document_text: str, extracted: ExtractedComplaintData
) -> str:
    prompt = (
        "Write a brief internal case summary in Markdown using these exact 5 headings:\n"
        "### Case Overview\n"
        "### Key Issue\n"
        "### Action Taken\n"
        "### Current Status\n"
        "### Recommended Next Action\n\n"
        "For the first 4 sections, rely strictly on the verified facts in the extracted fields and document text. "
        "For '### Recommended Next Action', always provide 1-2 concrete, actionable next steps for the internal "
        "support or operations team based on the case status, category, and escalation flag (never write 'None specified').\n\n"
        f"Extracted Fields:\n{extracted.model_dump_json(indent=2)}\n\n"
        f"Source Document:\n{document_text}"
    )
    response = await call_gemini_with_retry(
        client=client,
        contents=prompt,
        config=types.GenerateContentConfig(temperature=0.2),
    )
    return response.text.strip()


async def run_document_pipeline(
    client: genai.Client, document_text: str
) -> tuple[ExtractedComplaintData, str, str]:
    extracted = await extract_structured_data(client, document_text)
    email_text, summary_text = await asyncio.gather(
        generate_customer_email(client, document_text, extracted),
        generate_management_summary(client, document_text, extracted),
    )
    return extracted, email_text, summary_text