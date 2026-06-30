"""Genre schemas."""

from pydantic import BaseModel, ConfigDict


class GenreRead(BaseModel):
    """Public genre representation."""

    model_config = ConfigDict(from_attributes=True)

    tmdb_id: int
    name: str
