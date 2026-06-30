"""Collection analytics expressed with focused SQLAlchemy queries."""

from sqlalchemy import extract, func, select
from sqlalchemy.orm import Session

from app.db.models import Genre, Movie, movie_genres


class AnalyticsService:
    """Provide reusable statistics for the CLI and REST API."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def overview(self) -> dict:
        """Return total, average, and release-year bounds."""

        row = self.session.execute(
            select(
                func.count(Movie.id),
                func.avg(Movie.vote_average),
                func.avg(Movie.runtime),
                func.min(extract("year", Movie.release_date)),
                func.max(extract("year", Movie.release_date)),
            )
        ).one()
        return {
            "total_movies": int(row[0] or 0),
            "average_vote": round(float(row[1]), 2) if row[1] is not None else None,
            "average_runtime": round(float(row[2]), 2) if row[2] is not None else None,
            "earliest_release_year": int(row[3]) if row[3] is not None else None,
            "latest_release_year": int(row[4]) if row[4] is not None else None,
        }

    def genres(self) -> list[dict]:
        """Count movies in each genre."""

        rows = self.session.execute(
            select(Genre.name, func.count(movie_genres.c.movie_id))
            .outerjoin(movie_genres, Genre.id == movie_genres.c.genre_id)
            .group_by(Genre.id)
            .order_by(func.count(movie_genres.c.movie_id).desc(), Genre.name)
        )
        return [{"name": name, "count": int(count)} for name, count in rows]

    def years(self) -> list[dict]:
        """Count movies by release year."""

        year = extract("year", Movie.release_date)
        rows = self.session.execute(
            select(year.label("year"), func.count(Movie.id))
            .where(Movie.release_date.is_not(None))
            .group_by(year)
            .order_by(year)
        )
        return [{"year": int(value), "count": int(count)} for value, count in rows]

    def top_rated(self, limit: int = 10, min_vote_count: int = 50) -> list[dict]:
        """Rank movies by rating, guarded by a vote-count floor."""

        rows = self.session.scalars(
            select(Movie)
            .where(Movie.vote_count >= min_vote_count)
            .order_by(Movie.vote_average.desc(), Movie.vote_count.desc())
            .limit(limit)
        )
        return [self._ranked(movie) for movie in rows]

    def hidden_gems(
        self,
        *,
        limit: int = 10,
        min_vote_average: float = 7.5,
        min_vote_count: int = 50,
        max_vote_count: int = 1000,
    ) -> list[dict]:
        """Find highly rated movies with meaningful but limited vote volume."""

        rows = self.session.scalars(
            select(Movie)
            .where(
                Movie.vote_average >= min_vote_average,
                Movie.vote_count >= min_vote_count,
                Movie.vote_count <= max_vote_count,
            )
            .order_by(Movie.vote_average.desc(), Movie.popularity.desc())
            .limit(limit)
        )
        return [self._ranked(movie) for movie in rows]

    def missing_values(self) -> dict[str, int]:
        """Count nulls in portfolio-relevant metadata columns."""

        fields = {
            "original_title": Movie.original_title,
            "overview": Movie.overview,
            "release_date": Movie.release_date,
            "runtime": Movie.runtime,
            "poster_path": Movie.poster_path,
        }
        return {
            name: int(self.session.scalar(select(func.count()).where(column.is_(None))) or 0)
            for name, column in fields.items()
        }

    @staticmethod
    def _ranked(movie: Movie) -> dict:
        return {
            "tmdb_id": movie.tmdb_id,
            "title": movie.title,
            "vote_average": movie.vote_average,
            "vote_count": movie.vote_count,
            "popularity": movie.popularity,
        }
