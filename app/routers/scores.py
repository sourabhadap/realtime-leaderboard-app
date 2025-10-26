from fastapi import APIRouter, Depends, status
from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app import models, schemas
from app.database import get_session
from app.dependencies import get_current_user, get_leaderboard_service
from app.services.leaderboard import GLOBAL_GAME_ID, LeaderboardService


router = APIRouter(prefix="/scores", tags=["scores"])


async def _increment_total(session: AsyncSession, user_id: int, game_id: str, delta: int) -> int:
    stmt = (
        insert(models.UserTotal)
        .values(user_id=user_id, game_id=game_id, total_score=delta)
        .on_conflict_do_update(
            index_elements=[models.UserTotal.user_id, models.UserTotal.game_id],
            set_={
                "total_score": models.UserTotal.total_score + delta,
                "updated_at": func.now(),
            },
        )
        .returning(models.UserTotal.total_score)
    )
    result = await session.execute(stmt)
    return result.scalar_one()


@router.post("", response_model=schemas.ScoreResponse, status_code=status.HTTP_201_CREATED)
async def submit_score(
    payload: schemas.ScoreSubmit,
    session: AsyncSession = Depends(get_session),
    current_user: models.User = Depends(get_current_user),
    leaderboard: LeaderboardService = Depends(get_leaderboard_service),
):
    score = models.Score(user_id=current_user.id, game_id=payload.game_id, points=payload.points)
    session.add(score)
    await session.flush()
    game_total = await _increment_total(session, current_user.id, payload.game_id, payload.points)
    global_total = await _increment_total(session, current_user.id, GLOBAL_GAME_ID, payload.points)
    await session.commit()
    await session.refresh(score)
    await leaderboard.update_scores(
        username=current_user.username,
        game_id=payload.game_id,
        game_total=game_total,
        global_total=global_total,
    )
    return schemas.ScoreResponse(
        score_id=score.id,
        game_total=game_total,
        global_total=global_total,
        created_at=score.created_at,
    )
