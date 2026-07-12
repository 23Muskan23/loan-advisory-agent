# Nova Bank — AI Loan Advisory Agent

A retrieval-augmented (RAG) chatbot that answers natural-language loan questions
(eligibility, EMIs, interest rates, fees, required documents) and grounds every
answer in the bank's own policy PDFs — with citations, a confidence rating, and
an automatic check that flags unsupported figures before they reach the user.

> Dataset note: no fixed dataset was provided for this task, so a realistic
> **synthetic policy document set** for a fictional institution ("Nova Bank")
> is generated and used as the knowledge base — see `backend/scripts/generate_synthetic_docs.py`.
> Swap in real PDFs at any time via the "Upload PDF policy files" button in the UI
> or by dropping files into `backend/data/raw_docs/`.

---

## 1. What it does

- **Ask in plain English** — "What's the minimum CIBIL score for a home loan?"
- **Answers are grounded, not guessed** — the LLM is only shown the top-matching
  policy excerpts and instructed to answer *only* from them, with `[Source N]`
  citations for every number or rule it states.
- **A validator double-checks the answer** — it re-parses the model's output,
  confirms every number cited actually appears in the retrieved text, and
  labels the response High / Medium / Low confidence, or "Not found" if the
  documents don't cover the question — instead of letting the model guess.
- **Sources are shown, not hidden** — every answer has an expandable panel with
  the exact document, section, and matched excerpt, so a user can verify it
  themselves in seconds.
- **Privacy-conscious by design** — embeddings run locally (no document text
  leaves the machine during indexing); only the small set of retrieved
  excerpts plus the user's question are sent to the LLM API at answer time.

## 2. Architecture

```
┌────────────────┐        ┌──────────────────────────────────────────────────┐
│   Frontend      │  REST  │  FastAPI Backend                                  │
│  (index.html)   │◄──────►│                                                    │
│  chat UI, docs  │        │  ┌───────────────┐   ┌────────────────────────┐   │
│  panel, EMI     │        │  │ Ingest         │   │ Chat                    │  │
│  calculator     │        │  │  PDF → chunks  │   │  1. embed query          │  │
└─────────────────┘        │  │  → embeddings  │   │  2. FAISS similarity     │  │
                            │  │  → FAISS index │   │     search (top-k)       │  │
                            │  └───────────────┘   │  3. LLM grounded answer  │  │
                            │                       │     (Groq API)           │  │
                            │                       │  4. rule-based validator │  │
                            │                       │     (citation + numeric  │  │
                            │                       │      grounding check)    │  │
                            │                       └────────────────────────┘   │
                            └──────────────────────────────────────────────────┘
                                          │
                                          ▼
                              backend/data/raw_docs/*.pdf
                              (Personal / Home / Auto loan policies,
                               EMI & general rules)
```

**Retrieval:** `sentence-transformers` (`all-MiniLM-L6-v2`, runs locally on CPU)
embeds document chunks and the user's query; FAISS does cosine-similarity
search over a persisted local index.

