"""Movie persistence and filtered query operations."""

from typing import Any

from sqlalchemy import asc, desc, extract, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.db.models import Genre, Movie, MovieCredit, Person
from app.utils.datetime_utils import parse_date, utc_now


class MovieRepository:
    """Keep SQLAlchemy query details out of API and service layers."""

    _sortable = {
        "title": Movie.title,
        "release_date": Movie.release_date,
        "popularity": Movie.popularity,
        "vote_average": Movie.vote_average,
        "vote_count": Movie.vote_count,
    }

    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_tmdb_id(self, tmdb_id: int) -> Movie | None:
        """Load one movie with all response-facing relationships."""

        statement = (
            select(Movie)
            .where(Movie.tmdb_id == tmdb_id)
            .options(
                selectinload(Movie.genres),
                selectinload(Movie.credits).selectinload(MovieCredit.person),
            )
        )
        return self.session.scalar(statement)

    def list_movies(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
        keyword: str | None = None,
        genre: str | None = None,
        year: int | None = None,
        min_vote_average: float | None = None,
        sort_by: str = "popularity",
        sort_order: str = "desc",
    ) -> tuple[list[Movie], int]:
        """Return a filtered, sorted, paginated movie collection and total count."""

        statement = select(Movie).options(selectinload(Movie.genres))
        count_statement = select(func.count(func.distinct(Movie.id))).select_from(Movie)
        filters = []
        if keyword:
            term = f"%{keyword.strip()}%"
            filters.append(or_(Movie.title.ilike(term), Movie.original_title.ilike(term)))
        if year is not None:
            filters.append(extract("year", Movie.release_date) == year)
        if min_vote_average is not None:
            filters.append(Movie.vote_average >= min_vote_average)
        if genre:
            statement = statement.join(Movie.genres)
            count_statement = count_statement.join(Movie.genres)
            filters.append(Genre.name.ilike(genre.strip()))
        if filters:
            statement = statement.where(*filters)
            count_statement = count_statement.where(*filters)

        sort_column = self._sortable.get(sort_by, Movie.popularity)
        ordering = asc(sort_column) if sort_order == "asc" else desc(sort_column)
        statement = statement.order_by(ordering, Movie.tmdb_id).offset(
            (page - 1) * page_size
        ).limit(page_size)
        total = int(self.session.scalar(count_statement) or 0)
        return list(self.session.scalars(statement).unique().all()), total

    def upsert(self, detail: dict[str, Any], credits: dict[str, Any]) -> tuple[Movie, bool]:
        """Upsert a movie plus normalized genres, cast, and director credits."""

        movie = self.session.scalar(select(Movie).where(Movie.tmdb_id == detail["id"]))
        created = movie is None
        now = utc_now()
        if movie is None:
            title = detail.get("title") or detail.get("original_title") or "Untitled"
            movie = Movie(tmdb_id=detail["id"], title=title)
            movie.collected_at = now
            self.session.add(movie)

        fields = (
            "original_title", "overview", "runtime", "original_language", "popularity",
            "vote_average", "vote_count", "poster_path", "backdrop_path", "status",
            "homepage", "imdb_id",
        )
        movie.title = detail.get("title") or detail.get("original_title") or movie.title
        for field in fields:
            setattr(movie, field, detail.get(field))
        movie.release_date = parse_date(detail.get("release_date"))
        movie.updated_at = now
        genres_by_tmdb_id: dict[int, Genre] = {}
        for item in detail.get("genres", []):
            if item["id"] not in genres_by_tmdb_id:
                genres_by_tmdb_id[item["id"]] = self._upsert_genre(item)
        movie.genres = list(genres_by_tmdb_id.values())

        movie.credits.clear()
        people_cache: dict[int, Person] = {}
        seen_credits: set[tuple[str, int, str]] = set()
        for item in credits.get("cast", []):
            person = self._upsert_person(item, people_cache)
            credit_key = ("cast", person.tmdb_id, item.get("character") or "")
            if credit_key in seen_credits:
                continue
            seen_credits.add(credit_key)
            movie.credits.append(
                MovieCredit(
                    person=person,
                    credit_type="cast",
                    character_name=item.get("character") or None,
                    display_order=item.get("order"),
                )
            )
        for item in credits.get("crew", []):
            if item.get("job") != "Director":
                continue
            person = self._upsert_person(item, people_cache)
            credit_key = ("crew", person.tmdb_id, item.get("job") or "")
            if credit_key in seen_credits:
                continue
            seen_credits.add(credit_key)
            movie.credits.append(
                MovieCredit(
                    person=person,
                    credit_type="crew",
                    job=item.get("job"),
                    department=item.get("department"),
                )
            )
        self.session.flush()
        return movie, created

    def _upsert_genre(self, payload: dict[str, Any]) -> Genre:
        genre = self.session.scalar(select(Genre).where(Genre.tmdb_id == payload["id"]))
        if genre is None:
            genre = Genre(tmdb_id=payload["id"], name=payload["name"])
            self.session.add(genre)
        else:
            genre.name = payload["name"]
        return genre

    def _upsert_person(
        self, payload: dict[str, Any], cache: dict[int, Person]
    ) -> Person:
        tmdb_id = payload["id"]
        if tmdb_id in cache:
            person = cache[tmdb_id]
            person.name = payload.get("name") or person.name
            person.known_for_department = payload.get("known_for_department")
            person.profile_path = payload.get("profile_path")
            return person

        person = self.session.scalar(select(Person).where(Person.tmdb_id == tmdb_id))
        if person is None:
            person = Person(tmdb_id=tmdb_id, name=payload.get("name") or "Unknown")
            self.session.add(person)
        person.name = payload.get("name") or person.name
        person.known_for_department = payload.get("known_for_department")
        person.profile_path = payload.get("profile_path")
        cache[tmdb_id] = person
        return person
