"""Persistence and query operations for TMDb movie image metadata."""

from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Movie, MovieImage
from app.utils.datetime_utils import utc_now

TMDB_IMAGE_GROUPS = {
    "backdrops": "backdrop",
    "logos": "logo",
    "posters": "poster",
}


@dataclass
class ImageUpsertStats:
    """Mutation counters produced by one image metadata snapshot."""

    requested: int = 0
    created: int = 0
    updated: int = 0
    skipped: int = 0


class MovieImageRepository:
    """Store image metadata and query galleries without handling image bytes."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def get_movie_by_tmdb_id(self, tmdb_id: int) -> Movie | None:
        """Return the local movie used as the image metadata owner."""

        return self.session.scalar(select(Movie).where(Movie.tmdb_id == tmdb_id))

    def sync_snapshot(
        self, movie: Movie, payload: dict[str, Any]
    ) -> ImageUpsertStats:
        """Upsert a TMDb image response and remove stale metadata rows."""

        stats = ImageUpsertStats()
        existing = {
            (image.image_type, image.file_path): image
            for image in self.session.scalars(
                select(MovieImage).where(MovieImage.movie_id == movie.id)
            )
        }
        seen: set[tuple[str, str]] = set()
        synchronized_types: set[str] = set()

        for response_key, image_type in TMDB_IMAGE_GROUPS.items():
            items = payload.get(response_key)
            if not isinstance(items, list):
                continue
            synchronized_types.add(image_type)
            stats.requested += len(items)
            for item in items:
                if not isinstance(item, dict) or not item.get("file_path"):
                    stats.skipped += 1
                    continue
                key = (image_type, item["file_path"])
                if key in seen:
                    stats.skipped += 1
                    continue
                seen.add(key)
                image = existing.get(key)
                if image is None:
                    image = MovieImage(
                        movie=movie,
                        image_type=image_type,
                        file_path=item["file_path"],
                    )
                    self.session.add(image)
                    stats.created += 1
                    self._apply_metadata(image, item)
                elif self._metadata_changed(image, item):
                    stats.updated += 1
                    self._apply_metadata(image, item)

        for key, image in existing.items():
            if key[0] in synchronized_types and key not in seen:
                self.session.delete(image)
                stats.updated += 1

        self.session.flush()
        return stats

    def list_by_movie(
        self,
        tmdb_id: int,
        *,
        image_type: str | None = None,
        language: str | None = None,
    ) -> tuple[Movie | None, list[MovieImage]]:
        """Return a movie and its ordered, optionally filtered image metadata."""

        movie = self.get_movie_by_tmdb_id(tmdb_id)
        if movie is None:
            return None, []
        statement = select(MovieImage).where(MovieImage.movie_id == movie.id)
        if image_type is not None:
            statement = statement.where(MovieImage.image_type == image_type)
        if language == "null":
            statement = statement.where(MovieImage.iso_639_1.is_(None))
        elif language is not None:
            statement = statement.where(MovieImage.iso_639_1 == language)
        statement = statement.order_by(
            MovieImage.image_type,
            MovieImage.vote_count.desc(),
            MovieImage.vote_average.desc(),
            MovieImage.file_path,
        )
        return movie, list(self.session.scalars(statement).all())

    @staticmethod
    def _metadata_changed(image: MovieImage, item: dict[str, Any]) -> bool:
        return any(
            (
                image.aspect_ratio != item.get("aspect_ratio"),
                image.width != item.get("width"),
                image.height != item.get("height"),
                image.iso_639_1 != item.get("iso_639_1"),
                image.vote_average != item.get("vote_average"),
                image.vote_count != item.get("vote_count"),
            )
        )

    @staticmethod
    def _apply_metadata(image: MovieImage, item: dict[str, Any]) -> None:
        image.aspect_ratio = item.get("aspect_ratio")
        image.width = item.get("width")
        image.height = item.get("height")
        image.iso_639_1 = item.get("iso_639_1")
        image.vote_average = item.get("vote_average")
        image.vote_count = item.get("vote_count")
        image.updated_at = utc_now()
