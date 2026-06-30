"""ETL normalization, credit selection, and idempotency tests."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Movie, MovieCredit, Person
from app.services.movie_sync_service import MovieSyncService


class FakeTMDbClient:
    def get_movie_detail(self, tmdb_id: int, language: str = "zh-TW") -> dict:
        return {
            "id": tmdb_id,
            "title": "測試電影",
            "original_title": "Test Movie",
            "overview": None,
            "release_date": "2025-02-30",
            "runtime": None,
            "original_language": "en",
            "popularity": 12.5,
            "vote_average": 7.8,
            "vote_count": 200,
            "poster_path": None,
            "genres": [{"id": 28, "name": "Action"}],
        }

    def get_movie_credits(self, tmdb_id: int, language: str = "zh-TW") -> dict:
        return {
            "cast": [
                {
                    "id": 1,
                    "name": "Actor",
                    "known_for_department": "Acting",
                    "profile_path": None,
                    "character": "Hero",
                    "order": 0,
                }
            ],
            "crew": [
                {
                    "id": 1,
                    "name": "Actor",
                    "job": "Director",
                    "department": "Directing",
                    "known_for_department": "Directing",
                    "profile_path": None,
                },
                {"id": 3, "name": "Editor", "job": "Editor", "department": "Editing"},
            ],
        }


def test_movie_sync_is_idempotent_and_keeps_nullable_values(db: Session) -> None:
    service = MovieSyncService(db, FakeTMDbClient())
    first = service.sync_movie(99)
    second = service.sync_movie(99)

    assert first.created == 1
    assert second.updated == 1
    assert db.scalar(select(func.count(Movie.id))) == 1
    assert db.scalar(select(func.count(Person.id))) == 1
    assert db.scalar(select(func.count(MovieCredit.id))) == 2
    movie = db.scalar(select(Movie))
    assert movie is not None
    assert movie.overview is None
    assert movie.runtime is None
    assert movie.release_date is None
