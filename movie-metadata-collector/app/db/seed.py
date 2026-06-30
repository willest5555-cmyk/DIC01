"""Development database seeding entrypoint."""

from app.db.database import init_db


def seed_database() -> None:
    """Initialize an empty database; remote data is loaded through sync commands."""

    init_db()
