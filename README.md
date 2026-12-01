# E-Commerce Return & Warranty Assistant

An end-to-end AI chatbot that helps shoppers understand **product return policies, return deadlines, refund timelines, non-returnable items, warranty periods, warranty exclusions, warranty claim procedures, and policy differences across brands**.

The application uses Retrieval-Augmented Generation (RAG): it first retrieves information from uploaded policy documents and then sends only that retrieved evidence to a Groq large language model. It does not rely on fabricated policy knowledge.

> **Safety rule:** The chatbot answers only from uploaded documents. If relevant policy information is not found, it returns exactly:
>
> `Sorry, the uploaded policy documents do not contain enough information to answer this question.`

---

## Table of contents

- [Project overview](#project-overview)
- [Features](#features)
- [Technology stack](#technology-stack)
- [How the RAG workflow works](#how-the-rag-workflow-works)
- [Project structure](#project-structure)
- [Requirements](#requirements)
- [Installation and setup](#installation-and-setup)
- [Groq API key setup](#groq-api-key-setup)
- [Running the application](#running-the-application)
- [Using the application](#using-the-application)
- [API endpoints](#api-endpoints)
- [Testing](#testing)
- [Troubleshooting](#troubleshooting)
- [Security and data notes](#security-and-data-notes)
- [Project demonstration script](#project-demonstration-script)
- [Known limitations](#known-limitations)

---

## Project overview

The project has two components:

1. **Streamlit frontend**  
   Provides the upload form, brand selector, chat interface, recent questions, clear-chat action, source display, and policy comparison interface.

2. **FastAPI backend**  
   Validates uploads, extracts document text, creates embeddings, persists data in ChromaDB, retrieves relevant brand-specific evidence, and calls Groq to generate answers.

The frontend and backend communicate over HTTP. FastAPI is normally available at `http://127.0.0.1:8000`, and Streamlit is normally available at `http://localhost:8501`.

---

## Features

- Upload PDF and UTF-8 TXT policy documents.
- Enter a brand name for each policy.
- Extract text from PDF pages or TXT files.
- Split text into overlapping chunks.
- Generate vectors with Sentence Transformers using `all-MiniLM-L6-v2`.
- Store text, vectors, and metadata in persistent ChromaDB storage.
- Search only within documents belonging to the selected brand.
- Generate Groq answers from retrieved document excerpts.
- Cite source document names and PDF page numbers.
- Return the required fallback when relevant information is unavailable.
- Compare multiple brands without mixing their policy evidence.
- View recent questions.
- Clear chat history.
- Display understandable upload, backend, retrieval, API-key, and Groq errors.

---

## Technology stack

| Component | Technology |
|---|---|
| Frontend | Streamlit |
| Backend API | FastAPI |
| Language | Python 3.11 or newer |
| Language model | Groq API |
| Vector database | ChromaDB |
| Embeddings | Sentence Transformers, `all-MiniLM-L6-v2` |
| PDF extraction | PyMuPDF |
| Text and PDF processing | Python |
| Request and response validation | Pydantic and Pydantic Settings |
| Testing | pytest, FastAPI TestClient |

---

## How the RAG workflow works

```text
Upload PDF or TXT
        |
        v
FastAPI validates the file
        |
        v
PyMuPDF or UTF-8 text decoding extracts text
        |
        v
Text is split into overlapping chunks
        |
        v
Sentence Transformers creates embeddings
        |
        v
ChromaDB stores chunks and metadata
        |
        v
User submits a question and brand
        |
        v
The question is embedded
        |
        v
ChromaDB retrieves relevant brand-specific chunks
        |
        v
Retrieved text is sent as context to Groq
        |
        v
FastAPI returns the grounded answer and source references
```

### Metadata stored with every chunk

Each indexed chunk includes:

- Brand name
- Original source file name
- Document ID
- PDF page number, when available
- Text chunk content
- Embedding vector

TXT documents do not contain PDF page numbers. They are identified by their document name and chunk content.

### Similarity search

The question is converted into an embedding and compared with stored policy chunks. Search is filtered by the requested brand before the closest chunks are selected. The default settings retrieve up to five chunks and use a minimum cosine-similarity score of `0.25`.

### Policy comparison

Policy comparison is not performed by sending evidence for every brand to one model call. The backend handles each brand independently and combines the returned results only for display.

This prevents a policy from one brand being presented as if it came from another brand.

---

## Project structure

```text
E-Commerce Return & Warranty Assistant/
|
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── documents.py          # Upload and brand-list endpoints
│   │   │   └── questions.py          # Ask and compare endpoints
│   │   ├── services/
│   │   │   ├── document_processor.py # PDF/TXT extraction and chunking
│   │   │   ├── embedding_service.py  # Sentence Transformers adapter
│   │   │   ├── ingestion_service.py  # Upload indexing workflow
│   │   │   ├── retrieval_service.py  # Brand-filtered ChromaDB search
│   │   │   ├── llm_service.py        # Groq answer generation
│   │   │   ├── answer_service.py     # Answers, citations, and comparison
│   │   │   └── vector_store.py       # ChromaDB storage and brand listing
│   │   ├── config.py                 # Environment configuration
│   │   ├── main.py                   # FastAPI application
│   │   └── schemas.py                # Pydantic request/response models
│   ├── data/
│   │   ├── uploads/                  # Persisted source files
│   │   └── chroma/                   # Persistent ChromaDB database
│   ├── tests/
│   └── requirements.txt
|
├── frontend/
│   ├── app.py                        # Streamlit interface
│   ├── api_client.py                 # HTTP client for FastAPI
│   └── requirements.txt
|
├── sample-data/
│   ├── example-electronics-policy.txt
│   └── example-outfitters-policy.txt
|
├── .env.example
├── .gitignore
└── README.md
```

The `.env`, virtual environment, uploaded source files, generated ChromaDB data, Python cache files, and test caches should not be committed to Git.

---

## Requirements

Install the following before running the project:

- Windows 10 or Windows 11
- Python 3.11 or newer
- `pip`
- Internet access
- A Groq API key for live answer generation
- Enough disk space to download the embedding model and package dependencies

The Groq key is required for an answer only when relevant policy evidence is found. It is not required to test fallback behavior or run upload/retrieval unit tests.

---

## Installation and setup

### 1. Open the project in a terminal

Open PowerShell and change to the project directory:

```powershell
cd "C:\Users\K SOWJANYA\OneDrive\Desktop\E-Commerce Return & Warranty Assistant"
```

Your path may differ if you cloned or downloaded the project elsewhere.

### 2. Create a virtual environment

```powershell
py -3.11 -m venv .venv
```

If Python 3.11 is unavailable but Python 3.12 or 3.13 is installed, use:

```powershell
python -m venv .venv
```

### 3. Activate the virtual environment

```powershell
.\.venv\Scripts\Activate.ps1
```

PowerShell may block virtual-environment activation. If that happens, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

The prompt should now begin with `(.venv)`.

### 4. Upgrade pip

```powershell
python -m pip install --upgrade pip
```

### 5. Install backend dependencies

```powershell
python -m pip install -r backend\requirements.txt
```

### 6. Install frontend dependencies

```powershell
python -m pip install -r frontend\requirements.txt
```

Installing the first set of dependencies can take several minutes. The embedding model is downloaded separately the first time embeddings are generated.

---

## Groq API key setup

### 1. Create or open your Groq account

Obtain an API key from Groq Console.

### 2. Create the environment file

From the project root:

```powershell
Copy-Item .env.example .env
```

### 3. Edit `.env`

Add the key without quotes:

```dotenv
GROQ_API_KEY=gsk_your_actual_key_here
GROQ_MODEL=openai/gpt-oss-20b
```

The model name should match a model available to your Groq account. Use Groq Console or documentation to confirm the current model identifier if the configured model is unavailable.

### 4. Keep the key private

- Never commit `.env`.
- Never place the key directly in Python files.
- Never paste the key into chat messages or screenshots.
- `.gitignore` contains `.env`, but verify that it is not staged before committing.

To confirm that Git ignores it:

```powershell
git check-ignore .env
```

---

## Running the application

You need two PowerShell terminals.

### Terminal 1: Start FastAPI

Activate the environment if needed:

```powershell
cd "C:\Users\K SOWJANYA\OneDrive\Desktop\E-Commerce Return & Warranty Assistant"
.\.venv\Scripts\Activate.ps1
python -m uvicorn backend.app.main:app --reload
```

FastAPI will normally run at:

```text
http://127.0.0.1:8000
```

Open the interactive API documentation at:

```text
http://127.0.0.1:8000/docs
```

Verify the health endpoint:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

### Terminal 2: Start Streamlit

Open another PowerShell window:

```powershell
cd "C:\Users\K SOWJANYA\OneDrive\Desktop\E-Commerce Return & Warranty Assistant"
.\.venv\Scripts\Activate.ps1
python -m streamlit run frontend\app.py
```

Open Streamlit in the browser:

```text
http://localhost:8501
```

Streamlit should show the backend connection status from `/health`. Stop either application with `Ctrl+C`.

---

## Using the application

### Upload one or more policy documents

1. Open the Streamlit sidebar.
2. Select a PDF or TXT file.
3. Enter the exact brand name, such as `Example Electronics`.
4. Select **Upload and index**.
5. Wait for extraction, embedding, and indexing to complete.

Supported formats:

- `.pdf`
- `.txt`

The maximum upload size is 20 MiB.

TXT files must be UTF-8 encoded. PDFs must contain selectable text. A scanned-image PDF with no embedded text will require OCR before it can be used.

### Ask a policy question

1. Open the **Policy chat** tab.
2. Select a brand.
3. Ask a question such as:
   - “What is the return period?”
   - “How long does it take to receive a refund?”
   - “Which products are not returnable?”
   - “What is the warranty period?”
   - “What does the warranty exclude?”
   - “How do I make a warranty claim?”
4. Review the answer and source document reference.

The brand selector prevents a policy from another brand from being used as retrieved evidence.

### Compare brand policies

1. Upload policies for at least two brands.
2. Open the **Compare brands** tab.
3. Select two to five brands.
4. Enter a question.
5. Select **Compare policies**.

Each brand is queried independently. The interface displays one answer section for each brand.

### Recent questions and clear chat

- Recent questions appear in the sidebar.
- Selecting a recent question reuses the question and its brand.
- **Clear chat** removes messages from the current UI session.
- Uploaded documents are stored separately and are not removed by clearing chat.

---

## API endpoints

### Health check

```http
GET /health
```

Example:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

### List indexed brands

```http
GET /documents/brands
```

### Upload a document

```http
POST /documents/upload
Content-Type: multipart/form-data
```

PowerShell example using the fictional Electronics policy:

```powershell
curl.exe -X POST http://127.0.0.1:8000/documents/upload `
  -F "brand_name=Example Electronics" `
  -F "file=@sample-data\example-electronics-policy.txt"
```

Response fields include:

- `document_id`
- `brand_name`
- `source_document`
- `chunks_indexed`
- `page_numbers`

### Ask one brand

```http
POST /ask
Content-Type: application/json
```

PowerShell example:

```powershell
$body = @{
    brand_name = "Example Electronics"
    question = "What is the return period?"
} | ConvertTo-Json

Invoke-RestMethod `
  -Uri http://127.0.0.1:8000/ask `
  -Method POST `
  -ContentType "application/json" `
  -Body $body
```

Response fields include:

- `brand_name`
- `answer`
- `sources`

Each source contains:

- Brand name
- Source document name
- Page number, when available

### Compare brands

```http
POST /compare
Content-Type: application/json
```

PowerShell example:

```powershell
$body = @{
    question = "Compare the return deadlines"
    brand_names = @("Example Electronics", "Example Outfitters")
} | ConvertTo-Json

Invoke-RestMethod `
  -Uri http://127.0.0.1:8000/compare `
  -Method POST `
  -ContentType "application/json" `
  -Body $body
```

---

## Testing

Run the complete test suite from the project root:

```powershell
python -m pytest backend\tests -q
```

Run Python syntax compilation:

```powershell
python -m compileall -q backend frontend
```

### Test areas

Automated tests should cover:

- FastAPI health response.
- Frontend API client connectivity.
- PDF text extraction and page numbers.
- UTF-8 TXT extraction.
- Unsupported file extensions.
- Empty and oversized files.
- Invalid PDF content.
- Text chunk overlap and chunk metadata.
- ChromaDB persistence.
- Brand-filtered similarity search.
- Missing API key handling.
- Missing evidence fallback.
- Groq prompt grounding.
- Source document and page attribution.
- Separate brand comparison.
- Duplicate comparison-brand validation.
- Clear and understandable API errors.

Model and Groq calls can be mocked in unit tests. This keeps tests fast and avoids requiring API credentials or a large model download.

---

## Troubleshooting

### `GROQ_API_KEY is missing`

Confirm:

1. `.env` exists in the project root.
2. `GROQ_API_KEY` contains a key.
3. The key has no surrounding quotes.
4. The backend was restarted after editing `.env`.

### `Sentence Transformers is not installed`

Install the backend requirements inside the active virtual environment:

```powershell
python -m pip install -r backend\requirements.txt
```

### The embedding model download fails

Check internet access and available disk space. The first embedding call downloads `all-MiniLM-L6-v2`, which can take time.

### `Only PDF and TXT files are supported`

Upload a file with a `.pdf` or `.txt` extension. DOCX, images, CSV, and other formats are not supported by the current implementation.

### `The PDF could not be opened`

Confirm that the file is a real, non-corrupted PDF.

### `No selectable text was found in the PDF`

The PDF is likely scanned or image-based. Convert it using OCR or upload a selectable-text PDF or TXT version.

### Streamlit says the backend is unreachable

Confirm that:

1. FastAPI is running.
2. It is listening on port `8000`.
3. `http://127.0.0.1:8000/health` opens or returns a JSON response.

To use a different backend address:

```powershell
$env:BACKEND_API_URL = "http://127.0.0.1:8000"
python -m streamlit run frontend\app.py
```

On Windows PowerShell, environment variables set this way affect only the current terminal session.

### Port already in use

For FastAPI, use another port:

```powershell
python -m uvicorn backend.app.main:app --reload --port 8001
```

Set the frontend backend URL:

```powershell
$env:BACKEND_API_URL = "http://127.0.0.1:8001"
```

For Streamlit, use another port:

```powershell
python -m streamlit run frontend\app.py --server.port 8502
```

### Windows long-path installation error

For a virtual environment or package installation, use a short project path such as:

```text
C:\Projects\ecommerce-assistant
```

Windows Long Paths can also be enabled in Windows Settings or Group Policy. A local virtual environment is preferred over modifying system-wide policy.

---

## Security and data notes

- Keep `.env` private.
- Do not commit uploaded customer or policy documents if they contain confidential information.
- Generated `.env`, `.venv`, upload data, ChromaDB data, and cache folders are intended to remain local.
- The assistant does not use policy information outside retrieved documents.
- Policy excerpts from uploaded documents should be treated as untrusted input when prompting the model.
- The application should not be exposed publicly without authentication and rate limiting.

---

## Project demonstration script

### 0:00–0:25 — Introduction

“This is an E-Commerce Return & Warranty Assistant built with FastAPI, Streamlit, ChromaDB, Sentence Transformers, and Groq. It answers questions from policy documents that the user uploads.”

### 0:25–0:55 — Upload sample documents

Upload `sample-data\example-electronics-policy.txt` as **Example Electronics**, then upload `sample-data\example-outfitters-policy.txt` as **Example Outfitters**.

Explain that the backend extracts text, creates overlapping chunks, generates embeddings, and stores the metadata in ChromaDB.

### 0:55–1:35 — Ask a grounded question

Select **Example Electronics** and ask:

```text
What is the return period and refund timeline?
```

Explain that the answer comes from retrieved policy chunks and may identify the source document.

### 1:35–2:05 — Compare policies

Open **Compare brands**, choose both brands, and ask:

```text
Compare the return deadlines.
```

Explain that each brand is searched independently to prevent one brand's policy from being mixed with another's.

### 2:05–2:30 — Show safety behavior

Ask a question that is not present in the uploaded policies. The application should return:

```text
Sorry, the uploaded policy documents do not contain enough information to answer this question.
```

Then demonstrate recent questions and clear chat.

---

## Known limitations

- Chat history is currently session memory in Streamlit; it is not persisted across server restarts.
- Scanned PDFs require OCR before text can be extracted.
- TXT files are limited to UTF-8 encoding.
- Retrieval quality depends on chunking, document text quality, and the similarity threshold.
- The embedding model and Groq model require network access and supported dependencies.
- The project is intended as a local or development application unless authentication and production deployment controls are added.
