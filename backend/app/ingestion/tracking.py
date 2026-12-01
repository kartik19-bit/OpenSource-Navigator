from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.ingestion_run import (
    IngestionRun,
    IngestionStatus,
)


def start_ingestion_run(
    db: Session,
    data_source_id,
    source_type: str
) -> IngestionRun:

    run = IngestionRun(
        data_source_id=data_source_id,
        source_type=source_type,
        status=IngestionStatus.RUNNING,
        started_at=datetime.now(timezone.utc)
    )

    db.add(run)
    db.flush()

    return run


def complete_ingestion_run(
    run: IngestionRun,
    stats: dict
) -> None:

    run.records_fetched = stats["fetched"]
    run.records_created = stats["created"]
    run.records_updated = stats["updated"]
    run.records_skipped = stats["skipped"]
    run.records_failed = stats["failed"]

    run.status = (
        IngestionStatus.PARTIAL
        if stats["failed"] > 0
        else IngestionStatus.COMPLETED
    )

    run.completed_at = datetime.now(timezone.utc)


def fail_ingestion_run(
    run: IngestionRun,
    error: Exception
) -> None:

    run.status = IngestionStatus.FAILED
    run.error_message = str(error)
    run.completed_at = datetime.now(timezone.utc)