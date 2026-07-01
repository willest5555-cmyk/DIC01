"""Read-side service for movie image galleries and safe TMDb URLs."""

from urllib.parse import quote

from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.db.models import Movie, MovieImage
from app.repositories.image_repository import MovieImageRepository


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

        safe_path = quote(file_path.lstrip("/"), safe="/._-")
        return f"{self.settings.tmdb_image_base_url.rstrip('/')}/original/{safe_path}"
