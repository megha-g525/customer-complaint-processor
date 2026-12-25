import asyncio
import csv
import logging
import os
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from src.ingestion import SUPPORTED_EXTENSIONS, extract_text_from_file
from src.workflow import run_document_pipeline

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"
STRUCTURED_DIR = OUTPUT_DIR / "structured_data"
EMAILS_DIR = OUTPUT_DIR / "customer_emails"
SUMMARIES_DIR = OUTPUT_DIR / "case_summaries"
FINAL_CSV_PATH = OUTPUT_DIR / "final_report.csv"


def setup_directories() -> None:
    for folder in (DATA_DIR, OUTPUT_DIR, STRUCTURED_DIR, EMAILS_DIR, SUMMARIES_DIR):
        folder.mkdir(parents=True, exist_ok=True)


async def process_file(client: genai.Client, file_path: Path) -> dict:
    logger.info("Processing %s", file_path.name)
    stem = file_path.stem

    try:
        raw_text = await asyncio.to_thread(extract_text_from_file, file_path)
        if not raw_text:
            raise ValueError("No extractable text found in document.")
    except Exception as exc:
        logger.error("Failed to read %s: %s", file_path.name, exc)
        return {
            "source_file": file_path.name,
            "processing_status": f"FAILED_INGESTION: {exc}",
        }

    try:
        extracted, email_body, summary_md = await run_document_pipeline(client, raw_text)

        (STRUCTURED_DIR / f"{stem}.json").write_text(
            extracted.model_dump_json(indent=2), encoding="utf-8"
        )
        (EMAILS_DIR / f"{stem}_email.txt").write_text(email_body, encoding="utf-8")
        (SUMMARIES_DIR / f"{stem}_summary.md").write_text(summary_md, encoding="utf-8")

        logger.info("Completed %s (%s)", file_path.name, extracted.overall_case_status)

        return {
            "source_file": file_path.name,
            "processing_status": "SUCCESS",
            **extracted.model_dump(),
        }
    except Exception as exc:
        logger.error("Pipeline error on %s: %s", file_path.name, exc)
        return {
            "source_file": file_path.name,
            "processing_status": f"FAILED_WORKFLOW: {exc}",
        }


def write_final_csv(rows: list[dict]) -> None:
    fieldnames = [
        "source_file",
        "processing_status",
        "customer_name",
        "email",
        "phone_number",
        "complaint_category",
        "issue_description",
        "resolution_provided",
        "complaint",
        "escalation_required",
        "supporting_document_available",
        "overall_case_status",
    ]
    with FINAL_CSV_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


async def main() -> None:
    load_dotenv(BASE_DIR / ".env")
    if not os.getenv("GEMINI_API_KEY"):
        logger.error("Missing GEMINI_API_KEY in environment or .env file.")
        return

    client = genai.Client()
    setup_directories()

    files = sorted(
        f for f in DATA_DIR.iterdir()
        if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS
    )
    if not files:
        logger.warning("No eligible documents found in %s", DATA_DIR)
        return

    logger.info("Processing batch of %d document(s)", len(files))
    semaphore = asyncio.Semaphore(2)

    async def bounded_task(fp: Path) -> dict:
        async with semaphore:
            return await process_file(client, fp)

    results = await asyncio.gather(*(bounded_task(f) for f in files))
    write_final_csv(results)
    logger.info("Saved consolidated report to %s", FINAL_CSV_PATH)


if __name__ == "__main__":
    asyncio.run(main())