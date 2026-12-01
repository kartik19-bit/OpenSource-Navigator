from app.db.database import SessionLocal
from app.retrieval.keyword import keyword_search

db = SessionLocal()

try:
    query = "HikariPool connection timeout"

    results = keyword_search(
        db=db,
        query=query,
        top_k=5
    )

    print(f"\nQuery: {query}")
    print(f"Results: {len(results)}")

    for index, result in enumerate(results, start=1):
        print("\n" + "=" * 80)
        print(f"Rank: {index}")
        print(f"Title: {result['document_title']}")
        print(f"Keyword score: {result['keyword_score']:.4f}")
        print(f"URL: {result['source_url']}")
        print(f"Content:\n{result['content'][:500]}")

finally:
    db.close()