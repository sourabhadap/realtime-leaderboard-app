import asyncio
from collections import defaultdict
from typing import Dict, List, Optional, Set, Tuple

from fastapi import WebSocket
from redis.asyncio import Redis

from app.config import get_settings


GLOBAL_GAME_ID = "global"
settings = get_settings()


class LeaderboardService:
    def __init__(self, redis: Redis):
        self.redis = redis
        self.default_limit = settings.leaderboard_default_limit
        self._lock = asyncio.Lock()
        self._connections: Dict[str, Set[WebSocket]] = defaultdict(set)

    @staticmethod
    def _key(game_id: str) -> str:
        return f"leaderboard:{game_id}"

    async def update_scores(
        self, *, username: str, game_id: str, game_total: int, global_total: int
    ) -> None:
        await self.redis.zadd(self._key(game_id), {username: game_total})
        await self.redis.zadd(self._key(GLOBAL_GAME_ID), {username: global_total})
        await self.broadcast(game_id)
        if game_id != GLOBAL_GAME_ID:
            await self.broadcast(GLOBAL_GAME_ID)

    async def fetch_leaderboard(
        self, game_id: str, limit: Optional[int] = None
    ) -> List[Tuple[str, int]]:
        limit = limit or self.default_limit
        entries = await self.redis.zrevrange(
            self._key(game_id), 0, limit - 1, withscores=True
        )
        return [(username, int(score)) for username, score in entries]

    async def fetch_rank(self, game_id: str, username: str) -> Optional[Tuple[int, int]]:
        key = self._key(game_id)
        rank = await self.redis.zrevrank(key, username)
        score = await self.redis.zscore(key, username)
        if rank is None or score is None:
            return None
        return rank + 1, int(score)

    async def register(self, websocket: WebSocket, game_id: str) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections[game_id].add(websocket)

    async def unregister(self, websocket: WebSocket, game_id: str) -> None:
        async with self._lock:
            self._connections[game_id].discard(websocket)

    async def broadcast(self, game_id: str) -> None:
        payload = {
            "game_id": game_id,
            "entries": [
                {"username": username, "score": score, "rank": idx + 1}
                for idx, (username, score) in enumerate(await self.fetch_leaderboard(game_id))
            ],
        }
        dead_connections: List[WebSocket] = []
        async with self._lock:
            listeners = list(self._connections.get(game_id, set()))
        for ws in listeners:
            try:
                await ws.send_json(payload)
            except Exception:
                dead_connections.append(ws)
        if dead_connections:
            async with self._lock:
                for ws in dead_connections:
                    self._connections[game_id].discard(ws)
