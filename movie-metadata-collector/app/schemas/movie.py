"""Movie and credit response schemas."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.genre import GenreRead


class CreditRead(BaseModel):
    """Flattened movie credit for API consumers."""

    name: str
    tmdb_id: int
    credit_type: str
    character_name: str | None = None
    job: str | None = None
    department: str | None = None
    display_order: int | None = None


class MovieSummary(BaseModel):
    """Compact movie representation used in collection responses."""

    model_config = ConfigDict(from_attributes=True)

    tmdb_id: int
    title: str
    original_title: str | None = None
    release_date: date | None = None
    original_language: str | None = None
    popularity: float | None = None
    vote_average: float | None = None
    vote_count: int | None = None
    poster_path: str | None = None
    genres: list[GenreRead] = Field(default_factory=list)


class MovieDetail(MovieSummary):
    """Full movie response including credits and collection metadata."""

    overview: str | None = None
    runtime: int | None = None
    backdrop_path: str | None = None
    status: str | None = None
    homepage: str | None = None
    imdb_id: str | None = None
    directors: list[CreditRead] = Field(default_factory=list)
    top_cast: list[CreditRead] = Field(default_factory=list)
    collected_at: datetime
    updated_at: datetime


class MovieListMeta(BaseModel):
    """Pagination metadata returned with a movie collection."""

    page: int
    page_size: int
    total: int
    total_pages: int


class MovieListResponse(BaseModel):
    """Swagger-visible response contract for the movie collection endpoint."""

    success: Literal[True] = True
    data: list[MovieSummary]
    meta: MovieListMeta


class MovieDetailResponse(BaseModel):
    """Swagger-visible response contract for one movie."""

    success: Literal[True] = True
    data: MovieDetail
    meta: dict = Field(default_factory=dict)


def movie_detail_from_orm(movie) -> MovieDetail:
    """Build a detailed response while selecting directors and top billed cast."""

    base = MovieSummary.model_validate(movie).model_dump()
    directors = [
        CreditRead(
            name=credit.person.name,
            tmdb_id=credit.person.tmdb_id,
            credit_type=credit.credit_type,
            character_name=credit.character_name,
            job=credit.job,
            department=credit.department,
            display_order=credit.display_order,
        )
        for credit in movie.credits
        if credit.credit_type == "crew" and credit.job == "Director"
    ]
    cast = sorted(
        (credit for credit in movie.credits if credit.credit_type == "cast"),
        key=lambda item: item.display_order if item.display_order is not None else 999999,
    )[:10]
    top_cast = [
        CreditRead(
            name=credit.person.name,
            tmdb_id=credit.person.tmdb_id,
            credit_type=credit.credit_type,
            character_name=credit.character_name,
            job=credit.job,
            department=credit.department,
            display_order=credit.display_order,
        )
        for credit in cast
    ]
    return MovieDetail(
        **base,
        overview=movie.overview,
        runtime=movie.runtime,
        backdrop_path=movie.backdrop_path,
        status=movie.status,
        homepage=movie.homepage,
        imdb_id=movie.imdb_id,
        directors=directors,
        top_cast=top_cast,
        collected_at=movie.collected_at,
        updated_at=movie.updated_at,
    )
