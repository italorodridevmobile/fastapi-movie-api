from typing import Optional
from pydantic import BaseModel, Field


class ProgressUpdate(BaseModel):
    position_seconds: float = Field(..., ge=0, examples=[754.0])
    duration_seconds: float = Field(..., ge=0, examples=[7200.0])


class ProgressResponse(BaseModel):
    movie_id: str
    finished: bool = Field(..., description="True quando o filme foi assistido (>= 95%) e saiu do continuar assistindo")
    position_seconds: float
    duration_seconds: float


class FavoriteResponse(BaseModel):
    movie_id: str
    is_favorite: bool


class MovieStatusResponse(BaseModel):
    movie_id: str
    is_favorite: bool
    position_seconds: Optional[float] = None
    duration_seconds: Optional[float] = None
