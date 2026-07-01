"""Safe TMDb image URL composition shared by API services and schemas."""

from urllib.parse import quote

TMDB_IMAGE_SIZES = {
    "w92",
    "w154",
    "w185",
    "w300",
    "w342",
    "w500",
    "w780",
    "w1280",
    "original",
}


def build_tmdb_image_url(
    base_url: str,
    file_path: str | None,
    *,
    size: str = "original",
) -> str | None:
    """Build a TMDb CDN URL without accepting arbitrary size/path injection."""

    if not file_path:
        return None
    if size not in TMDB_IMAGE_SIZES:
        raise ValueError(f"Unsupported TMDb image size: {size}")
    safe_path = quote(file_path.lstrip("/"), safe="/._-")
    return f"{base_url.rstrip('/')}/{size}/{safe_path}"
