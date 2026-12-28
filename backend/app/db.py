from collections.abc import Generator
import psycopg
from psycopg.rows import dict_row

from app.config import settings


def get_db() -> Generator[psycopg.Connection, None, None]:
    conn = psycopg.connect(settings.database_dsn, row_factory=dict_row, autocommit=False)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def check_db_health() -> bool:
    try:
        with psycopg.connect(settings.database_dsn, connect_timeout=3) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                return cur.fetchone() is not None
    except Exception:
        return False
