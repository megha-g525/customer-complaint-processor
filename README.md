# AI Customer Complaint & Case Processing System

## Problem Statement

Customer support teams frequently receive large volumes of complaints saved across different file types. Going through every file manually to extract details, create internal case summaries, build structured JSON files, draft customer reply emails, and compile a consolidated final report takes hours of repetitive work and easily leads to delays or inconsistent data.

## Solution Overview

The AI customer complaint and case processing system solves the above mentioned problem statement. It receives customer complaint documents from a local data folder. The documents can be .txt, .pdf or .docx files. It then reads the complaint documents and processes them in batch using Gemini and Pydantic. For each file, it extracts the case details into JSON, saves a reply email draft and a short internal case summary, and generates a consolidated final CSV report. It also handles basic file-level errors gracefully.

## Architecture Diagram

![AI Customer Complaint & Case Processing System Architecture & Data Flow](docs/architecture.png)

<details>
<summary>View editable Mermaid flow diagram</summary>

```mermaid
%%{init: {'flowchart': {'curve': 'linear'}}}%%
flowchart TD
    A["data/ folder<br/>(.pdf, .docx, .txt)"] --> B["1. Reading the files<br/>(src/ingestion.py)"]
    B -->|valid text| C
    B -->|invalid / empty| ERR["Log error & record<br/>FAILED_INGESTION"]

    subgraph AI["4. Retry & Fallback Wrapper — src/workflow.py (429/503: gemini-3.5-flash-lite → gemini-3.1-flash-lite)"]
        direction TB
        C["2. Extracting case details<br/>(src/schemas.py, Gemini temp=0.0)"] -->|JSON| D["3. Parallel Write-ups<br/>asyncio.gather()"]
        D --> E["Customer reply email<br/>(verified facts only)"]
        D --> F["Internal case summary<br/>(5-section Markdown)"]
    end

    C -->|JSON| G["5. Saving the outputs & batch report<br/>(main.py — asyncio.Semaphore(2))"]
    E -->|email| G
    F -->|summary| G
    ERR --> G

    G --> H["output/ folder<br/>(structured_data, customer_emails, case_summaries)"]
    G --> I["output/final_report.csv"]
```

</details>

## How It Works

1. **Reading the files (`src/ingestion.py`):** Loads `.pdf`, `.docx`, and `.txt` files from the `data` folder. If a file is empty or unreadable, the error is logged and the script moves on to the next one.

2. **Extracting case details (`src/schemas.py`, `src/workflow.py`):** Sends the extracted text to Gemini (`temperature=0.0`) using a Pydantic schema to capture customer details, complaint category, escalation flags, and case status.

3. **Generating the write-ups (`src/workflow.py`):** Runs two Gemini calls in parallel via `asyncio.gather()`:
   - **Customer reply email:** Drafts a polite customer response email using only the verified facts from the original complaint.
   - **Internal case summary:** Creates a structured Markdown summary covering Case Overview, Key Issue, Action Taken, Current Status, and Recommended Next Action.

4. **Handling API retries & fallback (`src/workflow.py`):** Wraps all Gemini calls in steps 2 and 3 with a retry handler that waits and retries on temporary rate limits or server spikes (`429`/`503`), automatically falling back from `gemini-3.5-flash-lite` to `gemini-3.1-flash-lite` if needed.

5. **Saving the outputs (`main.py`):** Saves each case's JSON record, email draft, and summary into the `output` folder, then compiles all processed cases into `output/final_report.csv`.

## Technology Stack Used:

- **Python (`3.15.2`) & `asyncio`:** Batch processing, semaphore rate limiting, and concurrent task execution.
- **Google Gemini API (`google-genai`):** Structured JSON extraction and text generation with retries and fallback models.
  - `PRIMARY_MODEL = "gemini-3.5-flash-lite"`
  - `FALLBACK_MODEL = "gemini-3.1-flash-lite"`
- **Pydantic:** Schema enforcement and field validation using Literal enums and field descriptions.
- **`pypdf` & `python-docx`:** Local text extraction from PDF and Word (`.docx`) documents.
- **`csv`, `pathlib`, & `logging`:** File handling, audit logs, and CSV export.
- **`python-dotenv`:** Loads API keys and configuration variables from a `.env` file.

