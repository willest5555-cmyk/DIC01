"""CSV export tests."""

import csv
import io

from sqlalchemy.orm import Session

from app.services.export_service import ExportService


def test_csv_export_has_header_and_all_rows(seeded_db: Session) -> None:
    content = ExportService(seeded_db).movies_csv()
    rows = list(csv.DictReader(io.StringIO(content)))
    assert len(rows) == 2
    assert rows[0]["tmdb_id"] == "10"
    assert "genres" in rows[0]
