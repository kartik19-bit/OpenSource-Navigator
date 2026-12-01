from app.db.database import SessionLocal
from app.rag.pipeline import answer_question


def main():
    db = SessionLocal()

    query = (
        "Why does my Spring Boot application lose PostgreSQL "
        "connections after being idle?"
    )

    print("=" * 70)
    print("RUNNING END-TO-END RAG PIPELINE EVALUATION")
    print("=" * 70)
    print(f"Query: {query}\n")

    try:
        result = answer_question(
            db=db,
            query=query,
            retrieval_k=20,
            final_k=5,
            context_budget=4000,
        )

        print("-" * 70)
        print("PIPELINE STATS:")
        print(f"Retrieved Candidates : {result.get('retrieved_chunks')}")
        print(f"Used Context Chunks  : {result.get('used_chunks')}")
        print(f"Estimated Tokens     : {result.get('estimated_context_tokens')}")
        print("-" * 70)

        print("\nCITED SOURCES:")
        for idx, src in enumerate(result.get("sources", []), 1):
            print(f"  [{idx}] {src['title']} ({src['source_type']})")
            print(f"      URL: {src['url']}")

        print("\n" + "=" * 70)
        print("GENERATED ANSWER:")
        print("=" * 70)
        print(result.get("answer"))
        print("=" * 70)

    except Exception as e:
        print(f"\n[ERROR] Pipeline evaluation failed: {e}")
        raise e
    finally:
        db.close()


if __name__ == "__main__":
    main()

