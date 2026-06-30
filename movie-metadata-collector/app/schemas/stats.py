"""Analytics response schemas."""

from pydantic import BaseModel


class OverviewStats(BaseModel):
    """High-level collection statistics."""

    total_movies: int
    average_vote: float | None
    average_runtime: float | None
    earliest_release_year: int | None
    latest_release_year: int | None


class CategoryCount(BaseModel):
    """Count grouped by a named category."""

    name: str
    count: int


class RankedMovie(BaseModel):
    """A movie row in a ranked analytics result."""

    tmdb_id: int
    title: str
    vote_average: float | None
    vote_count: int | None
    popularity: float | None
