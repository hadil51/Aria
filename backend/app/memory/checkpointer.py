from functools import lru_cache

from langgraph.checkpoint.postgres import PostgresSaver
from psycopg_pool import ConnectionPool

from app.config import settings


@lru_cache(maxsize=1)
def get_connection_pool() -> ConnectionPool:
    return ConnectionPool(
        conninfo=settings.database_url,
        max_size=10,
        kwargs={"autocommit": True, "prepare_threshold": 0},
    )


def get_checkpointer() -> PostgresSaver:
    pool = get_connection_pool()
    checkpointer = PostgresSaver(pool)
    checkpointer.setup()
    return checkpointer


def close_pool() -> None:
    pool = get_connection_pool()
    pool.close()
    get_connection_pool.cache_clear()
