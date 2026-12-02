from concurrent.futures import ThreadPoolExecutor
from app.db.database import SessionLocal
from app.retrieval.reranker import rerank_results
from app.retrieval.dense import dense_search
from app.retrieval.keyword import keyword_search
from app.retrieval.query_expansion import expand_query_intents


def reciprocal_rank_fusion(
    result_lists: list[list[dict]],
    k: int = 60,
    top_k: int = 10,
) -> list[dict]:
    """
    Combine ranked retrieval results across dense, keyword, and sub-queries using RRF.
    """
    fused_results = {}

    for results in result_lists:
        for rank, result in enumerate(results, start=1):
            chunk_id = result["chunk_id"]

            if chunk_id not in fused_results:
                fused_results[chunk_id] = {
                    **result,
                    "rrf_score": 0.0,
                    "hit_count": 0,
                }

            weight = 1.0
            source_type = str(result.get("source_type", "")).upper()
            if "DOCUMENT" in source_type:
                weight = 1.40  # Priority boost for official documentation guides

            fused_results[chunk_id]["rrf_score"] += weight * (1.0 / (k + rank))
            fused_results[chunk_id]["hit_count"] += 1

    candidates = list(fused_results.values())

    # Multi-facet confirmation boost: chunks matched across multiple intents
    for c in candidates:
        if c["hit_count"] > 1:
            c["rrf_score"] *= (1.0 + 0.15 * (c["hit_count"] - 1))

    return sorted(
        candidates,
        key=lambda item: item["rrf_score"],
        reverse=True,
    )[:top_k]


def _run_dense(query: str, top_k: int, min_similarity: float, repo_name: str | None) -> list[dict]:
    """Worker function for parallel dense search with dedicated session."""
    db = SessionLocal()
    try:
        return dense_search(
            db=db,
            query=query,
            top_k=top_k,
            min_similarity=min_similarity,
            repo_name=repo_name,
        )
    finally:
        db.close()


def _run_keyword(query: str, top_k: int, repo_name: str | None) -> list[dict]:
    """Worker function for parallel keyword search with dedicated session."""
    db = SessionLocal()
    try:
        return keyword_search(
            db=db,
            query=query,
            top_k=top_k,
            repo_name=repo_name,
        )
    finally:
        db.close()


def hybrid_search(
    db,
    query: str,
    top_k: int = 4,
    retrieval_k: int = 12,
    rrf_k: int = 60,
    min_dense_similarity: float = 0.30,
    repo_name: str | None = None,
) -> list[dict]:
    """
    Sub-Second Parallel Hybrid Search:
    - Runs Dense & Keyword searches concurrently using isolated ThreadPoolExecutor sessions.
    - Merges via Reciprocal Rank Fusion (RRF).
    - Reranks top 4 candidates with cross-encoder and document diversity.
    """
    with ThreadPoolExecutor(max_workers=2) as executor:
        f_dense = executor.submit(_run_dense, query, retrieval_k, min_dense_similarity, repo_name)
        f_keyword = executor.submit(_run_keyword, query, retrieval_k, repo_name)
        dense_results = f_dense.result() or []
        keyword_results = f_keyword.result() or []

    # Multi-list RRF fusion
    fused_candidates = reciprocal_rank_fusion(
        result_lists=[dense_results, keyword_results],
        k=rrf_k,
        top_k=top_k + 2,
    )

    if not fused_candidates:
        return []

    # Cross-Encoder Reranking on top fused candidates with Document Diversity
    rerank_pool = fused_candidates[:min(len(fused_candidates), max(top_k + 2, 8))]
    reranked_results = rerank_results(
        query=query,
        candidates=rerank_pool,
        top_k=top_k,
        max_per_document=2 if top_k >= 6 else 1,
    )

    return reranked_results
