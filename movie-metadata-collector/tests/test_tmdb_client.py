"""TMDb authentication and resilience tests with no real network access."""

import httpx
import pytest

from app.config import Settings
from app.services.tmdb_client import (
    MissingTMDbTokenError,
    TMDbAPIError,
    TMDbClient,
)


def settings(**overrides) -> Settings:
    return Settings(
        _env_file=None,
        tmdb_read_access_token=None,
        tmdb_max_retries=3,
        tmdb_backoff_seconds=0,
        **overrides,
    )


def test_client_sends_bearer_authorization_header() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == "Bearer secret-test-token"
        return httpx.Response(200, json={"genres": []})

    client = TMDbClient(
        token="secret-test-token",
        settings=settings(),
        transport=httpx.MockTransport(handler),
    )
    assert client.get_genres() == {"genres": []}
    client.close()


def test_missing_token_has_clear_error() -> None:
    with pytest.raises(MissingTMDbTokenError, match="TMDB_READ_ACCESS_TOKEN"):
        TMDbClient(settings=settings())


@pytest.mark.parametrize("status_code", [429, 500])
def test_temporary_response_is_retried(status_code: int) -> None:
    calls = 0

    def handler(_: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls < 3:
            return httpx.Response(status_code, json={"status_message": "try later"})
        return httpx.Response(200, json={"results": []})

    client = TMDbClient(
        token="test", settings=settings(), transport=httpx.MockTransport(handler)
    )
    assert client.get_popular_movies() == {"results": []}
    assert calls == 3
    client.close()


def test_timeout_is_retried() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise httpx.ReadTimeout("slow upstream", request=request)
        return httpx.Response(200, json={"genres": []})

    client = TMDbClient(
        token="test", settings=settings(), transport=httpx.MockTransport(handler)
    )
    assert client.get_genres() == {"genres": []}
    assert calls == 2
    client.close()


def test_non_retryable_api_error_is_mapped() -> None:
    transport = httpx.MockTransport(
        lambda _: httpx.Response(401, json={"status_message": "Invalid token"})
    )
    client = TMDbClient(token="bad", settings=settings(), transport=transport)
    with pytest.raises(TMDbAPIError, match="401: Invalid token"):
        client.get_genres()
    client.close()


def test_movie_images_fetches_metadata_endpoint_with_language_filters() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/3/movie/27205/images"
        assert request.url.params["language"] == "zh-TW"
        assert request.url.params["include_image_language"] == "zh,en,null"
        return httpx.Response(
            200,
            json={"id": 27205, "backdrops": [], "logos": [], "posters": []},
        )

    client = TMDbClient(
        token="test", settings=settings(), transport=httpx.MockTransport(handler)
    )
    payload = client.get_movie_images(
        27205,
        language="zh-TW",
        include_image_language="zh,en,null",
    )

    assert payload["id"] == 27205
    client.close()
