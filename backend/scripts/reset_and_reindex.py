import sys
from pathlib import Path

_backend_root = str(Path(__file__).resolve().parent.parent)
if _backend_root not in sys.path:
    sys.path.insert(0, _backend_root)

"""
CLI utility to re-index, re-chunk, or cleanly reset ingestion data.

Usage:
    # 1. Fast: Re-chunk existing documents in DB with new chunking logic & re-embed (no network calls):
    python reset_and_reindex.py --rechunk

    # 2. Complete clean slate: Wipe everything, re-crawl larger corpus, re-chunk, and re-embed:
    python reset_and_reindex.py --full-reset
"""

import argparse
from sqlalchemy import select, delete
from app.db.database import SessionLocal
from app.models.document import Document, SourceType
from app.models.document_chunk import DocumentChunk
from app.models.ingestion_run import IngestionRun
from app.ingestion.chunking import chunk_documentation, chunk_github_document
from app.ingestion.persistence import save_document_chunks
from app.ingestion.pipeline import ingest_documentation, ingest_github_repository
from app.embeddings.embedding_pipeline import generate_missing_embeddings


def rechunk_existing_documents(db):
    """
    Re-runs chunking on all documents currently in the database
    using the latest chunking logic, without re-downloading from the web.
    """
    print("\n--- 1. Purging existing chunks ---")
    deleted_count = db.execute(delete(DocumentChunk)).rowcount
    db.commit()
    print(f"Purged {deleted_count} old chunks.")

    print("\n--- 2. Fetching existing documents from database ---")
    documents = db.scalars(select(Document)).all()
    print(f"Found {len(documents)} documents to re-chunk.")

    total_chunks = 0
    for doc in documents:
        chunks = chunk_github_document(
            content=doc.content,
            source_url=doc.source_url
        )

        save_document_chunks(db=db, document=doc, chunks=chunks)
        total_chunks += len(chunks)

    db.commit()
    print(f"Successfully generated {total_chunks} fresh chunks.")

    print("\n--- 3. Generating new embeddings for all chunks ---")
    stats = generate_missing_embeddings(db)
    print("Embedding generation completed:", stats)


def full_reset_and_ingest(db, max_doc_pages=40, max_github_pages=3):
    """
    Wipes all data and re-runs expanded ingestion from web + GitHub from scratch.
    """
    print("\n--- 1. Wiping database tables ---")
    db.execute(delete(DocumentChunk))
    db.execute(delete(Document))
    db.execute(delete(IngestionRun))
    db.commit()
    print("All document and run tables truncated.")

    print(f"\n--- 2. Running expanded documentation ingestion (up to {max_doc_pages} pages) ---")
    doc_stats = ingest_documentation(db, max_pages=max_doc_pages)
    print("Documentation stats:", doc_stats)

    print(f"\n--- 3. Running expanded GitHub ingestion (up to {max_github_pages} pages) ---")
    github_stats = ingest_github_repository(
        db=db,
        owner="spring-projects",
        repo="spring-boot",
        max_pages=max_github_pages
    )
    print("GitHub stats:", github_stats)

    print("\n--- 4. Generating embeddings for all new chunks ---")
    embed_stats = generate_missing_embeddings(db)
    print("Embedding stats:", embed_stats)


def main():
    parser = argparse.ArgumentParser(description="OpenSource Navigator Re-Indexing Utility")
    parser.add_argument(
        "--rechunk",
        action="store_true",
        help="Re-slice existing documents with latest chunking logic and re-embed (no network required)."
    )
    parser.add_argument(
        "--full-reset",
        action="store_true",
        help="Wipe all tables and re-crawl larger corpus from web and GitHub from scratch."
    )
    parser.add_argument(
        "--doc-pages",
        type=int,
        default=40,
        help="Number of documentation pages to crawl (default: 40)"
    )
    parser.add_argument(
        "--github-pages",
        type=int,
        default=3,
        help="Number of GitHub API pages to fetch (default: 3)"
    )

    args = parser.parse_args()
    db = SessionLocal()

    try:
        if args.rechunk:
            rechunk_existing_documents(db)
        elif args.full_reset:
            full_reset_and_ingest(
                db=db,
                max_doc_pages=args.doc_pages,
                max_github_pages=args.github_pages
            )
        else:
            print("Please specify an action:")
            print("  python reset_and_reindex.py --rechunk      (Fast: re-chunk existing DB docs)")
            print("  python reset_and_reindex.py --full-reset  (Clean: wipe & re-scrape larger corpus)")
    finally:
        db.close()


if __name__ == "__main__":
    main()
