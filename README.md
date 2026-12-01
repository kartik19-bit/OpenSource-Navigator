# OpenSource Navigator

An evidence-grounded developer intelligence platform powered by a **7-stage guardrailed RAG pipeline**, **parallel hybrid search** (`pgvector` cosine similarity + PostgreSQL `GIN` full-text search), **cross-encoder neural reranking**, and **real-time SSE streaming** behind a **FastAPI** backend and **Next.js 15** UI.

---

## Key Features

- **Parallel Hybrid Retrieval**: Executes dense vector search (`pgvector` 384-dim embeddings via `BAAI/bge-small-en-v1.5`) and lexical full-text search (PostgreSQL `content_tsv` + `GIN` index with synonym expansion) concurrently via `ThreadPoolExecutor`, merged with **Reciprocal Rank Fusion (RRF)**.
- **Cross-Encoder Reranking & Diversity**: Reranks top fused candidates using `BAAI/bge-reranker-base` with calibrated sigmoid confidence scores and document-level diversity (`max_per_document=1` primary pass + backfill).
- **7-Stage Guardrailed RAG Pipeline**:
  1. Input validation, control-character sanitization, prompt-injection detection, and automatic repository scoping (`spring`, `redis`, `kafka`, `hibernate`, `compose`).
  2. Parallel hybrid retrieval + cross-encoder reranking.
  3. Evidence sufficiency fail-fast gate (`min_confidence = 0.20`).
  4. XML context isolation (`<retrieved_evidence>` / `<evidence_chunk>`) within a `4200`-token budget (`tiktoken` `cl100k_base`).
  5. Grounded answer generation via OpenAI (`gpt-4o-mini`) with conversational history (`chat_history[-6:]`).
  6. Regex citation validation and phantom-citation sanitization (`[1]`, `[2]`, ...).
  7. Verified response assembly with Langfuse trace spans.
- **Real-Time SSE Streaming UI**: Next.js 15 + React 19 interface streaming `meta`, `delta`, and `done` events with interactive inline `[N]` citation pills, syntax-highlighted code blocks, and a slide-over **Evidence & Guardrails** inspection drawer.
- **Offline Ingestion & Deduplication**: Crawls technical documentation sites and fetches GitHub repository artifacts, strips navigation boilerplate, deduplicates via content hashes inside nested DB savepoints, and generates 384-dim embeddings in batches.
- **Observability & Evaluation**: Integrated **Langfuse** tracing alongside offline **Retrieval** (`Precision@5`, `Recall@5`, `MRR@5`, `nDCG@5`) and **Ragas** LLM-as-a-Judge (`Faithfulness`, `Answer Relevancy`, `Context Precision`, `Context Recall`) benchmarks.

---

## System Architecture

```mermaid
flowchart TB
    subgraph Client["Browser"]
        UI["Next.js 15 Chat UI\npage.tsx + Components"]
    end

    subgraph Docker["Docker Compose Network"]
        FE["frontend (:3000)\nNext.js Standalone server.js\n/api/query Proxy"]
        API["api (:8000)\nFastAPI + Uvicorn\nCPU Torch + Offline BGE Models"]
        DB[("postgres (:5432 / host :5433)\npgvector:pg17\n384-d Vectors + GIN tsvector")]
    end

    subgraph External["External Services"]
        OAI["OpenAI API\ngpt-4o-mini (Sync & SSE Stream)"]
        LF["Langfuse\nObservability & Traces"]
        SRC["GitHub API & Docs Sites\n(Offline Ingestion)"]
    end

    UI -->|"POST /api/query (SSE)"| FE
    FE -->|"POST http://api:8000/api/v1/query/stream"| API
    API <-->|"Parallel Dense + Keyword SQL"| DB
    API <-->|"Chat Completions"| OAI
    API -.->|"Spans & Generation Traces"| LF
    SRC -.->|"Offline Ingestion Scripts"| API
```

---

## 7-Stage Guardrailed RAG Pipeline

```mermaid
flowchart TD
    Q["User Query + Chat History"] --> S1["Stage 1: Input Guardrail\nvalidate_user_query() + resolve_repo_scope()"]
    S1 -->|Invalid / Injection| F1["Early Reject (INPUT_GUARDRAIL)"]
    S1 -->|Valid| S2["Stage 2: Parallel Hybrid Search + Rerank\nDense (pgvector) || Keyword (GIN) -> RRF -> CrossEncoder"]
    S2 --> S3["Stage 3: Evidence Sufficiency Gate\ncheck_evidence_sufficiency(min=0.20)"]
    S3 -->|Insufficient| F2["Safe Fallback (EVIDENCE_SUFFICIENCY)"]
    S3 -->|Sufficient| S4["Stage 4: Context Isolation\nbuild_context(budget=4200 tokens)"]
    S4 --> S5["Stage 5: LLM Generation\nOpenAI gpt-4o-mini (Sync / SSE Stream)"]
    S5 --> S6["Stage 6: Output & Citation Guardrail\nvalidate_and_sanitize_output()"]
    S6 --> S7["Stage 7: Final Validated Response\nAnswer + Verified Sources + Telemetry"]
```

---

## Repository Structure

