"""CSV export of locally collected movie metadata."""

import io

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models import Movie


class ExportService:
    """Turn ORM records into stable UTF-8 CSV output."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def movies_csv(self) -> str:
        """Return every movie as UTF-8 CSV text with flattened genre names."""

        movies = self.session.scalars(
            select(Movie).options(selectinload(Movie.genres)).order_by(Movie.tmdb_id)
        ).all()
        rows = [
            {
                "tmdb_id": movie.tmdb_id,
                "title": movie.title,
                "original_title": movie.original_title,
                "overview": movie.overview,
                "release_date": movie.release_date,
                "runtime": movie.runtime,
                "original_language": movie.original_language,
                "popularity": movie.popularity,
                "vote_average": movie.vote_average,
                "vote_count": movie.vote_count,
                "genres": "|".join(sorted(genre.name for genre in movie.genres)),
                "poster_path": movie.poster_path,
                "imdb_id": movie.imdb_id,
                "collected_at": movie.collected_at,
                "updated_at": movie.updated_at,
            }
            for movie in movies
        ]
        columns = [
            "tmdb_id", "title", "original_title", "overview", "release_date",
            "runtime", "original_language", "popularity", "vote_average",
            "vote_count", "genres", "poster_path", "imdb_id", "collected_at",
            "updated_at",
        ]
        frame = pd.DataFrame(rows, columns=columns)
        output = io.StringIO()
        frame.to_csv(output, index=False, lineterminator="\n")
        return output.getvalue()
