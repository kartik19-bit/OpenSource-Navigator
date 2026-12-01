from app.db.database import SessionLocal
from app.ingestion.pipeline import (
    ingest_documentation,
    ingest_github_repository,
)

db = SessionLocal()

try:
    print("\n--- 1. Ingesting Documentation ---")
    doc_stats = ingest_documentation(db, max_pages=10)
    print("Documentation statistics:", doc_stats)

    print("\n--- 2. Ingesting GitHub Repository ---")
    # Ingest issues, PRs, and releases from Spring Boot
    github_stats = ingest_github_repository(
        db=db,
        owner="spring-projects",
        repo="spring-boot",
        max_pages=1
    )
    print("GitHub statistics:", github_stats)

finally:
    db.close()
