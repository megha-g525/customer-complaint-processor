# AI Customer Complaint & Case Processing System

The AI customer complaint and case processing system receives customer complaint documents from a local data/ folder. The documents can be .txt, .pdf or .docx files.It then reads the complaint documents and processes them in batch using Gemini and Pydantic. For each file, it extracts the case details into JSON, saves a reply email draft and a short internal case summary, and generates a consolidated final CSV report. It also handles basic file-level errors gracefully.


## Project Structure

```
customer-complaint-processor/
├── data/                        # Customer complaint documents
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

## Brief explanation of code

1. `src/ingestion.py` reads `.pdf`, `.docx` and `.txt` files from `data` folder. If a file fails to open, it logs the error and skips to the next one.

2. `src/schemas.py` Defines the Pydantic model for the fields extracted from each document. This forces the model to return structured JSON with fixed categories, statuses, and Yes/No flags instead of free-form text.

3. `src/workflow.py` sends the text to Gemini (`temperature=0.0`) using the Pydantic schema in `src/schemas.py` to pull out customer details, complaint category, escalation details, and case status.

 Next, two Gemini calls run in parallel via `asyncio.gather()`:
   - For each complaint, generates a professional polite customer response email draft based on the extracted information.
   - For each complaint, generates a short internal case summary (.md) containing details like Case Overview, Key Issue, Action Taken, Current Status, Recommended Next Action.

5. `main.py` saves each case's JSON, email draft, and summary inside `output/` and combines everything into `output/final_report.csv`.


## Tech Stack Used:

Python (Python 3.15.2) & asyncio: Batch processing, semaphore rate limiting, and concurrent task execution.

Google Gemini API (google-genai): Structured JSON extraction and text generation with retries and fallback models. 
Note: In this project following models are used: 
PRIMARY_MODEL = "gemini-3.5-flash-lite"
FALLBACK_MODEL = "gemini-3.1-flash-lite"

Pydantic: Schema enforcement and field validation (Literal enums and field descriptions).

pypdf & python-docx: Local text extraction from PDF and Word files.

csv, pathlib, & logging: File handling, audit logs, and CSV export.

python-dotenv: Loads environment variables from .env.


## Setup & Installation

1. Clone the repository and create a virtual environment.

clone repo url using below command
git clone <repo-url>

Open the cloned project in an IDE for ex: VS Code 

Open the IDE Terminal and give below command to navigate to customer-complaint-processor directory 
cd customer-complaint-processor

create virtual environment using below command
py -m venv myenv

activate the virtual environment using below command
myenv\Scripts\activate

Note: if myenv\Scripts\activate command gives error then run below command first then followed by virtual environment activation command
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

2. Install dependencies specified in requirements.txt using below command 
pip install -r requirements.txt

3. Configure your API key:
Create a .env file in the root directory and add your API key:
GEMINI_API_KEY=your_gemini_api_key_here

## Steps to run and test the application. (Once all setup and installtion is done follow below steps to run and test the application)

1. In the data folder we need to add the customer complaint documents. This document can be .pdf , .docx or .txt format.

2. Run main.py using below command 
py main.py

3. Once main.py execution is completed the output files will be generated under output folder like below.

final_report.csv — This is a consolidated final report

structured_data/ — This folder contains extracted JSON files per case.

customer_emails/ — This folder contains draft reply emails (.txt)

case_summaries/ — This folder contains concise summaries for each case (.md)


