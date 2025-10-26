from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query
import redis.asyncio as redis

from app.config import get_settings
from app.routers import auth, leaderboard, reports, scores
from app.services.leaderboard import GLOBAL_GAME_ID, LeaderboardService


settings = get_settings()
app = FastAPI(title=settings.app_name)


@app.on_event("startup")
async def startup_event():
    app.state.redis = redis.from_url(str(settings.redis_url), decode_responses=True)
    app.state.leaderboard_service = LeaderboardService(app.state.redis)


@app.on_event("shutdown")
async def shutdown_event():
    redis_client = getattr(app.state, "redis", None)
    if redis_client:
        await redis_client.close()


app.include_router(auth.router)
app.include_router(scores.router)
app.include_router(leaderboard.router)
app.include_router(reports.router)


@app.websocket("/ws/leaderboard")
async def leaderboard_stream(
    websocket: WebSocket, game_id: str = Query(GLOBAL_GAME_ID)
):
    service: LeaderboardService = app.state.leaderboard_service
    await service.register(websocket, game_id)
    await service.broadcast(game_id)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await service.unregister(websocket, game_id)