**Generation:** [Groq](https://console.groq.com) — free-tier, fast, OpenAI-compatible
API (default model `llama-3.1-8b-instant`) — is given a strict system prompt:
answer only from the supplied context, cite every claim, and explicitly say
when the context is insufficient rather than filling gaps with general
banking knowledge.

**Validation:** a fast, deterministic rule-based layer (not another LLM call)
checks (a) citations are present, (b) every number in the answer traces back
to the retrieved text, and (c) retrieval confidence was strong enough — then
attaches a confidence label and, if needed, a visible warning.

## 3. Project structure

```
loan-advisory-agent/
├── backend/
│   ├── app/
│   │   ├── main.py              FastAPI app & routes
│   │   ├── config.py            Settings (env-driven)
│   │   ├── schemas.py           Request/response models
│   │   └── rag/
│   │       ├── document_processor.py   PDF parsing + chunking
│   │       ├── embeddings.py           Local embedding model wrapper
│   │       ├── vectorstore.py          FAISS index + persistence
│   │       ├── retriever.py            Retrieval orchestration
│   │       ├── generator.py            Grounded LLM answer generation
│   │       └── validator.py            Citation / numeric grounding checks
│   ├── data/raw_docs/            Synthetic policy PDFs (knowledge base)
│   ├── scripts/
│   │   ├── generate_synthetic_docs.py  Builds the synthetic dataset
│   │   └── evaluate.py                 Retrieval/grounding eval harness
│   ├── requirements.txt
│   ├── .env.example
│   └── run.sh                    One-command setup + run
└── frontend/
    └── index.html                 Chat UI (no build step required)
```

## 4. Setup

### Backend

```bash
cd backend
./run.sh
```

`run.sh` creates a virtualenv, installs dependencies, generates the synthetic
PDFs if missing, copies `.env.example` → `.env`, and starts the API at
`http://localhost:8000` (interactive docs at `/docs`).

Before chatting, add a **free** Groq API key to `backend/.env`:

1. Go to <https://console.groq.com/keys> and create a key (no credit card required).
2. Set `GROQ_API_KEY=...` in `backend/.env`.
3. Restart `./run.sh`.

Without a key, the API still runs and returns the best-matching policy
excerpt directly (clearly labeled), so the retrieval/UI can be demoed even
before a key is added.

To manually (re)build the index or run the eval harness:
```bash
source .venv/bin/activate
python scripts/generate_synthetic_docs.py   # regenerate the synthetic PDFs
python scripts/evaluate.py                  # run the retrieval/grounding eval
```

### Frontend

The frontend is a single static file — no build tooling needed.

```bash
cd frontend
python3 -m http.server 5500
```

Open `http://localhost:5500`. If your backend runs somewhere other than
`http://localhost:8000`, set it before the page loads (e.g. paste into the
browser console, or edit the `API_BASE` line at the top of the `<script>`
block in `index.html`):
```html
<script>window.API_BASE = "http://localhost:8000";</script>
```

## 5. API reference

| Method | Endpoint         | Description                                      |
|--------|------------------|---------------------------------------------------|
| GET    | `/api/health`    | Service status, index size, whether LLM key is set |
| GET    | `/api/documents` | List indexed documents and chunk counts           |
| POST   | `/api/ingest`    | Upload new PDFs and rebuild the index             |
| POST   | `/api/chat`      | `{ "query": "..." }` → grounded answer + sources  |

Full interactive schema at `/docs` once the backend is running.

## 6. Design decisions worth calling out

- **Local embeddings, remote generation only.** Indexing/embedding happens
  entirely on-device; only the final retrieved snippets (never the full raw
  documents) are sent to the LLM API, minimizing sensitive-data exposure.
- **Deterministic validator over a second LLM call.** Checking citations and
  numeric grounding with rules keeps the reliability check fast, cheap, and
  explainable, rather than asking another model to "grade" the first one.
- **Explicit refusal path.** If retrieval finds nothing relevant, the system
  says so rather than letting the LLM improvise a plausible-sounding answer —
  tested explicitly in `scripts/evaluate.py`'s "not answerable" case.
- **FastAPI backend, not a Streamlit app.** A real REST API is deployable
  behind any frontend (this UI, a mobile app, Slack bot, etc.) and gives you
  interactive `/docs` for free — closer to how this would look in production.

## 7. Possible extensions

- Swap FAISS for a hosted vector DB (Pinecone/Qdrant) for multi-user, multi-tenant scale.
- Add conversation memory (multi-turn context) via session-scoped chat history.
- Add authentication and per-user document scoping for real customer data.
- Add a reranker (e.g. cross-encoder) after the initial FAISS retrieval for higher precision.
- Swap Groq for Anthropic/OpenAI by editing `app/rag/generator.py` (interface is intentionally small).

---
*All loan policy figures in this repository are synthetic and for demonstration purposes only.*