## Project Structure

```text
customer-complaint-processor/
├── data/                        # Customer complaint documents
├── docs/                        # Documentation & architecture diagram
├── myenv/                       # Python virtual environment
├── output/                      # Generated outputs
│   ├── case_summaries/          # Summary of each case (.md)
│   ├── customer_emails/         # Customer email drafts (.txt)
│   ├── structured_data/         # Extracted JSON file per case
│   └── final_report.csv         # Consolidated final report
├── src/
│   ├── __init__.py
│   ├── ingestion.py             # Multi-format text extraction
│   ├── schemas.py               # Pydantic models
│   └── workflow.py              # Async Gemini workflow with retry/fallback logic
├── .env                         # API key configuration
├── main.py                      # Batch runner, logging, CSV export
├── README.md                    # Project documentation
└── requirements.txt             # Python dependencies
```

## Setup Instructions

1. **Clone the repository and navigate to the project folder:**

   ```bash
   git clone <repo-url>
   cd customer-complaint-processor
   ```

   Open the cloned folder in an IDE like VS Code and run the steps below in its terminal.

2. **Create and activate a virtual environment (Windows):** 
   
   ```
   py -m venv myenv
   myenv\Scripts\activate
   ```

   Note: If PowerShell blocks virtual environment activation command with an execution policy error, run below command first and then re-run myenv\Scripts\activate
   ```
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   ```

3. **Install dependencies** 
    
	```
    pip install -r requirements.txt
	```

## Environment Variable Requirements

Create a `.env` file in the root directory of the project (`customer-complaint-processor/.env`) and add your Gemini API key:

```env
GEMINI_API_KEY=your_gemini_api_key_here
```


## How to run the application

Once the above setup steps are completed, follow these steps to run and test `customer-complaint-processor`:

1. **Add customer complaint files to the `data` folder:** Place your customer complaint documents (`.pdf`, `.docx`, or `.txt`) inside the `data/` folder.

   **Note:** Sample complaint documents are already included in the repository's `data/` folder so you can test the workflow with these sample documents.

2. **Run the batch processor:**

   ```bash
   py main.py

3. **Review the generated outputs:**

    Once main.py finishes running, check the output folder for the following files:

    **final_report.csv** — This is a consolidated final report

    **structured_data/** — This folder contains extracted JSON files per case.

    **customer_emails/** — This folder contains draft reply emails (.txt)

    **case_summaries/**  — This folder contains concise summaries for each case (.md)

## Sample Input & Output

You can view sample inputs and generated outputs directly in this repository:

- **Sample inputs:** See the [`data/`](./data) folder for example complaint documents (`.pdf`, `.docx`, and `.txt`).

- **Sample outputs:** See the [`output/`](./output) folder for the generated JSON records, customer email drafts, internal Markdown summaries, and the consolidated [`final_report.csv`](./output/final_report.csv).

## Key design decisions

1. Consistent data extraction: We use temperature=0.0 and Pydantic schemas to keep extracted data consistent and ensure the output follows the expected JSON structure.

2. Parallel generation: asyncio.gather() generates the customer email and internal Markdown summary simultaneously, reducing overall processing time.

3. Rate limiting and retries: asyncio.Semaphore controls concurrent API requests to avoid rate limits. Failed requests are retried, with a fallback from gemini-3.5-flash-lite to gemini-3.1-flash-lite if needed.

4. Fact-based responses: Prompts instruct Gemini to use only details from the original complaint, avoiding unsupported policies, timelines, or refund promises.

## Limitations

1. Limited file format support: The tool currently only accepts .pdf, .docx, and .txt files. Other formats (like images, scanned PDFs, or .xlsx files) are not supported.

2. Draft-only email workflow: Customer email replies are saved locally as .txt files for human review and are not automatically sent through an email server (SMTP/Gmail API).

3. Local file storage only: Inputs and outputs are stored on the local filesystem rather than a cloud bucket or database, which is ideal for batch testing but would need storage integration for production scale.
