# OpenSource Navigator

An enterprise-ready, retrieval-augmented generation (RAG) assistant designed for navigating complex open-source ecosystems, documentation, and codebases.

---

## Key Features

- **Hybrid Retrieval (Dense + Lexical)**: Combines vector similarity (`pgvector` with HNSW cosine distance) and PostgreSQL full-text search (`tsvector` + GIN indexing) with Reciprocal Rank Fusion (RRF).
- **Two-Tier Neural Reranking**: Cross-encoder reranking (`BAAI/bge-reranker-base`) with dynamic document-level Maximal Marginal Relevance (MMR) diversity.
- **Sub-Second Search Latency**: Optimized database indexes reduce database retrieval time to under 150ms.
- **Conversational Memory**: Multi-turn chat context tracking with session-aware query reformulation.
- **Strict Evidence Guardrails**: Pre-generation relevance scoring, hallucination filters, and exact chunk citation validation.
- **Real-Time Streaming**: Server-Sent Events (SSE) providing fast time-to-first-token (TTFT).

---

## Architecture Overview

```
User Query
    │
    ▼
[Next.js 15 UI / API Proxy]
    │  (SSE Streaming)
    ▼
[FastAPI Gateway]
    │
    ├─► [Input Guardrails & Context Reformulation]
    │
    ├─► [Hybrid Retriever (Concurrent)]
    │      ├── Dense Vector Search (pgvector HNSW)
    │      └── Lexical Search (PostgreSQL GIN tsvector)
    │
    ├─► [Reciprocal Rank Fusion (RRF)]
    │
    ├─► [Cross-Encoder Neural Reranker + MMR Diversity]
    │
    ├─► [LLM Generation (OpenAI / vLLM)]
    │
    └─► [Output Guardrails & Citation Verifier]
```

---

## Quickstart with Docker Compose

### Prerequisites
- Docker Engine 24.0+
- Docker Compose v2+

### Setup

1. **Clone the repository**:
   ```bash
   git clone https://github.com/your-username/open-source-navigator.git
   cd open-source-navigator
   ```

2. **Configure environment variables**:
   ```bash
   cp backend/.env.example backend/.env
   cp frontend/.env.example frontend/.env.local
   ```
   Add your OpenAI API key and GitHub token in `backend/.env`.

3. **Start services**:
   ```bash
   docker compose up --build
   ```

4. **Access the application**:
   - Web Interface: [http://localhost:3000](http://localhost:3000)
   - FastAPI Documentation: [http://localhost:8000/docs](http://localhost:8000/docs)
   - PostgreSQL Database: `localhost:5433`

---

## Local Development Setup

### Backend (Python 3.13+)

```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Run test suite:
```bash
pytest tests/ -v
```

### Frontend (Next.js 15 + TypeScript + Tailwind CSS)

```bash
cd frontend
npm install
npm run dev
```

Build for production:
```bash
npm run build
```

---

## API Reference

### `POST /api/query`
Streams generated responses with grounded citations via Server-Sent Events.

**Payload**:
```json
{
  "query": "How do I implement custom middleware in FastAPI?",
  "top_k": 5,
  "history": [
    {"role": "user", "content": "What is FastAPI?"},
    {"role": "assistant", "content": "FastAPI is a modern web framework..."}
  ]
}
```

---

## License

Distributed under the Apache 2.0 License.
