import sys
from pathlib import Path

_backend_root = str(Path(__file__).resolve().parent.parent)
if _backend_root not in sys.path:
    sys.path.insert(0, _backend_root)

import time
from app.db.database import SessionLocal
from app.ingestion.pipeline import ingest_documentation, ingest_github_repository
from app.embeddings.embedding_pipeline import generate_missing_embeddings

# Priority Repositories matching user requirements
TARGET_REPOSITORIES = [
    # 1. Spring Ecosystem (Highest Priority)
    ("spring-projects", "spring-boot"),
    ("spring-projects", "spring-framework"),
    ("spring-projects", "spring-data-jpa"),
    ("spring-projects", "spring-security"),
    # 2. Database & ORM Ecosystem (Highest Priority)
    ("hibernate", "hibernate-orm"),
    ("redis", "redis"),
    # 3. Messaging & Infrastructure
    ("apache", "kafka"),
    ("docker", "compose"),
]


def main():
    db = SessionLocal()
    try:
        print("=" * 70)
        print("STEP 1: INGESTING SPRING ECOSYSTEM DOCUMENTATION")
        print("=" * 70)
        doc_stats = ingest_documentation(db, max_pages=120)
        print(f"Documentation Ingestion Complete: {doc_stats}")

        print("\n" + "=" * 70)
        print("STEP 2: INGESTING TARGET GITHUB REPOSITORIES (ISSUES, PRS, RELEASES)")
        print("=" * 70)
        for owner, repo in TARGET_REPOSITORIES:
            print(f"\n--> Fetching {owner}/{repo}...")
            try:
                repo_stats = ingest_github_repository(
                    db=db,
                    owner=owner,
                    repo=repo,
                    max_pages=3,  # ~90 items per repo to stay balanced & respect rate limits
                )
                print(f"    Done {owner}/{repo}: {repo_stats}")
            except Exception as repo_err:
                print(f"    [Warning] Failed or skipped {owner}/{repo}: {repo_err}")

            # Brief pause between repos to respect GitHub API rate limits
            time.sleep(1)

        print("\n" + "=" * 70)
        print("STEP 3: GENERATING VECTOR EMBEDDINGS FOR ALL NEW CHUNKS")
        print("=" * 70)
        embed_stats = generate_missing_embeddings(db, batch_size=32)
        print(f"Embeddings Generated: {embed_stats}")

        print("\n" + "=" * 70)
        print("ALIGNED CORPUS INGESTION COMPLETED SUCCESSFULLY!")
        print("=" * 70)

    except Exception as e:
        print(f"\n[FATAL] Error during corpus expansion: {e}")
        raise e
    finally:
        db.close()


if __name__ == "__main__":
    main()
