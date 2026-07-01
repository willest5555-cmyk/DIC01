"""Movie API filtering, detail errors, and validation tests."""

from fastapi.testclient import TestClient


def test_movie_list_filters_and_paginates(client: TestClient) -> None:
    response = client.get(
        "/api/v1/movies",
        params={"genre": "Action", "min_vote_average": 8, "page_size": 1},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["success"] is True
    assert payload["data"][0]["title"] == "Inception"
    assert payload["data"][0]["poster_url"].endswith(
        "/w500/inception-poster.jpg"
    )
    assert payload["data"][0]["backdrop_url"].endswith(
        "/w1280/inception-backdrop.jpg"
    )
    assert payload["meta"] == {"page": 1, "page_size": 1, "total": 1, "total_pages": 1}


def test_movie_list_supports_stable_page_navigation(client: TestClient) -> None:
    first = client.get(
        "/api/v1/movies",
        params={"page": 1, "page_size": 1, "sort_by": "title", "sort_order": "asc"},
    ).json()
    second = client.get(
        "/api/v1/movies",
        params={"page": 2, "page_size": 1, "sort_by": "title", "sort_order": "asc"},
    ).json()

    assert first["data"][0]["title"] == "Inception"
    assert second["data"][0]["title"] == "Quiet Gem"
    assert second["meta"] == {"page": 2, "page_size": 1, "total": 2, "total_pages": 2}


def test_movie_list_filters_keyword_year_and_rating(client: TestClient) -> None:
    keyword = client.get("/api/v1/movies", params={"keyword": "quiet"}).json()
    year = client.get("/api/v1/movies", params={"year": 2010}).json()
    rating = client.get(
        "/api/v1/movies", params={"min_vote_average": 8.2}
    ).json()

    assert [movie["title"] for movie in keyword["data"]] == ["Quiet Gem"]
    assert [movie["title"] for movie in year["data"]] == ["Inception"]
    assert [movie["title"] for movie in rating["data"]] == ["Inception"]


def test_movie_list_sorts_in_both_directions(client: TestClient) -> None:
    ascending = client.get(
        "/api/v1/movies",
        params={"sort_by": "vote_average", "sort_order": "asc"},
    ).json()
    descending = client.get(
        "/api/v1/movies",
        params={"sort_by": "vote_average", "sort_order": "desc"},
    ).json()

    assert [movie["title"] for movie in ascending["data"]] == [
        "Quiet Gem",
        "Inception",
    ]
    assert [movie["title"] for movie in descending["data"]] == [
        "Inception",
        "Quiet Gem",
    ]


def test_existing_movie_detail_includes_image_urls(client: TestClient) -> None:
    response = client.get("/api/v1/movies/27205")

    assert response.status_code == 200
    payload = response.json()
    assert payload["success"] is True
    assert payload["data"]["title"] == "Inception"
    assert payload["data"]["backdrop_path"] == "/inception-backdrop.jpg"
    assert payload["data"]["poster_url"].endswith("/w500/inception-poster.jpg")
    assert payload["data"]["backdrop_url"].endswith(
        "/w1280/inception-backdrop.jpg"
    )


def test_missing_movie_uses_standard_error_shape(client: TestClient) -> None:
    response = client.get("/api/v1/movies/999999")
    assert response.status_code == 404
    assert response.json() == {
        "success": False,
        "error": {"code": "MOVIE_NOT_FOUND", "message": "找不到指定的電影資料"},
    }


def test_invalid_query_parameter_uses_standard_error_shape(client: TestClient) -> None:
    response = client.get("/api/v1/movies?page=0")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_invalid_sort_field_is_rejected(client: TestClient) -> None:
    response = client.get("/api/v1/movies?sort_by=drop_table")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_movies_openapi_documents_queries_and_response_schema(
    client: TestClient,
) -> None:
    operation = client.get("/openapi.json").json()["paths"]["/api/v1/movies"]["get"]
    parameters = {item["name"]: item for item in operation["parameters"]}
    response_schema = operation["responses"]["200"]["content"]["application/json"][
        "schema"
    ]

    assert set(parameters) == {
        "page",
        "page_size",
        "keyword",
        "genre",
        "year",
        "min_vote_average",
        "sort_by",
        "sort_order",
    }
    assert parameters["page"]["schema"]["minimum"] == 1
    assert parameters["page_size"]["schema"]["maximum"] == 100
    assert parameters["sort_order"]["schema"]["enum"] == ["asc", "desc"]
    assert response_schema["$ref"].endswith("/MovieListResponse")


def test_frontend_origin_receives_cors_header(client: TestClient) -> None:
    response = client.get(
        "/health",
        headers={"Origin": "http://localhost:5173"},
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
