"""ETL orchestration from TMDb JSON to normalized database records."""

import logging
from collections.abc import Callable
from dataclasses import asdict, dataclass
from typing import Any

from sqlalchemy.orm import Session

from app.db.models import SyncRun
from app.repositories.genre_repository import GenreRepository
from app.repositories.image_repository import MovieImageRepository
from app.repositories.movie_repository import MovieRepository
from app.repositories.sync_repository import SyncRepository
from app.services.tmdb_client import TMDbClient

logger = logging.getLogger(__name__)


class MovieNotFoundForImageSyncError(ValueError):
    """Raised when image metadata has no local movie owner."""


@dataclass
class SyncReport:
    """Counters and audit identifier for one synchronization task."""

    requested: int = 0
    created: int = 0
    updated: int = 0
    failed: int = 0
    skipped: int = 0
    sync_run_id: int | None = None

    def to_dict(self) -> dict[str, int | None]:
        """Return JSON-friendly counters."""

        return asdict(self)


class MovieSyncService:
    """Coordinate remote reads, transaction-safe upserts, and durable audit logs."""

    def __init__(self, session: Session, client: TMDbClient) -> None:
        self.session = session
        self.client = client
        self.movies = MovieRepository(session)
        self.genres = GenreRepository(session)
        self.images = MovieImageRepository(session)
        self.sync_runs = SyncRepository(session)

    def sync_genres(self, language: str = "zh-TW") -> SyncReport:
        """Synchronize the TMDb genre dictionary and record the task outcome."""

        report = SyncReport()
        sync_run = self._start_run("genres", {"language": language})
        try:
            for item in self.client.get_genres(language).get("genres", []):
                report.requested += 1
                _, created = self.genres.upsert(item)
                report.created += int(created)
                report.updated += int(not created)
            self.session.commit()
        except Exception as exc:
            self.session.rollback()
            report.failed += 1
            self._record_error(sync_run, exc, stage="genres")
            self._finish_run(sync_run, report, status="failed")
            raise
        return self._finish_run(sync_run, report)

    def sync_popular(self, pages: int = 1, language: str = "zh-TW") -> SyncReport:
        """Synchronize detailed records for pages of popular movies."""

        return self._sync_pages(
            "popular",
            lambda page: self.client.get_popular_movies(page, language),
            pages,
            language,
            {"pages": pages, "language": language},
        )

    def sync_search(
        self, query: str, pages: int = 1, language: str = "zh-TW"
    ) -> SyncReport:
        """Synchronize detailed records returned by a title search."""

        return self._sync_pages(
            "search",
            lambda page: self.client.search_movies(query, page, language),
            pages,
            language,
            {"query": query, "pages": pages, "language": language},
        )

    def sync_movie(self, tmdb_id: int, language: str = "zh-TW") -> SyncReport:
        """Synchronize one movie detail and its credits."""

        sync_run = self._start_run(
            "movie", {"tmdb_id": tmdb_id, "language": language}
        )
        report = self._sync_movie_item(sync_run, tmdb_id, language)
        return self._finish_run(sync_run, report)

    def sync_images(
        self,
        tmdb_id: int,
        *,
        language: str | None = None,
        include_image_language: str | None = None,
    ) -> SyncReport:
        """Synchronize image metadata for one locally collected movie."""

        parameters: dict[str, Any] = {"tmdb_id": tmdb_id}
        if language is not None:
            parameters["language"] = language
        if include_image_language is not None:
            parameters["include_image_language"] = include_image_language
        sync_run = self._start_run("images", parameters)
        report = SyncReport()
        try:
            movie = self.images.get_movie_by_tmdb_id(tmdb_id)
            if movie is None:
                raise MovieNotFoundForImageSyncError(
                    f"TMDb movie {tmdb_id} must be synchronized before its images"
                )
            payload = self.client.get_movie_images(
                tmdb_id,
                language=language,
                include_image_language=include_image_language,
            )
            stats = self.images.sync_snapshot(movie, payload)
            report.requested = stats.requested
            report.created = stats.created
            report.updated = stats.updated
            report.skipped = stats.skipped
            self.session.commit()
        except Exception as exc:
            self.session.rollback()
            report.failed = 1
            self._record_error(
                sync_run,
                exc,
                stage="images",
                tmdb_id=tmdb_id,
            )
            logger.exception("Failed to synchronize images for TMDb movie %s", tmdb_id)
            return self._finish_run(sync_run, report, status="failed")
        return self._finish_run(sync_run, report)

    def _sync_pages(
        self,
        sync_type: str,
        fetch_page: Callable[[int], dict[str, Any]],
        pages: int,
        language: str,
        parameters: dict[str, Any],
    ) -> SyncReport:
        report = SyncReport()
        sync_run = self._start_run(sync_type, parameters)
        seen: set[int] = set()
        for page in range(1, pages + 1):
            try:
                payload = fetch_page(page)
            except Exception as exc:
                self.session.rollback()
                report.failed += 1
                self._record_error(sync_run, exc, stage="fetch_page", page=page)
                self._finish_run(sync_run, report, status="failed")
                raise

            for summary in payload.get("results", []):
                tmdb_id = summary.get("id")
                if not isinstance(tmdb_id, int) or tmdb_id in seen:
                    report.skipped += 1
                    continue
                seen.add(tmdb_id)
                item_report = self._sync_movie_item(
                    sync_run, tmdb_id, language, page=page
                )
                report.requested += item_report.requested
                report.created += item_report.created
                report.updated += item_report.updated
                report.failed += item_report.failed
        return self._finish_run(sync_run, report)

    def _sync_movie_item(
        self,
        sync_run: SyncRun,
        tmdb_id: int,
        language: str,
        *,
        page: int | None = None,
    ) -> SyncReport:
        """Synchronize one item inside an existing task-level audit run."""

        report = SyncReport(requested=1)
        try:
            detail = self.client.get_movie_detail(tmdb_id, language)
            credits = self.client.get_movie_credits(tmdb_id, language)
            _, created = self.movies.upsert(detail, credits)
            self.session.commit()
            report.created = int(created)
            report.updated = int(not created)
        except Exception as exc:
            self.session.rollback()
            report.failed = 1
            self._record_error(
                sync_run,
                exc,
                stage="movie",
                tmdb_id=tmdb_id,
                page=page,
            )
            logger.exception("Failed to synchronize TMDb movie %s", tmdb_id)
        return report

    def _start_run(self, sync_type: str, parameters: dict[str, Any]) -> SyncRun:
        sync_run = self.sync_runs.start(sync_type, parameters)
        self.session.commit()
        return sync_run

    def _record_error(
        self,
        sync_run: SyncRun,
        exception: Exception,
        *,
        stage: str,
        tmdb_id: int | None = None,
        page: int | None = None,
    ) -> None:
        self.sync_runs.add_error(
            sync_run,
            exception,
            stage=stage,
            tmdb_id=tmdb_id,
            page=page,
        )
        self.session.commit()

    def _finish_run(
        self,
        sync_run: SyncRun,
        report: SyncReport,
        *,
        status: str | None = None,
    ) -> SyncReport:
        if status is None:
            if report.failed == 0:
                status = "succeeded"
            elif report.created + report.updated > 0:
                status = "completed_with_errors"
            else:
                status = "failed"
        self.sync_runs.finish(sync_run, report, status)
        self.session.commit()
        report.sync_run_id = sync_run.id
        return report
