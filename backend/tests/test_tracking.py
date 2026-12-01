from app.db.database import SessionLocal
from app.ingestion.pipeline import (
    ingest_documentation,
    ingest_github_repository,
)

db = SessionLocal()

try:
    print("\n--- Testing GitHub ingestion ---")

    github_stats = ingest_github_repository(
        db=db,
        owner="spring-projects",
        repo="spring-boot",
        max_pages=1
    )

    print("GitHub result:", github_stats)

    print("\n--- Testing documentation ingestion ---")

    docs_stats = ingest_documentation(
        db=db,
        max_pages=5
    )

    print("Documentation result:", docs_stats)

finally:
    db.close()