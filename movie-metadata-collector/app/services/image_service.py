"""Read-side service for movie image galleries and safe TMDb URLs."""

from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.db.models import Movie, MovieImage
from app.repositories.image_repository import MovieImageRepository
from app.utils.image_url import build_tmdb_image_url


class MovieImageService:
    """Query image metadata and build URLs without fetching image binaries."""

    def __init__(self, session: Session, settings: Settings | None = None) -> None:
        self.repository = MovieImageRepository(session)
        self.settings = settings or get_settings()

    def get_gallery(
        self,
        tmdb_id: int,
        *,
        image_type: str | None = None,
        language: str | None = None,
    ) -> tuple[Movie | None, list[MovieImage]]:
        """Return locally stored metadata for one movie gallery."""

        return self.repository.list_by_movie(
            tmdb_id, image_type=image_type, language=language
        )

    def original_url(self, file_path: str) -> str:
        """Build an original-size TMDb CDN URL from a metadata file path."""

        url = build_tmdb_image_url(
            self.settings.tmdb_image_base_url,
            file_path,
            size="original",
        )
        if url is None:  # file_path is required by the ORM; keeps the return type strict.
            raise ValueError("Movie image file_path is required")
        return url
