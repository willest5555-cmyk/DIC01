"""Persistence operations for synchronization run history and errors."""

from typing import Any

from sqlalchemy.orm import Session

from app.db.models import SyncError, SyncRun
from app.utils.datetime_utils import utc_now


class SyncRepository:
    """Persist sync audit records without owning transaction boundaries."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def start(self, sync_type: str, parameters: dict[str, Any]) -> SyncRun:
        """Create a running sync record and assign its database identifier."""

        sync_run = SyncRun(
            sync_type=sync_type,
            status="running",
            parameters=parameters,
        )
        self.session.add(sync_run)
        self.session.flush()
        return sync_run

    def add_error(
        self,
        sync_run: SyncRun,
        exception: Exception,
        *,
        stage: str,
        tmdb_id: int | None = None,
        page: int | None = None,
    ) -> SyncError:
        """Add a sanitized error record linked to one sync run."""

        error = SyncError(
            sync_run_id=sync_run.id,
            tmdb_id=tmdb_id,
            page=page,
            stage=stage,
            error_type=type(exception).__name__,
            message=str(exception)[:4000],
        )
        self.session.add(error)
        self.session.flush()
        return error

    def finish(self, sync_run: SyncRun, report: Any, status: str) -> None:
        """Finalize status, counters, and completion timestamp."""

        sync_run.status = status
        sync_run.requested = report.requested
        sync_run.created = report.created
        sync_run.updated = report.updated
        sync_run.failed = report.failed
        sync_run.skipped = report.skipped
        sync_run.completed_at = utc_now()
        self.session.flush()
