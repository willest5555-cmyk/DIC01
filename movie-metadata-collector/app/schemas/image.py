"""Response schemas for the TMDb movie image gallery."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.db.models import MovieImage

ImageType = Literal["backdrop", "logo", "poster"]


class MovieImageRead(BaseModel):
    """One locally stored image metadata row with a computed TMDb URL."""

    image_type: ImageType
    file_path: str
    original_url: str
    aspect_ratio: float | None = None
    width: int | None = None
    height: int | None = None
    iso_639_1: str | None = None
    vote_average: float | None = None
    vote_count: int | None = None
    collected_at: datetime
    updated_at: datetime


class MovieImageGalleryData(BaseModel):
    """Movie identity and its filtered image metadata collection."""

    tmdb_id: int
    title: str
    images: list[MovieImageRead] = Field(default_factory=list)


class MovieImageGalleryMeta(BaseModel):
    """Gallery counts grouped by image type."""

    total: int
    backdrops: int
    logos: int
    posters: int


class MovieImageGalleryResponse(BaseModel):
    """Swagger-visible response contract for a movie image gallery."""

    success: Literal[True] = True
    data: MovieImageGalleryData
    meta: MovieImageGalleryMeta


def image_read_from_orm(image: MovieImage, original_url: str) -> MovieImageRead:
    """Convert one image ORM model while injecting its computed URL."""

    return MovieImageRead(
        image_type=image.image_type,
        file_path=image.file_path,
        original_url=original_url,
        aspect_ratio=image.aspect_ratio,
        width=image.width,
        height=image.height,
        iso_639_1=image.iso_639_1,
        vote_average=image.vote_average,
        vote_count=image.vote_count,
        collected_at=image.collected_at,
        updated_at=image.updated_at,
    )
