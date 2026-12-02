import uuid

from sqlalchemy import (
    Integer,
    Text,
    ForeignKey,
    String,
    UniqueConstraint,
    Uuid,
    Column,
)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column, relationship

from pgvector.sqlalchemy import Vector

from app.db.base import Base, TimestampMixin


class DocumentChunk(Base, TimestampMixin):

    __tablename__ = "document_chunks"

    __table_args__ = (
        UniqueConstraint(
            "document_id",
            "chunk_index",
            "chunking_version",
            name="uq_document_chunk_version"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    document_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    chunk_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    content_tsv = Column(
        TSVECTOR,
        nullable=True
    )

    embedding = mapped_column(
        Vector(384),
        nullable=True
    )

    chunk_metadata: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict
    )

    chunking_version: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="v1"
    )

    embedding_model: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    document = relationship(
        "Document",
        back_populates="chunks"
    )