```text
open-source-navigator/
├── docker-compose.yml              # Full-stack orchestration (postgres, api, frontend)
├── .dockerignore / .gitignore
├── backend/
│   ├── alembic.ini                 # Alembic migration config
│   ├── requirements.txt
│   ├── migrations/                 # Alembic env.py (online/offline) & schema versions
│   ├── app/
│   │   ├── main.py                 # FastAPI app, CORS, /health, Langfuse shutdown flush
│   │   ├── core/config.py          # Pydantic Settings & .env resolution
│   │   ├── db/                     # SQLAlchemy engine, SessionLocal, Base
│   │   ├── models/                 # DataSource, IngestionRun, Document, DocumentChunk
│   │   ├── ingestion/              # Docs crawler/extractor, GitHub fetcher/normalizer, chunking
│   │   ├── embeddings/             # BAAI/bge-small-en-v1.5 embedder & batch pipeline
│   │   ├── retrieval/              # Dense (pgvector), Keyword (GIN), RRF, CrossEncoder reranker
│   │   ├── rag/                    # 7-stage pipeline, XML context builder, guardrails, citations
│   │   ├── llm/                    # OpenAI client, system/user prompts, sync & stream generator
│   │   └── api/routes.py           # /api/v1/query & /api/v1/query/stream (SSE)
│   ├── scripts/                    # Retrieval/Ragas evaluation, latency profiling, reindexing
│   ├── tests/                      # 23 pytest unit & integration test suites
│   └── data/evaluation/            # Ground-truth queries, qrels, references, and CSV results
└── frontend/
    ├── package.json                # Next.js 15, React 19, Tailwind CSS, react-markdown
    └── src/
        ├── types/rag.ts            # TypeScript contracts for SSE & RAG responses
        ├── app/
        │   ├── page.tsx            # Chat UI, conversational state & SSE stream reader
        │   └── api/query/route.ts  # Server-side SSE proxy to FastAPI backend
        └── components/
            ├── AnswerCard.tsx      # Markdown renderer, code copy, inline citation parsing
            ├── CitationPill.tsx    # Source-type icons & external links for [N] citations
            ├── EvidencePanel.tsx   # Slide-over Guardrails, Context Metrics & Ragas drawer
            ├── FeedbackButtons.tsx # Thumbs up/down feedback control
            └── LoadingSkeleton.tsx # Animated pipeline status placeholder
```

---

## Quickstart with Docker Compose

### Prerequisites
- Docker Engine 24.0+ & Docker Compose v2+
- An OpenAI API key (and optional GitHub token / Langfuse keys)

### 1. Clone & Configure
```bash
git clone https://github.com/kartik19-bit/OpenSource-Navigator.git
cd OpenSource-Navigator

cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env.local
```
Set `OPENAI_API_KEY` (and optional `GITHUB_TOKEN`, Langfuse credentials) inside `backend/.env`.

### 2. Build & Start Services
```bash
docker compose up --build
```
The Docker setup includes:
- **`postgres`** (`pgvector/pgvector:pg17`): Exposed on host port `5433` with `pg_isready` healthchecks.
- **`api`** (`python:3.13-slim`): Installs CPU-only PyTorch, bakes `BAAI/bge-small-en-v1.5` and `BAAI/bge-reranker-base` into the image at build time, and runs with `HF_HUB_OFFLINE=1` / `TRANSFORMERS_OFFLINE=1` on port `8000`.
- **`frontend`** (`node:20-alpine` multi-stage standalone build): Serves the Next.js production `server.js` on port `3000`.

### 3. Access the Application
- **Web Interface**: [http://localhost:3000](http://localhost:3000)
- **FastAPI Docs (Swagger)**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **PostgreSQL (`pgvector`)**: `localhost:5433`

---

## Local Development Setup

### Backend (Python 3.13+)
```bash
cd backend
python -m venv .venv

# Windows:
.venv\Scripts\activate
# Linux / macOS:
source .venv/bin/activate

pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

Run the test suite:
```bash
pytest tests/ -v
```

### Frontend (Next.js 15 + TypeScript + Tailwind CSS)
```bash
cd frontend
npm install
npm run dev
```

---

## Evaluation & Maintenance Scripts (`backend/scripts/`)

| Script | Purpose |
| :--- | :--- |
| `evaluate_retrieval.py` | Benchmarks `dense`, `keyword`, `hybrid_rrf`, and `hybrid_reranked` using `Precision@5`, `Recall@5`, `MRR@5`, and `nDCG@5` against `qrels.json`. |
| `evaluate_ragas.py` | Runs concurrent LLM-as-a-Judge Ragas evaluation (`Faithfulness`, `Answer Relevancy`, `Context Precision`, `Context Recall`). |
| `evaluate_generation.py` | Evaluates end-to-end generation quality against reference answers. |
| `profile_retrieval.py` / `test_latency_query.py` | Profiles retrieval stage latencies and end-to-end query timing. |
| `backfill_chunks.py` / `generate_embeddings.py` / `reset_and_reindex.py` | Re-chunks, backfills `content_tsv`, and generates missing 384-dim embeddings. |

---

## API Reference

### `POST /api/v1/query/stream` (FastAPI) & `POST /api/query` (Next.js Proxy)
Streams grounded responses via **Server-Sent Events (SSE)** with three event types:
- `event: meta` — Retrieved `sources`, `context_stats`, and initial `guardrail_status`.
- `event: delta` — Live token deltas (`{ "text": "..." }`).
- `event: done` — Final validated `sources` and completion state.

**Request Payload**:
```json
{
  "query": "How does the hybrid search retriever combine dense and keyword results?",
  "top_k": 6,
  "stream": true,
  "chat_history": [
    { "role": "user", "content": "What database does this project use?" },
    { "role": "assistant", "content": "It uses PostgreSQL 17 with pgvector and GIN full-text search." }
  ]
}
```

### `POST /api/v1/query`
Non-streaming synchronous RAG endpoint returning `query`, `answer`, `sources`, `citation_validation`, `context_stats`, and `guardrail_status`.

---

## License

Distributed under the Apache 2.0 License.
