import uuid
from datetime import datetime
from enum import Enum

from sqlalchemy import (
    String,
    Text,
    Boolean,
    DateTime,
    Enum as SQLAlchemyEnum,
    Uuid,
    Index,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class SourceKind(str, Enum):
    GITHUB_REPOSITORY = "github_repository"
    DOCUMENTATION_SITE = "documentation_site"
    WEBSITE = "website"


class DataSource(Base, TimestampMixin):

    __tablename__ = "data_sources"

    __table_args__ = (
        Index("ix_data_source_kind", "source_kind"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    source_kind: Mapped[SourceKind] = mapped_column(
        SQLAlchemyEnum(SourceKind),
        nullable=False
    )

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    external_id: Mapped[str] = mapped_column(
        String(512),
        unique=True,
        nullable=False
    )

    base_url: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    source_metadata: Mapped[dict] = mapped_column(
        "metadata",
        JSONB,
        default=dict,
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    last_synced_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    documents = relationship(
        "Document",
        back_populates="data_source",
        cascade="all, delete-orphan"
    )

    ingestion_runs = relationship(
        "IngestionRun",
        back_populates="data_source"
    )