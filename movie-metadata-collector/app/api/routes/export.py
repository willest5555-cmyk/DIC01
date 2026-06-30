"""CSV download endpoint."""

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.services.export_service import ExportService

router = APIRouter(prefix="/api/v1/export", tags=["export"])


@router.get("/movies.csv", response_class=StreamingResponse)
def export_movies(db: Session = Depends(get_db)) -> StreamingResponse:
    """Download all locally collected movies as UTF-8 CSV."""

    csv_text = ExportService(db).movies_csv()
    return StreamingResponse(
        iter([csv_text.encode("utf-8-sig")]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="movies.csv"'},
    )
