"""
Dairy Traceability · Quality and food-safety capture backend
PostgreSQL database connection.
"""
import os
import psycopg2
import psycopg2.extras
import threading
from psycopg2.pool import ThreadedConnectionPool
from contextlib import contextmanager

# Development values; in production they are changed with environment variables (without touching the code).
DB_CONFIG = dict(
    host=os.getenv("TRAZA_DB_HOST", "localhost"),
    port=int(os.getenv("TRAZA_DB_PORT", "5432")),
    dbname=os.getenv("TRAZA_DB_NAME", "trazabilidad"),
    user=os.getenv("TRAZA_DB_USER", "traza_app"),
    password=os.getenv("TRAZA_DB_PASSWORD", "traza_dev"),
    # Record times (now()) are always in Costa Rica time, regardless of the server's time zone.
    options="-c timezone=America/Costa_Rica",
)


# Reusable connections: opening a new PostgreSQL connection on every request was the slowest part of the app.
# The semaphore makes a request wait its turn instead of failing when all connections are busy.
MAX_CONEXIONES = int(os.getenv("TRAZA_DB_POOL", "30"))
_pool = ThreadedConnectionPool(2, MAX_CONEXIONES, **DB_CONFIG)
_turnos = threading.BoundedSemaphore(MAX_CONEXIONES)


@contextmanager
def get_conn():
    with _turnos:
        conn = _pool.getconn()
        roto = False
        try:
            yield conn
            conn.commit()
        except Exception as e:
            try:
                conn.rollback()
            except Exception:
                roto = True
            roto = roto or isinstance(e, (psycopg2.OperationalError, psycopg2.InterfaceError))
            raise
        finally:
            _pool.putconn(conn, close=roto or bool(conn.closed))


def query(sql, params=None, fetch="all"):
    with get_conn() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql, params or ())
            if fetch == "all":
                return [dict(r) for r in cur.fetchall()]
            elif fetch == "one":
                r = cur.fetchone()
                return dict(r) if r else None
            elif fetch == "none":
                return None
