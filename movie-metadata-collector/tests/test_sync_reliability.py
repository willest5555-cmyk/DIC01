"""Batch idempotency and durable synchronization audit tests."""

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import (
    Genre,
    Movie,
    MovieCredit,
    Person,
    SyncError,
    SyncRun,
    movie_genres,
)
from app.services.movie_sync_service import MovieSyncService
from app.services.tmdb_client import TMDbAPIError


class FakePopularClient:
    """Deterministic popular feed with shared people and a duplicate summary."""

    def get_popular_movies(self, page: int = 1, language: str = "zh-TW") -> dict:
        return {"results": [{"id": 101}, {"id": 102}, {"id": 101}]}

    def get_movie_detail(self, tmdb_id: int, language: str = "zh-TW") -> dict:
        return {
            "id": tmdb_id,
            "title": f"Movie {tmdb_id}",
            "original_title": f"Movie {tmdb_id}",
            "release_date": "2025-01-01",
            "runtime": 100,
            "original_language": "en",
            "popularity": float(tmdb_id),
            "vote_average": 8.0,
            "vote_count": 100,
            "genres": [
                {"id": 28, "name": "Action"},
                {"id": 28, "name": "Action"},
            ],
        }

    def get_movie_credits(self, tmdb_id: int, language: str = "zh-TW") -> dict:
        return {
            "cast": [
                {
                    "id": 1,
                    "name": "Shared Person",
                    "known_for_department": "Acting",
                    "character": "Hero",
                    "order": 0,
                },
                {
                    "id": tmdb_id + 1000,
                    "name": f"Actor {tmdb_id}",
                    "known_for_department": "Acting",
                    "character": "Friend",
                    "order": 1,
                },
                {
                    "id": 1,
                    "name": "Shared Person",
                    "known_for_department": "Acting",
                    "character": "Hero",
                    "order": 0,
                },
            ],
            "crew": [
                {
                    "id": 1,
                    "name": "Shared Person",
                    "known_for_department": "Directing",
                    "job": "Director",
                    "department": "Directing",
                },
                {
                    "id": 1,
                    "name": "Shared Person",
                    "known_for_department": "Directing",
                    "job": "Director",
                    "department": "Directing",
                },
            ],
        }


class PartiallyFailingPopularClient(FakePopularClient):
    """Popular feed where the second movie cannot be fetched."""

    def get_popular_movies(self, page: int = 1, language: str = "zh-TW") -> dict:
        return {"results": [{"id": 101}, {"id": 102}]}

    def get_movie_detail(self, tmdb_id: int, language: str = "zh-TW") -> dict:
        if tmdb_id == 102:
            raise TMDbAPIError("simulated detail failure")
        return super().get_movie_detail(tmdb_id, language)


class PageFailingPopularClient(FakePopularClient):
    """Popular feed that fails before any item is available."""

    def get_popular_movies(self, page: int = 1, language: str = "zh-TW") -> dict:
        raise TMDbAPIError("simulated page failure")


def table_counts(db: Session) -> dict[str, int]:
    """Return counts for every entity and association affected by movie sync."""

    return {
        "movies": db.scalar(select(func.count(Movie.id))) or 0,
        "genres": db.scalar(select(func.count(Genre.id))) or 0,
        "people": db.scalar(select(func.count(Person.id))) or 0,
        "movie_genres": db.scalar(select(func.count()).select_from(movie_genres)) or 0,
        "credits": db.scalar(select(func.count(MovieCredit.id))) or 0,
    }


def test_sync_popular_is_fully_idempotent(db: Session) -> None:
    service = MovieSyncService(db, FakePopularClient())

    first = service.sync_popular(pages=1)
    counts_after_first = table_counts(db)
    second = service.sync_popular(pages=1)

    assert first.created == 2
    assert first.skipped == 1
    assert second.updated == 2
    assert second.skipped == 1
    assert counts_after_first == {
        "movies": 2,
        "genres": 1,
        "people": 3,
        "movie_genres": 2,
        "credits": 6,
    }
    assert table_counts(db) == counts_after_first
    assert db.scalar(select(func.count(SyncRun.id))) == 2
    assert db.scalar(select(func.count(SyncError.id))) == 0


def test_partial_failure_is_persisted_with_item_context(db: Session) -> None:
    report = MovieSyncService(db, PartiallyFailingPopularClient()).sync_popular(pages=1)

    sync_run = db.get(SyncRun, report.sync_run_id)
    error = db.scalar(select(SyncError))
    assert sync_run is not None
    assert sync_run.status == "completed_with_errors"
    assert (sync_run.requested, sync_run.created, sync_run.failed) == (2, 1, 1)
    assert error is not None
    assert error.tmdb_id == 102
    assert error.page == 1
    assert error.stage == "movie"
    assert error.error_type == "TMDbAPIError"
    assert "simulated detail failure" in error.message


def test_page_failure_is_persisted_and_reraised(db: Session) -> None:
    service = MovieSyncService(db, PageFailingPopularClient())

    with pytest.raises(TMDbAPIError, match="simulated page failure"):
        service.sync_popular(pages=1)

    sync_run = db.scalar(select(SyncRun))
    error = db.scalar(select(SyncError))
    assert sync_run is not None
    assert sync_run.status == "failed"
    assert sync_run.failed == 1
    assert error is not None
    assert error.stage == "fetch_page"
    assert error.page == 1
