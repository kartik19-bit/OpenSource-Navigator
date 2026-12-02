import uuid
from enum import Enum

from sqlalchemy import (
    Integer,
    String,
    Text,
    ForeignKey,
    DateTime,
    Enum as SQLAlchemyEnum,
    Uuid
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime, timezone

from app.db.base import Base


class IngestionStatus(str, Enum):
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    PARTIAL = "partial"


class IngestionRun(Base):

    __tablename__ = "ingestion_runs"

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

    source_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    status: Mapped[IngestionStatus] = mapped_column(
        SQLAlchemyEnum(IngestionStatus),
        default=IngestionStatus.RUNNING,
        nullable=False
    )

    records_fetched: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    records_created: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    records_updated: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    records_skipped: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    records_failed: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    data_source = relationship(
        "DataSource",
        back_populates="ingestion_runs"
    )