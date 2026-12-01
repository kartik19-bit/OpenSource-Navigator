from app.db.database import SessionLocal
from app.retrieval.dense import dense_search
from app.retrieval.keyword import keyword_search
from app.retrieval.hybrid import reciprocal_rank_fusion
from app.retrieval.reranker import rerank_results


db = SessionLocal()

try:
    query = (
        "Why does my Spring Boot application "
        "lose PostgreSQL connections after being idle?"
    )

    dense_results = dense_search(db, query, top_k=20)
    keyword_results = keyword_search(db, query, top_k=20)

    candidates = reciprocal_rank_fusion(
        [dense_results, keyword_results],
        k=60,
        top_k=20,
    )

    results = rerank_results(
        query=query,
        candidates=candidates,
        top_k=5,
    )

    for rank, result in enumerate(results, start=1):
        print("\n", "=" * 70)
        print("Rank:", rank)
        print("Title:", result["document_title"])
        print("Reranker score:", result["reranker_score"])
        print("URL:", result["source_url"])
        print("Content:", result["content"][:500])

finally:
    db.close()

    