"""Genre persistence operations."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Genre


class GenreRepository:
    """Store and query genres without owning transaction boundaries."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def upsert(self, payload: dict) -> tuple[Genre, bool]:
        """Insert or update a genre and report whether it was created."""

        genre = self.session.scalar(select(Genre).where(Genre.tmdb_id == payload["id"]))
        created = genre is None
        if genre is None:
            genre = Genre(tmdb_id=payload["id"], name=payload["name"])
            self.session.add(genre)
        else:
            genre.name = payload["name"]
        self.session.flush()
        return genre, created

    def list_all(self) -> list[Genre]:
        """Return genres alphabetically."""

        return list(self.session.scalars(select(Genre).order_by(Genre.name)).all())
