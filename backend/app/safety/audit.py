import json
from datetime import datetime, timezone
from typing import Any

from psycopg_pool import ConnectionPool

from app.config import settings

_pool: ConnectionPool | None = None


def _get_pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        _pool = ConnectionPool(
            conninfo=settings.database_url,
            max_size=5,
            kwargs={"autocommit": True, "prepare_threshold": 0},
        )
    return _pool


def ensure_audit_table() -> None:
    pool = _get_pool()
    with pool.connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS aria_audit_log (
                id BIGSERIAL PRIMARY KEY,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                thread_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                payload JSONB NOT NULL
            )
            """
        )


def write_audit_event(thread_id: str, event_type: str, payload: dict[str, Any]) -> None:
    ensure_audit_table()
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "thread_id": thread_id,
        "event_type": event_type,
        **payload,
    }
    pool = _get_pool()
    with pool.connection() as conn:
        conn.execute(
            "INSERT INTO aria_audit_log (thread_id, event_type, payload) VALUES (%s, %s, %s::jsonb)",
            (thread_id, event_type, json.dumps(record)),
        )


def close_audit_pool() -> None:
    global _pool
    if _pool is not None:
        _pool.close()
        _pool = None
