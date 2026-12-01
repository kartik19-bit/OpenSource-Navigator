
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.ingestion.documentation.crawler import crawl_documentation
from app.ingestion.documentation.extractor import extract_document
from app.ingestion.github.fetcher import fetch_repository_data
from app.ingestion.github.normalizer import normalize_repository_data

from app.ingestion.chunking import (
    chunk_documentation,
    chunk_github_document,
)

from app.ingestion.persistence import (
    get_or_create_data_source,
    save_document,
    save_document_chunks,
)

from app.ingestion.tracking import (
    start_ingestion_run,
    complete_ingestion_run,
    fail_ingestion_run,
)

from app.ingestion.utils import generate_content_hash

from app.models.data_source import SourceKind
from app.models.ingestion_run import IngestionRun


def ingest_documentation(
    db: Session,
    max_pages: int = 80
) -> dict:

    stats = {
        "fetched": 0,
        "created": 0,
        "updated": 0,
        "skipped": 0,
        "failed": 0,
    }

    # 1. Register or retrieve the documentation source.
    data_source = get_or_create_data_source(
        db=db,
        source_kind=SourceKind.DOCUMENTATION_SITE,
        name="Spring Boot Documentation",
        external_id="docs:spring-boot",
        base_url="https://docs.spring.io/spring-boot/",
        description="Official Spring Boot documentation"
    )

    # 2. Start ingestion tracking.
    run = start_ingestion_run(
        db=db,
        data_source_id=data_source.id,
        source_type="documentation"
    )

    db.commit()
    run_id = run.id

    try:
        # 3. Crawl documentation pages.
        raw_documents = crawl_documentation(max_pages=max_pages)
        stats["fetched"] = len(raw_documents)

        # 4. Extract, normalize, persist and chunk.
        for raw_document in raw_documents:
            try:
                document = extract_document(
                    html=raw_document["html"],
                    url=raw_document["url"]
                )

                if not document:
                    stats["failed"] += 1
                    continue

                document["external_id"] = document["source_url"]

                document["content_hash"] = generate_content_hash(
                    title=document["title"],
                    content=document["content"]
                )

                with db.begin_nested():

                    result, saved_document = save_document(
                        db=db,
                        data_source=data_source,
                        document_data=document
                    )

                    # Generate chunks only for new or updated documents.
                    if result != "skipped":

                        # Chunk the clean extracted article content so sidebar
                        # navigation links and footers never become chunks!
                        chunks = chunk_github_document(
                            content=document["content"],
                            source_url=document["source_url"]
                        )

                        save_document_chunks(
                            db=db,
                            document=saved_document,
                            chunks=chunks
                        )

                stats[result] += 1

            except Exception as exc:
                stats["failed"] += 1

                print(
                    f"Failed to process "
                    f"{raw_document['url']}: {exc}"
                )

        # 5. Complete ingestion tracking.
        complete_ingestion_run(run, stats)

        if stats["failed"] == 0:
            data_source.last_synced_at = datetime.now(timezone.utc)

        db.commit()

    except Exception as exc:
        db.rollback()

        # Reload the previously committed ingestion run.
        run = db.get(IngestionRun, run_id)

        if run:
            fail_ingestion_run(run, exc)
            db.commit()

        raise

    return stats


def ingest_github_repository(
    db: Session,
    owner: str,
    repo: str,
    max_pages: int = 5
) -> dict:

    stats = {
        "fetched": 0,
        "created": 0,
        "updated": 0,
        "skipped": 0,
        "failed": 0,
    }

    # 1. Register or retrieve the GitHub repository.
    data_source = get_or_create_data_source(
        db=db,
        source_kind=SourceKind.GITHUB_REPOSITORY,
        name=repo,
        external_id=f"github:{owner}/{repo}",
        base_url=f"https://github.com/{owner}/{repo}",
        description=f"GitHub repository: {owner}/{repo}"
    )

    # 2. Start ingestion tracking.
    run = start_ingestion_run(
        db=db,
        data_source_id=data_source.id,
        source_type="github"
    )

    db.commit()
    run_id = run.id

    try:
        # 3. Fetch raw GitHub data.
        raw_data = fetch_repository_data(
            owner=owner,
            repo=repo,
            max_pages=max_pages
        )

        # 4. Normalize GitHub records.
        documents = normalize_repository_data(raw_data)
        stats["fetched"] = len(documents)

        # 5. Persist documents and their chunks.
        for document in documents:
            try:
                with db.begin_nested():

                    result, saved_document = save_document(
                        db=db,
                        data_source=data_source,
                        document_data=document
                    )

                    # Generate chunks only for new or updated documents.
                    if result != "skipped":

                        chunks = chunk_github_document(
                            content=document["content"],
                            source_url=document["source_url"]
                        )

                        save_document_chunks(
                            db=db,
                            document=saved_document,
                            chunks=chunks
                        )

                stats[result] += 1

            except Exception as exc:
                stats["failed"] += 1

                print(
                    f"Failed to process "
                    f"{document['external_id']}: {exc}"
                )

        # 6. Complete ingestion tracking.
        complete_ingestion_run(run, stats)

        if stats["failed"] == 0:
            data_source.last_synced_at = datetime.now(timezone.utc)

        db.commit()

    except Exception as exc:
        db.rollback()

        # Reload the previously committed ingestion run.
        run = db.get(IngestionRun, run_id)

        if run:
            fail_ingestion_run(run, exc)
            db.commit()

        raise

    return stats
