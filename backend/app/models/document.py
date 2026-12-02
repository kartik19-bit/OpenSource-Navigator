import uuid
from datetime import datetime
from enum import Enum

from sqlalchemy import (
    String,
    Text,
    ForeignKey,
    Enum as SQLAlchemyEnum,
    DateTime,
    JSON,
    UniqueConstraint,
    Index,
    Uuid
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class SourceType(str, Enum):
    GITHUB_ISSUE = "github_issue"
    GITHUB_PR = "github_pr"
    GITHUB_RELEASE = "github_release"
    DOCUMENTATION = "documentation"


class Document(Base, TimestampMixin):

    __tablename__ = "documents"

    __table_args__ = (
        UniqueConstraint(
            "data_source_id",
            "source_type",
            "external_id",
            name="uq_document_source"
        ),
        Index(
            "ix_document_data_source",
            "data_source_id"
        ),
        Index(
            "ix_document_source_type",
            "source_type"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    data_source_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("data_sources.id"),
        nullable=False
    )

    source_type: Mapped[SourceType] = mapped_column(
        SQLAlchemyEnum(SourceType),
        nullable=False
    )

    external_id: Mapped[str] = mapped_column(
        String(512),
        nullable=False
    )

    title: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    source_url: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    document_metadata: Mapped[dict] = mapped_column(
        "metadata",
        JSON,
        default=dict,
        nullable=False
    )

    content_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False
    )

    source_created_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    source_updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    data_source = relationship(
        "DataSource",
        back_populates="documents"
    )

    chunks = relationship(
        "DocumentChunk",
        back_populates="document",
        cascade="all, delete-orphan",
        passive_deletes=True
    )
