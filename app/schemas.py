from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(
        ...,
        min_length=6,
        max_length=72,
        description="bcrypt only uses the first 72 bytes of a password",
    )


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    sub: int
    exp: int


class ScoreSubmit(BaseModel):
    game_id: str = Field(..., min_length=2, max_length=64)
    points: int = Field(..., ge=1)


class ScoreResponse(BaseModel):
    score_id: int
    game_total: int
    global_total: int
    created_at: datetime


class LeaderboardEntry(BaseModel):
    username: str
    score: int
    rank: int


class LeaderboardResponse(BaseModel):
    game_id: str
    entries: List[LeaderboardEntry]


class RankResponse(BaseModel):
    username: str
    rank: int
    score: int


class ReportFilters(BaseModel):
    game_id: Optional[str] = None
    start_ts: Optional[datetime] = None
    end_ts: Optional[datetime] = None
