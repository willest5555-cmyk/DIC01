"""Command-line interface for database, ETL, export, and analytics workflows."""

import argparse
import json
import logging
from collections.abc import Sequence
from pathlib import Path

from app.config import get_settings
from app.db.database import SessionLocal, init_db
from app.services.analytics_service import AnalyticsService
from app.services.export_service import ExportService
from app.services.movie_sync_service import MovieSyncService
from app.services.tmdb_client import MissingTMDbTokenError, TMDbClient, TMDbError
from app.utils.logging import configure_logging

logger = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    """Build the documented CLI command tree."""

    parser = argparse.ArgumentParser(
        prog="python -m app.cli",
        description="Collect, inspect, and export movie metadata.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("init-db", help="Create the SQLite database tables")

    genres = subparsers.add_parser("sync-genres", help="Synchronize TMDb genres")
    _add_language(genres)

    popular = subparsers.add_parser("sync-popular", help="Collect popular movies")
    popular.add_argument("--pages", type=_positive_int, default=1)
    _add_language(popular)

    search = subparsers.add_parser("sync-search", help="Collect movies matching a query")
    search.add_argument("--query", required=True, help="Movie title to search for")
    search.add_argument("--pages", type=_positive_int, default=1)
    _add_language(search)

    movie = subparsers.add_parser("sync-movie", help="Collect one movie by TMDb ID")
    movie.add_argument("--tmdb-id", required=True, type=_positive_int)
    _add_language(movie)

    images = subparsers.add_parser(
        "sync-images", help="Collect image metadata for one local movie"
    )
    images.add_argument("--tmdb-id", required=True, type=_positive_int)
    images.add_argument(
        "--language",
        default=None,
        help="Optional TMDb locale, for example zh-TW",
    )
    images.add_argument(
        "--include-image-language",
        default=None,
        help="Optional comma-separated image languages, for example zh,en,null",
    )

    export = subparsers.add_parser("export-movies", help="Export local movies to CSV")
    export.add_argument("--output", default="exports/movies.csv")

    subparsers.add_parser("analyze", help="Print collection analytics as JSON")
    return parser


def _add_language(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--language", default="zh-TW", help="TMDb locale (default: zh-TW)")


def _positive_int(value: str) -> int:
    parsed = int(value)
    if parsed < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return parsed


def main(argv: Sequence[str] | None = None) -> int:
    """Run a CLI command and return a meaningful process exit code."""

    settings = get_settings()
    configure_logging(settings.log_level)
    args = build_parser().parse_args(argv)

    try:
        if args.command == "init-db":
            init_db()
            logger.info("Database initialized: %s", settings.database_url)
            return 0

        init_db()
        with SessionLocal() as session:
            if args.command == "export-movies":
                destination = Path(args.output)
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_text(
                    "\ufeff" + ExportService(session).movies_csv(), encoding="utf-8"
                )
                logger.info("CSV exported to %s", destination.resolve())
                return 0
            if args.command == "analyze":
                analytics = AnalyticsService(session)
                report = {
                    "overview": analytics.overview(),
                    "genres": analytics.genres(),
                    "years": analytics.years(),
                    "top_rated": analytics.top_rated(),
                    "hidden_gems": analytics.hidden_gems(),
                    "missing_values": analytics.missing_values(),
                }
                print(json.dumps(report, ensure_ascii=False, indent=2))
                return 0

            with TMDbClient(settings=settings) as client:
                sync = MovieSyncService(session, client)
                if args.command == "sync-genres":
                    report = sync.sync_genres(args.language)
                elif args.command == "sync-popular":
                    report = sync.sync_popular(args.pages, args.language)
                elif args.command == "sync-search":
                    report = sync.sync_search(args.query, args.pages, args.language)
                elif args.command == "sync-movie":
                    report = sync.sync_movie(args.tmdb_id, args.language)
                elif args.command == "sync-images":
                    report = sync.sync_images(
                        args.tmdb_id,
                        language=args.language,
                        include_image_language=args.include_image_language,
                    )
                else:
                    raise RuntimeError(f"Unsupported command: {args.command}")
                logger.info("Sync result: %s", report.to_dict())
                return 2 if report.failed else 0
    except MissingTMDbTokenError as exc:
        logger.error("%s. Copy .env.example to .env and add your token.", exc)
        return 3
    except TMDbError as exc:
        logger.error("TMDb request failed: %s", exc)
        return 4
    except OSError as exc:
        logger.error("File operation failed: %s", exc)
        return 5
    except Exception:
        logger.exception("Command failed")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
