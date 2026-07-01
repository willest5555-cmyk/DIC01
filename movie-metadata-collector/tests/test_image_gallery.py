"""TMDb image metadata synchronization and gallery API tests."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.cli import build_parser
from app.db.models import MovieImage, SyncError, SyncRun
from app.services.movie_sync_service import MovieSyncService
from app.utils.image_url import build_tmdb_image_url


class FakeImageClient:
    """Deterministic metadata-only response with one duplicate poster."""

    def get_movie_images(
        self,
        tmdb_id: int,
        *,
        language: str | None = None,
        include_image_language: str | None = None,
    ) -> dict:
        return {
            "id": tmdb_id,
            "backdrops": [
                {
                    "aspect_ratio": 1.778,
                    "file_path": "/backdrop.jpg",
                    "height": 1080,
                    "iso_639_1": None,
                    "vote_average": 5.5,
                    "vote_count": 10,
                    "width": 1920,
                }
            ],
            "logos": [
                {
                    "aspect_ratio": 2.0,
                    "file_path": "/logo.png",
                    "height": 500,
                    "iso_639_1": "en",
                    "vote_average": 4.0,
                    "vote_count": 2,
                    "width": 1000,
                }
            ],
            "posters": [
                {
                    "aspect_ratio": 0.667,
                    "file_path": "/poster.jpg",
                    "height": 1500,
                    "iso_639_1": "en",
                    "vote_average": 5.2,
                    "vote_count": 8,
                    "width": 1000,
                },
                {
                    "aspect_ratio": 0.667,
                    "file_path": "/poster.jpg",
                    "height": 1500,
                    "iso_639_1": "en",
                    "vote_average": 5.2,
                    "vote_count": 8,
                    "width": 1000,
                },
            ],
        }


def test_sync_images_is_idempotent_and_metadata_only(seeded_db: Session) -> None:
    service = MovieSyncService(seeded_db, FakeImageClient())

    first = service.sync_images(27205, include_image_language="en,null")
    second = service.sync_images(27205, include_image_language="en,null")

    assert (first.requested, first.created, first.skipped, first.failed) == (4, 3, 1, 0)
    assert (second.requested, second.created, second.updated, second.failed) == (
        4,
        0,
        0,
        0,
    )
    assert seeded_db.scalar(select(func.count(MovieImage.id))) == 3
    assert seeded_db.scalar(select(func.count(SyncRun.id))) == 2
    assert seeded_db.scalar(select(func.count(SyncError.id))) == 0
    assert {column.name for column in MovieImage.__table__.columns}.isdisjoint(
        {"blob", "binary", "content", "data"}
    )


def test_sync_images_records_missing_local_movie(seeded_db: Session) -> None:
    report = MovieSyncService(seeded_db, FakeImageClient()).sync_images(999999)

    sync_run = seeded_db.get(SyncRun, report.sync_run_id)
    error = seeded_db.scalar(select(SyncError))
    assert report.failed == 1
    assert sync_run is not None
    assert sync_run.sync_type == "images"
    assert sync_run.status == "failed"
    assert error is not None
    assert error.stage == "images"
    assert error.tmdb_id == 999999


def test_image_gallery_returns_computed_urls_and_filters(
    client, seeded_db: Session
) -> None:
    movie_id = seeded_db.scalar(
        select(MovieImage.movie_id).limit(1)
    )
    assert movie_id is None
    service = MovieSyncService(seeded_db, FakeImageClient())
    service.sync_images(27205)

    response = client.get("/api/v1/movies/27205/images")
    posters = client.get(
        "/api/v1/movies/27205/images", params={"image_type": "poster"}
    )
    neutral = client.get(
        "/api/v1/movies/27205/images", params={"language": "null"}
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["meta"] == {
        "total": 3,
        "backdrops": 1,
        "logos": 1,
        "posters": 1,
    }
    assert all(
        item["original_url"].startswith("https://image.tmdb.org/t/p/original/")
        for item in payload["data"]["images"]
    )
    assert posters.json()["meta"]["posters"] == 1
    assert {item["image_type"] for item in posters.json()["data"]["images"]} == {
        "poster"
    }
    assert neutral.json()["meta"]["backdrops"] == 1


def test_image_gallery_handles_empty_and_missing_movies(client) -> None:
    empty = client.get("/api/v1/movies/10/images")
    missing = client.get("/api/v1/movies/999999/images")

    assert empty.status_code == 200
    assert empty.json()["meta"]["total"] == 0
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "MOVIE_NOT_FOUND"


def test_image_gallery_openapi_and_cli_contract(client) -> None:
    operation = client.get("/openapi.json").json()["paths"][
        "/api/v1/movies/{tmdb_id}/images"
    ]["get"]
    response_schema = operation["responses"]["200"]["content"]["application/json"][
        "schema"
    ]
    args = build_parser().parse_args(
        [
            "sync-images",
            "--tmdb-id",
            "27205",
            "--include-image-language",
            "zh,en,null",
        ]
    )

    assert response_schema["$ref"].endswith("/MovieImageGalleryResponse")
    assert args.command == "sync-images"
    assert args.tmdb_id == 27205
    assert args.include_image_language == "zh,en,null"


def test_image_url_builder_rejects_unknown_sizes() -> None:
    import pytest

    with pytest.raises(ValueError, match="Unsupported TMDb image size"):
        build_tmdb_image_url(
            "https://image.tmdb.org/t/p",
            "/poster.jpg",
            size="javascript:alert(1)",
        )
