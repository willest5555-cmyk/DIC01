"""Shared isolated database and API fixtures."""

from collections.abc import Generator
from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.db.database import Base, build_engine, get_db
from app.db.models import Genre, Movie
from app.main import app


@pytest.fixture
def db() -> Generator[Session, None, None]:
    engine = build_engine("sqlite://")
    Base.metadata.create_all(engine)
    testing_session = sessionmaker(bind=engine, expire_on_commit=False)
    with testing_session() as session:
        yield session
    Base.metadata.drop_all(engine)


@pytest.fixture
def seeded_db(db: Session) -> Session:
    action = Genre(tmdb_id=28, name="Action")
    drama = Genre(tmdb_id=18, name="Drama")
    db.add_all(
        [
            Movie(
                tmdb_id=27205,
                title="Inception",
                original_title="Inception",
                release_date=date(2010, 7, 16),
                runtime=148,
                popularity=90.0,
                vote_average=8.4,
                vote_count=35000,
                poster_path="/inception-poster.jpg",
                backdrop_path="/inception-backdrop.jpg",
                genres=[action],
            ),
            Movie(
                tmdb_id=10,
                title="Quiet Gem",
                release_date=date(2025, 1, 1),
                runtime=101,
                popularity=12.0,
                vote_average=8.0,
                vote_count=120,
                genres=[drama],
            ),
        ]
    )
    db.commit()
    return db


@pytest.fixture
def client(seeded_db: Session) -> Generator[TestClient, None, None]:
    def override_db():
        yield seeded_db

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
