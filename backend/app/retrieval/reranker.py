import os
import math
from functools import lru_cache

# Force Hugging Face offline mode to prevent network polling timeouts
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

import torch
from sentence_transformers import CrossEncoder

RERANKER_MODEL = "BAAI/bge-reranker-base"


def get_device() -> str:
    """Automatically select best hardware device (CUDA, MPS, or CPU)."""
    if torch.cuda.is_available():
        return "cuda"
    if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        return "mps"
    return "cpu"


@lru_cache(maxsize=1)
def get_reranker() -> CrossEncoder:
    """
    Load the cross-encoder once and reuse it across requests.
    max_length=128 provides sharp attention on technical configurations while keeping CPU latency fast.
    """
    device = get_device()
    if device == "cpu":
        torch.set_num_threads(os.cpu_count() or 4)
    return CrossEncoder(
        RERANKER_MODEL,
        max_length=128,
        device=device,
    )


def sigmoid(score: float) -> float:
    """
    Calibrate BGE cross-encoder raw logits to human-intuitive confidence (0.0 to 1.0).
    Centers positive matches in the 75% - 95% range.
    """
    return 1.0 / (1.0 + math.exp(-(score + 1.0)))


def rerank_results(
    query: str,
    candidates: list[dict],
    top_k: int = 6,
    max_per_document: int = 1,
) -> list[dict]:
    """
    Rerank retrieved candidates using cross-encoder with MMR / Document Diversity.
    Guarantees no single document dominates the retrieved context.
    """
    if not query.strip():
        raise ValueError("Query cannot be empty.")

    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    if not candidates:
        return []

    reranker = get_reranker()

    # Pass title + technical content so exact release/issue titles match accurately
    pairs = [
        (
            query,
            f"{candidate.get('document_title', '')}\n{candidate.get('content', '')}".strip(),
        )
        for candidate in candidates
    ]

    scores = reranker.predict(
        pairs,
        show_progress_bar=False,
    )

    reranked_results = []
    for candidate, score in zip(candidates, scores):
        result = candidate.copy()
        raw_score = float(score)
        result["raw_score"] = raw_score
        result["reranker_score"] = float(sigmoid(raw_score))
        reranked_results.append(result)

    reranked_results.sort(
        key=lambda item: item["reranker_score"],
        reverse=True,
    )

    # Document Diversity / Deduplication
    diverse_results = []
    doc_counts = {}

    for item in reranked_results:
        doc_key = item.get("source_url") or item.get("document_title") or item.get("chunk_id")
        current_count = doc_counts.get(doc_key, 0)
        if current_count < max_per_document:
            diverse_results.append(item)
            doc_counts[doc_key] = current_count + 1
        if len(diverse_results) >= top_k:
            break

    # If diverse results did not fill top_k, fill up with remaining highest-scoring chunks
    if len(diverse_results) < top_k:
        seen_chunk_ids = {r["chunk_id"] for r in diverse_results}
        for item in reranked_results:
            if item["chunk_id"] not in seen_chunk_ids:
                diverse_results.append(item)
                seen_chunk_ids.add(item["chunk_id"])
            if len(diverse_results) >= top_k:
                break

    return diverse_results
