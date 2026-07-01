"""Read-only movie image metadata gallery endpoint."""

from collections import Counter

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.main_errors import AppError
from app.schemas.image import (
    ImageType,
    MovieImageGalleryData,
    MovieImageGalleryMeta,
    MovieImageGalleryResponse,
    image_read_from_orm,
)
from app.services.image_service import MovieImageService

router = APIRouter(prefix="/api/v1/movies", tags=["movie images"])


@router.get(
    "/{tmdb_id}/images",
    response_model=MovieImageGalleryResponse,
    summary="Get a movie image gallery",
    description=(
        "Return locally synchronized TMDb image metadata and computed original-size "
        "URLs. The API never downloads or proxies image binary data."
    ),
)
def get_movie_images(
    tmdb_id: int,
    image_type: ImageType | None = Query(
        None, description="Optional backdrop, logo, or poster filter"
    ),
    language: str | None = Query(
        None,
        min_length=2,
        max_length=20,
        description="ISO language code, or the literal null for language-neutral images",
    ),
    db: Session = Depends(get_db),
) -> MovieImageGalleryResponse:
    """Return image metadata for one locally collected movie."""

    service = MovieImageService(db)
    movie, images = service.get_gallery(
        tmdb_id, image_type=image_type, language=language
    )
    if movie is None:
        raise AppError(404, "MOVIE_NOT_FOUND", "找不到指定的電影資料")
    items = [
        image_read_from_orm(image, service.original_url(image.file_path))
        for image in images
    ]
    counts = Counter(item.image_type for item in items)
    return MovieImageGalleryResponse(
        data=MovieImageGalleryData(
            tmdb_id=movie.tmdb_id,
            title=movie.title,
            images=items,
        ),
        meta=MovieImageGalleryMeta(
            total=len(items),
            backdrops=counts["backdrop"],
            logos=counts["logo"],
            posters=counts["poster"],
        ),
    )
