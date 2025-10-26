import asyncio
import hashlib
from pathlib import Path

import asyncpg

from app.config import get_settings


MIGRATIONS_DIR = Path(__file__).resolve().parent.parent / "migrations"


async def ensure_table(conn: asyncpg.Connection) -> None:
    await conn.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version TEXT PRIMARY KEY,
            checksum TEXT NOT NULL,
            applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
        )
        """
    )


async def fetch_applied(conn: asyncpg.Connection) -> dict[str, str]:
    rows = await conn.fetch("SELECT version, checksum FROM schema_migrations")
    return {row["version"]: row["checksum"] for row in rows}


async def apply_sql(conn: asyncpg.Connection, version: str, sql: str, checksum: str) -> None:
    async with conn.transaction():
        await conn.execute(sql)
        await conn.execute(
            "INSERT INTO schema_migrations (version, checksum) VALUES ($1, $2)",
            version,
            checksum,
        )


async def run():
    settings = get_settings()
    database_url = str(settings.database_url)
    conn = await asyncpg.connect(database_url)
    try:
        await ensure_table(conn)
        applied = await fetch_applied(conn)
        for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
            version = path.stem
            sql = path.read_text()
            checksum = hashlib.sha256(sql.encode("utf-8")).hexdigest()
            if version in applied:
                if applied[version] != checksum:
                    raise RuntimeError(f"Checksum mismatch for migration {version}")
                continue
            print(f"Applying migration {version}")
            await apply_sql(conn, version, sql, checksum)
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(run())
