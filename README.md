# KnowledgeDesk AI — Document Q&A

A local document question-answering portfolio project using Python, FastAPI and SQLite. It demonstrates the retrieval and optional generation stages of a RAG-style system, with traceable source passages. Built as an AI-assisted learning project for Manish Sanghani.

## Features

- Add notes by pasting text or importing a plain-text / Markdown file.
- Split documents into overlapping passages; store documents and passages in SQLite.
- BM25-style lexical ranking with configurable top-k.
- Local mode returns relevant verbatim excerpts with numbered source references.
- Optional OpenAI Responses API mode generates an answer from retrieved evidence.
- Explicit consent before transmitting questions and excerpts to the external provider.
- Delete documents, cascade-delete their passages and inspect sources.
- Responsive UI, Swagger docs, unit/API tests and GitHub Actions workflow.

```mermaid
flowchart LR
    D[Text document] --> C[Overlapping chunks]
    C --> DB[(SQLite)]
    Q[Question] --> R[BM25-style retrieval]
    DB --> R
    R --> M{Answer mode}
    M -->|Local| E[Retrieved excerpts]
    M -->|Opt-in| L[OpenAI Responses API]
    E --> S[Answer + source passages]
    L --> S
```

This implementation uses lexical retrieval, **not embeddings or a vector database**. Local answers are excerpts, not generated text. OpenAI output is model-generated and may be incorrect; source references are not automatically verified.

## Quick start

Python 3.11+ recommended.

```bash
python -m venv .venv
```

Windows PowerShell: `.venv\Scripts\Activate.ps1`  
macOS/Linux: `source .venv/bin/activate`

```bash
python -m pip install -r requirements-dev.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

- UI: http://127.0.0.1:8001
- Swagger: http://127.0.0.1:8001/docs
- Local DB: `knowledge.sqlite3` (override with `KNOWLEDGE_DESK_DB`).

### Try without an API key

Click **Load sample handbook**, then ask **What is the return policy?** The fictional handbook includes a 14-day return window. Check the returned passage and citation. Ask an unrelated question such as "What is quantum astronomy?" to see the no-match behavior.

### Optional OpenAI generation

Configure a funded API account, and use a model available in your account that supports the Responses API. Set environment variables in the server's shell, then start or restart Uvicorn.

Windows PowerShell:

```powershell
$env:OPENAI_API_KEY = "YOUR_API_KEY"
$env:OPENAI_MODEL = "YOUR_AVAILABLE_MODEL"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

macOS/Linux:

```bash
export OPENAI_API_KEY="YOUR_API_KEY"
export OPENAI_MODEL="YOUR_AVAILABLE_MODEL"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

Never commit actual API keys. Select OpenAI generation in the UI and check the consent box. The app sends only the current question and selected source passages (including their titles), with `store:false`. Provider processing and retention rules still apply; do not insert confidential data. Charges depend on your account/model. Local mode never calls the provider.

Reference: [OpenAI Responses API text generation](https://developers.openai.com/api/docs/guides/text) and [Responses migration guide](https://developers.openai.com/api/docs/guides/migrate-to-responses).

## API

| Method | Route | Purpose |
| --- | --- | --- |
| GET | /api/health | Health and generation configuration |
| GET | /api/documents | List documents and chunk count |
| POST | /api/documents | Index a text document |
| DELETE | /api/documents/{id} | Delete document and passages |
| POST | /api/ask | Local retrieval / optional generation |

Sample document:

```json
{"title":"Returns Policy","text":"Returns are accepted within 14 days of delivery with proof of purchase."}
```

Sample query:

```json
{"question":"What is the returns policy?","top_k":3,"mode":"local"}
```

## Tests

```bash
python -m unittest discover -s tests -v
```

Tests cover document lifecycle, retrieval, persistence, validation, consent, mock provider success and error handling. The live OpenAI call has not been tested with real credentials. CI is configured for Python 3.11 and 3.12.

## Design and limitations

- English lexical matching is simple, inexpensive and transparent; semantic matching, multilingual word segmentation and reranking are potential upgrades.
- A matching term does not guarantee that a passage answers the question. There is no answer-confidence metric.
- This demo scans stored chunks at query time; it supports up to 100 documents, 30,000 characters each.
- Instructions treat document passages as untrusted, but prompt injection and model hallucination remain possible.
- Local-only demo with no authentication or authorization. Do not deploy it publicly without access control, rate limits, content policy, security review and encrypted transport.
- No PDF parsing, multi-user tenancy, embedding generation or vector store.

Topics demonstrated: Python modules, FastAPI, SQLite, text processing, retrieval, prompt construction, API calling, frontend integration and testing.

See [Gujarati study guide](STUDY_GUIDE_GU.md) for a code walkthrough.
