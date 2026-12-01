import sys
from pathlib import Path

_backend_root = str(Path(__file__).resolve().parent.parent)
if _backend_root not in sys.path:
    sys.path.insert(0, _backend_root)

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.database import SessionLocal
from app.models.document import Document, SourceType
from app.ingestion.chunking import (
    chunk_github_document,
    get_recursive_splitter,
    CHUNKING_VERSION,
)
from app.ingestion.persistence import save_document_chunks


def backfill_chunks():

    stats = {
        "processed": 0,
        "skipped": 0,
        "failed": 0,
        "chunks_created": 0,
    }

    db = SessionLocal()

    try:
        # Fetch documents and their existing chunks.
        statement = (
            select(Document)
            .options(selectinload(Document.chunks))
            .order_by(Document.created_at)
        )

        documents = db.scalars(statement).all()

        print(f"Total documents found: {len(documents)}")

        splitter = get_recursive_splitter()

        for document in documents:

            # Don't regenerate existing chunks.
            if document.chunks:
                stats["skipped"] += 1
                continue

            try:
                if document.source_type == SourceType.DOCUMENTATION:

                    split_contents = splitter.split_text(
                        document.content
                    )

                    chunks = [
                        {
                            "content": content,
                            "chunk_metadata": {
                                "source_url": document.source_url,
                                "chunking_method": "recursive_backfill",
                            },
                            "chunking_version": CHUNKING_VERSION,
                        }
                        for content in split_contents
                        if content.strip()
                    ]

                else:
                    chunks = chunk_github_document(
                        content=document.content,
                        source_url=document.source_url,
                    )

                with db.begin_nested():

                    save_document_chunks(
                        db=db,
                        document=document,
                        chunks=chunks,
                    )

                stats["processed"] += 1
                stats["chunks_created"] += len(chunks)

                print(
                    f"Processed: {document.external_id} "
                    f"| Chunks: {len(chunks)}"
                )

            except Exception as exc:
                stats["failed"] += 1

                print(
                    f"Failed: {document.external_id} | {exc}"
                )

        db.commit()

        print("\nBackfill completed!")
        print(stats)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    backfill_chunks()