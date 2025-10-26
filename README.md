## Real-time Leaderboard Service

FastAPI backend that exposes REST APIs and WebSocket feeds for a multi-game leaderboard. User scores are written to Postgres, aggregated totals are mirrored into Redis sorted sets, and connected clients receive real-time updates whenever a score changes. Authentication is handled with JWT bearer tokens. Schema changes are tracked with plain SQL migrations that run through a lightweight Python script.

### Architecture

| Component | Purpose |
| --- | --- |
| FastAPI app (`app/`) | Auth, score submission, leaderboard queries, reports, WebSocket broadcasting |
| PostgreSQL | Source of truth for users, raw scores, aggregated totals |
| Redis | Low-latency leaderboard storage using sorted sets (`leaderboard:{game}` keys) |
| Manual migrations (`migrations/`) | Handwritten SQL applied in order by `scripts/run_migrations.py` |
| Docker Compose | One-command local stack (API + Postgres + Redis) |

### Getting Started

1. Copy the example environment file if you are running locally without Docker:
   ```bash
   cp .env.example .env
   ```

2. Start the full stack with Docker (recommended):
   ```bash
   docker compose up --build
   ```
   The API is exposed on [http://localhost:8000](http://localhost:8000). The compose command automatically runs the SQL migrations on boot.

3. To run natively:
   ```bash
   python -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   python scripts/run_migrations.py
   uvicorn app.main:app --reload
   ```
   Make sure `DATABASE_URL`, `REDIS_URL`, and `SECRET_KEY` are in your environment (.env is loaded automatically via `pydantic-settings`).

### API Overview

| Endpoint | Description |
| --- | --- |
| `POST /auth/register` | Create account and receive JWT |
| `POST /auth/login` | Exchange credentials for JWT |
| `POST /scores` | Submit score for a game (requires `Authorization: Bearer <token>`) |
| `GET /leaderboard?game_id=<id>&limit=<n>` | Read current standings from Redis |
| `GET /leaderboard/me?game_id=<id>` | Fetch the authenticated user’s rank/score |
| `GET /reports/top-players?start_ts=&end_ts=&game_id=` | Aggregate historic performance from Postgres |
| `GET /docs` | Interactive Swagger UI provided by FastAPI |

### WebSocket Stream

Connect to `ws://localhost:8000/ws/leaderboard?game_id=<id>` where `game_id` defaults to `global`. Each broadcast payload looks like:

```json
{
  "game_id": "global",
  "entries": [
    {"username": "alice", "score": 4200, "rank": 1},
    {"username": "bob", "score": 3900, "rank": 2}
  ]
}
```

The service automatically pushes updates whenever a score is recorded and keeps the Redis sorted sets in sync.

### Manual SQL Migrations

Migrations live in `migrations/*.sql` and are applied in lexicographical order. The runner stores applied versions and checksums in the `schema_migrations` table.

```bash
python scripts/run_migrations.py
```

Add new migrations by creating a numbered SQL file (e.g., `migrations/002_add_index.sql`) and rerunning the script.

### Directory Layout

```
.
├── app/                 # FastAPI modules, routers, services
├── migrations/          # Hand-authored SQL files
├── scripts/run_migrations.py
├── docker-compose.yml   # API + Postgres + Redis stack
├── Dockerfile           # API container definition
└── requirements.txt
```

This template delivers a ready-to-run backend for experimenting with real-time leaderboards backed by Redis sorted sets and Postgres durability.
