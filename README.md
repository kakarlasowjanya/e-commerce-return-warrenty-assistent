# E-Commerce Return & Warranty Assistant

A staged Python project for answering shopper questions from uploaded policy
documents using retrieval-augmented generation (RAG). This repository is being
built in verified stages. The complete implementation includes the project
foundation, document ingestion/indexing, brand-filtered grounded answers,
policy comparison, and the Streamlit chat experience.

## Architecture

```text
Streamlit UI
    │ HTTP
    ▼
FastAPI backend
    ├── document extraction (PyMuPDF for PDFs; text decoding for TXT)
    ├── chunking with document, brand, and page metadata
    ├── Sentence Transformers (all-MiniLM-L6-v2) embeddings
    ├── ChromaDB storage and similarity retrieval
    └── Groq generation using retrieved context only
```

For PDF files, source metadata can include page numbers. TXT files do not have
pages, so their references will identify the source document and text chunk.
Policy comparison will retrieve evidence separately for each brand to avoid
mixing policies. If retrieved evidence is insufficient, the assistant will use
the required fallback:

> Sorry, the uploaded policy documents do not contain enough information to answer this question.

## Development stages

1. **Foundation (complete):** folder structure, secure environment
   configuration, sample policy files, a FastAPI health endpoint, and a
   Streamlit connectivity screen.
2. **Document ingestion (complete):** PDF/TXT upload and validation, extraction,
   overlapping chunks with page metadata, embeddings, and ChromaDB indexing.
3. **Grounded answers (complete):** brand-filtered similarity search, Groq
   responses, source citations, missing-evidence fallback, and brand-separated
   comparison.
4. **Complete user experience (complete):** upload/chat/comparison interface,
   chat history, clear-chat/recent questions, error handling, tests, setup
   guide, and demonstration script.

## Requirements

- Python 3.11 or newer
- A Groq API key for the answer-generation stage
- Internet access the first time the sentence-transformer model is downloaded

The sample policies are fictional and are only intended for testing.

## Install

Open PowerShell in the project root:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt
python -m pip install -r frontend\requirements.txt
```

Copy `.env.example` to `.env` in the project root and set `GROQ_API_KEY` to your
Groq API key. Keep `.env` private; it is excluded from Git. Never paste the API
key into source code or commit it.

## Run the backend and frontend

Start the backend in one PowerShell terminal from the project root:

```powershell
python -m uvicorn backend.app.main:app --reload
```

Open a second terminal in the project root and start Streamlit:

```powershell
python -m streamlit run frontend\app.py
```

The UI reports whether it can reach `http://127.0.0.1:8000/health`. The backend
accepts PDF and UTF-8 TXT files at `POST /documents/upload`; include a
`brand_name` form field. For example, from the project root:

```powershell
curl.exe -X POST http://127.0.0.1:8000/documents/upload `
  -F "brand_name=Example Electronics" `
  -F "file=@sample-data\example-electronics-policy.txt"
```

Ask a question for one brand with `POST /ask`:

```powershell
curl.exe -X POST http://127.0.0.1:8000/ask `
  -H "Content-Type: application/json" `
  -d '{\"brand_name\":\"Example Electronics\",\"question\":\"What is the return period?\"}'
```

Compare brands with `POST /compare`. Each brand is retrieved and answered
independently, and the response has one answer and source list per brand. Groq
is called only if relevant policy evidence is found. If there is no relevant
source, the API returns the required insufficient-information response without
calling Groq.

Retrieval uses `RETRIEVAL_TOP_K` (default `5`) and
`MINIMUM_SIMILARITY_SCORE` (default `0.25`, cosine similarity). These values
can be adjusted in `.env` if testing shows retrieval is too strict or
permissive for the uploaded policies.

The first successful upload downloads the `all-MiniLM-L6-v2` embedding model,
which requires internet access and may take a few minutes. The backend accepts
files up to 20 MiB, stores uploaded source files in `backend\data\uploads`, and
persists ChromaDB data in `backend\data\chroma`. Both generated-data folders are
excluded from Git. To use a different backend address, set `BACKEND_API_URL` in
the environment where Streamlit is started.

## Run tests

From the project root:

```powershell
python -m pytest backend\tests -q
```

The automated tests cover health/API connectivity, PDF/TXT extraction, invalid
uploads, chunking, ChromaDB metadata and retrieval, brand isolation, missing
evidence, source citations, comparison boundaries, and frontend API error
handling. Model and Groq calls are mocked in tests so the suite does not require
an API key or download a large model.

## Test results and live-service checks

The implementation was validated with **28 automated tests passing**. The
backend health route and brand-list route returned HTTP 200, and the Streamlit
health URL returned `ok`. The Streamlit application also ran without exceptions
in Streamlit's headless `AppTest` harness.

The live Groq call and real embedding-model download require your own Groq API
key and internet access, respectively; they were not run as part of these
automated checks. Without a Groq key, questions with relevant retrieved context
return a clear HTTP 503 message. If there is no relevant evidence, the API
returns the required fallback without calling Groq.

## 2–3 minute demonstration script

1. **0:00–0:25 — Introduce the project.** Explain that the Streamlit app calls a
   FastAPI service, which retrieves relevant policy chunks from ChromaDB and
   sends only those chunks to Groq.
2. **0:25–0:55 — Upload sample policies.** In the sidebar, upload
   `sample-data\example-electronics-policy.txt` under **Example Electronics**.
   Upload `sample-data\example-outfitters-policy.txt` under **Example Outfitters**.
   Mention that PDFs are page-aware and TXT citations refer to the document.
3. **0:55–1:35 — Ask a grounded question.** Select **Example Electronics** and
   ask “What is the return period and how long does the refund take?” Point out
   the cited source document and that answers are based on retrieved text.
4. **1:35–2:05 — Compare brands.** Open **Compare brands**, select the two
   sample brands, and ask “What is the return deadline?” Explain that each
   brand is retrieved and answered separately.
5. **2:05–2:30 — Show the safety fallback and UX.** Ask about a detail missing
   from the sample documents, point out the exact fallback, recent questions,
   and **Clear chat**. Finish by showing `/docs` for the FastAPI endpoints.

## Current project structure

```text
.
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── documents.py
│   │   │   └── questions.py
│   │   ├── services/
│   │   │   ├── document_processor.py
│   │   │   ├── embedding_service.py
│   │   │   ├── ingestion_service.py
│   │   │   ├── retrieval_service.py
│   │   │   ├── llm_service.py
│   │   │   ├── answer_service.py
│   │   │   └── vector_store.py
│   │   ├── config.py
│   │   ├── main.py
│   │   └── schemas.py
│   ├── data/
│   │   ├── uploads/
│   │   └── chroma/           # created when the first document is indexed
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   ├── app.py
│   ├── api_client.py
│   └── requirements.txt
├── sample-data/
│   ├── example-electronics-policy.txt
│   └── example-outfitters-policy.txt
├── .env.example
├── .gitignore
└── README.md
```
