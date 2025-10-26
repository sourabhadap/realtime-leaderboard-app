from fastapi import APIRouter, Depends, HTTPException, Query

from app import schemas
from app.dependencies import get_current_user, get_leaderboard_service
from app.services.leaderboard import GLOBAL_GAME_ID, LeaderboardService


router = APIRouter(prefix="/leaderboard", tags=["leaderboard"])


@router.get("", response_model=schemas.LeaderboardResponse)
async def read_leaderboard(
    game_id: str = Query(GLOBAL_GAME_ID),
    limit: int = Query(None, ge=1, le=100),
    leaderboard: LeaderboardService = Depends(get_leaderboard_service),
):
    entries = await leaderboard.fetch_leaderboard(game_id, limit)
    return schemas.LeaderboardResponse(
        game_id=game_id,
        entries=[
            schemas.LeaderboardEntry(username=username, score=score, rank=idx + 1)
            for idx, (username, score) in enumerate(entries)
        ],
    )


@router.get("/me", response_model=schemas.RankResponse)
async def read_my_rank(
    game_id: str = Query(GLOBAL_GAME_ID),
    leaderboard: LeaderboardService = Depends(get_leaderboard_service),
    current_user=Depends(get_current_user),
):
    rank = await leaderboard.fetch_rank(game_id, current_user.username)
    if not rank:
        raise HTTPException(status_code=404, detail="Rank not found")
    position, score = rank
    return schemas.RankResponse(username=current_user.username, rank=position, score=score)
