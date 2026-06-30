"""SQLAlchemy engine, sessions, and FastAPI dependency."""

from collections.abc import Generator
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import get_settings


class Base(DeclarativeBase):
    """Base class for all ORM models."""


def build_engine(database_url: str):
    """Create a SQLite-aware SQLAlchemy engine."""

    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    kwargs: dict[str, object] = {"connect_args": connect_args, "future": True}
    if database_url in {"sqlite://", "sqlite:///:memory:"}:
        kwargs["poolclass"] = StaticPool
    return create_engine(database_url, **kwargs)


settings = get_settings()
if settings.database_url.startswith("sqlite:///./"):
    Path(settings.database_url.removeprefix("sqlite:///./")).parent.mkdir(
        parents=True, exist_ok=True
    )

engine = build_engine(settings.database_url)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """Yield a request-scoped database session."""

    with SessionLocal() as session:
        yield session


def init_db(bind=None) -> None:
    """Create all tables if they do not exist."""

    from app.db import models  # noqa: F401

    Base.metadata.create_all(bind=bind or engine)
