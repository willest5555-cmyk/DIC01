"""Genre endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.repositories.genre_repository import GenreRepository
from app.schemas.genre import GenreRead

router = APIRouter(prefix="/api/v1/genres", tags=["genres"])


@router.get("")
def list_genres(db: Session = Depends(get_db)) -> dict:
    """Return every locally known genre."""

    genres = GenreRepository(db).list_all()
    return {
        "success": True,
        "data": [GenreRead.model_validate(genre).model_dump() for genre in genres],
        "meta": {"total": len(genres)},
    }
