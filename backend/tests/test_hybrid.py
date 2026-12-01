from app.db.database import SessionLocal
from app.retrieval.hybrid import hybrid_search

db = SessionLocal()

try:
    query = (
        "Why does my Spring Boot application "
        "lose PostgreSQL connections after being idle?"
    )

    results = hybrid_search(
        db=db,
        query=query,
        top_k=5,
        retrieval_k=20,
    )

    print(f"\nQuery: {query}")
    print(f"Results: {len(results)}")

    for index, result in enumerate(results, start=1):
        print("\n" + "=" * 80)
        print(f"Rank: {index}")
        print(f"Title: {result['document_title']}")
        print(f"RRF score: {result['rrf_score']:.6f}")
        print(f"URL: {result['source_url']}")
        print(f"Content:\n{result['content'][:500]}")

finally:
    db.close()