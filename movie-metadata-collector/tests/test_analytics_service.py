"""Analytics and hidden-gem behavior tests."""

from sqlalchemy.orm import Session

from app.services.analytics_service import AnalyticsService


def test_overview_and_hidden_gems(seeded_db: Session) -> None:
    analytics = AnalyticsService(seeded_db)
    overview = analytics.overview()
    gems = analytics.hidden_gems()

    assert overview["total_movies"] == 2
    assert overview["average_vote"] == 8.2
    assert [movie["title"] for movie in gems] == ["Quiet Gem"]
