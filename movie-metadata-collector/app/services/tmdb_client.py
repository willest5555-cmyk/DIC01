"""Resilient synchronous client for the official TMDb v3 API."""

import logging
from typing import Any

import httpx

from app.config import Settings, get_settings
from app.utils.retry import retry_with_backoff

logger = logging.getLogger(__name__)


class TMDbError(RuntimeError):
    """Base exception for TMDb integration failures."""


class MissingTMDbTokenError(TMDbError):
    """Raised when a remote operation is attempted without a token."""


class TMDbAPIError(TMDbError):
    """Raised for non-success API responses or transport failures."""


class TMDbClient:
    """Minimal TMDb client with timeouts, retry, and rate-limit awareness."""

    def __init__(
        self,
        token: str | None = None,
        *,
        settings: Settings | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.token = token or self.settings.tmdb_read_access_token
        if not self.token:
            raise MissingTMDbTokenError(
                "TMDB_READ_ACCESS_TOKEN is required for TMDb sync commands"
            )
        self._client = httpx.Client(
            base_url=self.settings.tmdb_base_url.rstrip("/"),
            headers={
                "Authorization": f"Bearer {self.token}",
                "Accept": "application/json",
            },
            timeout=self.settings.tmdb_timeout_seconds,
            transport=transport,
        )

    def __enter__(self) -> "TMDbClient":
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def close(self) -> None:
        """Close the underlying HTTP connection pool."""

        self._client.close()

    def _request(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        def operation() -> dict[str, Any]:
            try:
                response = self._client.get(path, params=params)
            except (httpx.TimeoutException, httpx.NetworkError) as exc:
                raise TMDbAPIError(f"TMDb transport error: {exc}") from exc

            if response.status_code in {429, 500, 502, 503, 504}:
                raise TMDbAPIError(
                    f"TMDb temporary error ({response.status_code})"
                )
            if response.is_error:
                message = "request failed"
                try:
                    message = response.json().get("status_message", message)
                except ValueError:
                    pass
                raise TMDbAPIError(f"TMDb error {response.status_code}: {message}")
            try:
                payload = response.json()
            except ValueError as exc:
                raise TMDbAPIError("TMDb returned invalid JSON") from exc
            if not isinstance(payload, dict):
                raise TMDbAPIError("TMDb returned an unexpected payload")
            return payload

        return retry_with_backoff(
            operation,
            attempts=max(1, self.settings.tmdb_max_retries),
            base_delay=self.settings.tmdb_backoff_seconds,
            retry_if=lambda exc: isinstance(exc, TMDbAPIError)
            and ("temporary error" in str(exc) or "transport error" in str(exc)),
        )

    def get_popular_movies(self, page: int = 1, language: str = "zh-TW") -> dict[str, Any]:
        """Fetch one page of popular movies."""

        return self._request("/movie/popular", {"page": page, "language": language})

    def search_movies(
        self, query: str, page: int = 1, language: str = "zh-TW"
    ) -> dict[str, Any]:
        """Search for movies by title."""

        return self._request(
            "/search/movie", {"query": query, "page": page, "language": language}
        )

    def get_movie_detail(self, tmdb_id: int, language: str = "zh-TW") -> dict[str, Any]:
        """Fetch detailed metadata for one movie."""

        return self._request(f"/movie/{tmdb_id}", {"language": language})

    def get_movie_credits(self, tmdb_id: int, language: str = "zh-TW") -> dict[str, Any]:
        """Fetch cast and crew for one movie."""

        return self._request(f"/movie/{tmdb_id}/credits", {"language": language})

    def get_movie_images(
        self,
        tmdb_id: int,
        *,
        language: str | None = None,
        include_image_language: str | None = None,
    ) -> dict[str, Any]:
        """Fetch movie image metadata without downloading image files."""

        params: dict[str, Any] = {}
        if language is not None:
            params["language"] = language
        if include_image_language is not None:
            params["include_image_language"] = include_image_language
        return self._request(f"/movie/{tmdb_id}/images", params)

    def get_genres(self, language: str = "zh-TW") -> dict[str, Any]:
        """Fetch the movie genre dictionary."""

        return self._request("/genre/movie/list", {"language": language})

    def discover_movies(
        self,
        page: int = 1,
        language: str = "zh-TW",
        sort_by: str = "popularity.desc",
        primary_release_year: int | None = None,
        with_genres: str | None = None,
    ) -> dict[str, Any]:
        """Discover movies with optional year and genre filters."""

        params: dict[str, Any] = {
            "page": page,
            "language": language,
            "sort_by": sort_by,
        }
        if primary_release_year is not None:
            params["primary_release_year"] = primary_release_year
        if with_genres is not None:
            params["with_genres"] = with_genres
        return self._request("/discover/movie", params)
