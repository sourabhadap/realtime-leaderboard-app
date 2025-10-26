from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app import models, schemas
from app.database import get_session


router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/top-players", response_model=schemas.LeaderboardResponse)
async def top_players_report(
    game_id: str | None = Query(None),
    limit: int = Query(10, ge=1, le=100),
    start_ts: datetime | None = Query(None),
    end_ts: datetime | None = Query(None),
    session: AsyncSession = Depends(get_session),
):
    now = datetime.now(timezone.utc)
    start_ts = start_ts or (now - timedelta(days=7))
    end_ts = end_ts or now

    stmt: Select = (
        select(models.User.username, func.sum(models.Score.points).label("score"))
        .join(models.User, models.Score.user_id == models.User.id)
        .where(models.Score.created_at.between(start_ts, end_ts))
        .group_by(models.User.username)
        .order_by(func.sum(models.Score.points).desc())
        .limit(limit)
    )

    if game_id:
        stmt = stmt.where(models.Score.game_id == game_id)

    result = await session.execute(stmt)
    entries = result.all()
    return schemas.LeaderboardResponse(
        game_id=game_id or "all",
        entries=[
            schemas.LeaderboardEntry(username=username, score=int(score), rank=idx + 1)
            for idx, (username, score) in enumerate(entries)
        ],
    )
