"""Movie collection and detail endpoints."""

import math
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.main_errors import AppError
from app.repositories.movie_repository import MovieRepository
from app.schemas.movie import (
    MovieDetailResponse,
    MovieListMeta,
    MovieListResponse,
    movie_detail_from_orm,
    movie_summary_from_orm,
)

router = APIRouter(prefix="/api/v1/movies", tags=["movies"])


@router.get(
    "",
    response_model=MovieListResponse,
    summary="List collected movies",
    description="Filter, sort, and paginate movies stored in the local database.",
)
def list_movies(
    page: int = Query(1, ge=1, description="One-based page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    keyword: str | None = Query(
        None, min_length=1, max_length=200, description="Title keyword"
    ),
    genre: str | None = Query(
        None, min_length=1, max_length=100, description="Exact genre name"
    ),
    year: int | None = Query(None, ge=1870, le=2100, description="Release year"),
    min_vote_average: float | None = Query(
        None, ge=0, le=10, description="Minimum TMDb vote average"
    ),
    sort_by: Literal[
        "title", "release_date", "popularity", "vote_average", "vote_count"
    ] = Query("popularity", description="Movie field used for ordering"),
    sort_order: Literal["asc", "desc"] = Query(
        "desc", description="Ascending or descending order"
    ),
    db: Session = Depends(get_db),
) -> MovieListResponse:
    """Filter, sort, and paginate locally collected movies."""

    movies, total = MovieRepository(db).list_movies(
        page=page,
        page_size=page_size,
        keyword=keyword,
        genre=genre,
        year=year,
        min_vote_average=min_vote_average,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    return MovieListResponse(
        data=[movie_summary_from_orm(movie) for movie in movies],
        meta=MovieListMeta(
            page=page,
            page_size=page_size,
            total=total,
            total_pages=math.ceil(total / page_size) if total else 0,
        ),
    )


@router.get(
    "/{tmdb_id}",
    response_model=MovieDetailResponse,
    summary="Get one collected movie",
)
def get_movie(
    tmdb_id: int,
    db: Session = Depends(get_db),
) -> MovieDetailResponse:
    """Return one detailed movie, directors, and top ten cast members."""

    movie = MovieRepository(db).get_by_tmdb_id(tmdb_id)
    if movie is None:
        raise AppError(404, "MOVIE_NOT_FOUND", "找不到指定的電影資料")
    return MovieDetailResponse(data=movie_detail_from_orm(movie))
