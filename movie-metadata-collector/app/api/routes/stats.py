"""Analytics endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/api/v1/stats", tags=["statistics"])


def envelope(data) -> dict:
    """Wrap analytics data in the common API response shape."""

    return {"success": True, "data": data, "meta": {}}


@router.get("/overview")
def overview(db: Session = Depends(get_db)) -> dict:
    return envelope(AnalyticsService(db).overview())


@router.get("/genres")
def genre_stats(db: Session = Depends(get_db)) -> dict:
    return envelope(AnalyticsService(db).genres())


@router.get("/years")
def year_stats(db: Session = Depends(get_db)) -> dict:
    return envelope(AnalyticsService(db).years())


@router.get("/top-rated")
def top_rated(
    limit: int = Query(10, ge=1, le=100),
    min_vote_count: int = Query(50, ge=0),
    db: Session = Depends(get_db),
) -> dict:
    return envelope(AnalyticsService(db).top_rated(limit, min_vote_count))


@router.get("/hidden-gems")
def hidden_gems(
    limit: int = Query(10, ge=1, le=100),
    min_vote_average: float = Query(7.5, ge=0, le=10),
    min_vote_count: int = Query(50, ge=0),
    max_vote_count: int = Query(1000, ge=0),
    db: Session = Depends(get_db),
) -> dict:
    if max_vote_count < min_vote_count:
        from app.main_errors import AppError

        raise AppError(
            422,
            "INVALID_VOTE_RANGE",
            "max_vote_count 必須大於或等於 min_vote_count",
        )
    return envelope(
        AnalyticsService(db).hidden_gems(
            limit=limit,
            min_vote_average=min_vote_average,
            min_vote_count=min_vote_count,
            max_vote_count=max_vote_count,
        )
    )
