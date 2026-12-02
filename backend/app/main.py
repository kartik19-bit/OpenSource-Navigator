from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router as rag_router
from app.core.config import settings

app = FastAPI(
    title=settings.APP_NAME,
    description="Evidence-grounded developer intelligence platform",
    version="1.0.0",
    debug=settings.DEBUG,
)

# Enable CORS for explicitly configured frontend origins only
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

# Register API routes
app.include_router(rag_router)


@app.get("/")
def root():
    return {
        "message": "OpenSource Navigator API is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


@app.on_event("startup")
def on_startup():
    """Pre-warm embedding and cross-encoder models so the first query has zero cold-start load."""
    try:
        from app.embeddings.embedder import get_embedding_model
        from app.retrieval.reranker import get_reranker
        get_embedding_model()
        get_reranker()
    except Exception:
        pass


@app.on_event("shutdown")
def on_shutdown():
    """Flush any pending background telemetry when the server gracefully shuts down."""
    try:
        from app.rag.pipeline import get_langfuse_client
        client = get_langfuse_client()
        if client:
            client.flush()
    except Exception:
        pass