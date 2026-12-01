
from datetime import datetime, timezone

from sqlalchemy import select, delete
from sqlalchemy.orm import Session

from app.models.data_source import DataSource, SourceKind
from app.models.document import Document, SourceType
from app.models.document_chunk import DocumentChunk


def get_or_create_data_source(
    db: Session,
    source_kind: SourceKind,
    name: str,
    external_id: str,
    base_url: str,
    description: str | None = None,
) -> DataSource:

    statement = select(DataSource).where(
        DataSource.source_kind == source_kind,
        DataSource.external_id == external_id
    )

    data_source = db.scalar(statement)

    if data_source:
        return data_source

    data_source = DataSource(
        source_kind=source_kind,
        name=name,
        external_id=external_id,
        base_url=base_url,
        description=description
    )

    db.add(data_source)
    db.flush()

    return data_source


def save_document(
    db: Session,
    data_source: DataSource,
    document_data: dict
) -> tuple[str, Document]:

    source_type = SourceType(document_data["source_type"])
    external_id = document_data["external_id"]

    statement = select(Document).where(
        Document.data_source_id == data_source.id,
        Document.source_type == source_type,
        Document.external_id == external_id
    )

    existing = db.scalar(statement)
    now = datetime.now(timezone.utc)

    if existing is None:
        document = Document(
            data_source_id=data_source.id,
            source_type=source_type,
            external_id=external_id,
            title=document_data["title"],
            content=document_data["content"],
            source_url=document_data["source_url"],
            document_metadata=document_data.get("metadata", {}),
            content_hash=document_data["content_hash"],
            source_created_at=document_data.get("source_created_at"),
            source_updated_at=document_data.get("source_updated_at"),
            fetched_at=now
        )

        db.add(document)
        db.flush()

        return "created", document

    if existing.content_hash == document_data["content_hash"]:
        existing.fetched_at = now
        return "skipped", existing

    existing.title = document_data["title"]
    existing.content = document_data["content"]
    existing.source_url = document_data["source_url"]
    existing.document_metadata = document_data.get("metadata", {})
    existing.content_hash = document_data["content_hash"]
    existing.source_created_at = document_data.get("source_created_at")
    existing.source_updated_at = document_data.get("source_updated_at")
    existing.fetched_at = now

    db.flush()

    return "updated", existing


def save_document_chunks(
    db: Session,
    document: Document,
    chunks: list[dict]
) -> None:
    """
    Replace the existing chunks for a document.
    """

    # Remove old chunks before inserting regenerated chunks.
    db.execute(
        delete(DocumentChunk).where(
            DocumentChunk.document_id == document.id
        )
    )

    for index, chunk in enumerate(chunks):
        db.add(
            DocumentChunk(
                document_id=document.id,
                chunk_index=index,
                content=chunk["content"],
                chunk_metadata=chunk.get("chunk_metadata", {}),
                chunking_version=chunk["chunking_version"],
                embedding=None,
                embedding_model=None
            )
        )

    db.flush()
