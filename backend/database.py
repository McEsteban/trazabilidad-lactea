"""
Trazabilidad Láctea · Backend de captura de calidad e inocuidad
Conexión a la base de datos PostgreSQL.
"""
import os
import psycopg2
import psycopg2.extras
import threading
from psycopg2.pool import ThreadedConnectionPool
from contextlib import contextmanager

# Valores de desarrollo; en producción se cambian con variables de entorno (sin tocar el código).
DB_CONFIG = dict(
    host=os.getenv("TRAZA_DB_HOST", "localhost"),
    port=int(os.getenv("TRAZA_DB_PORT", "5432")),
    dbname=os.getenv("TRAZA_DB_NAME", "trazabilidad"),
    user=os.getenv("TRAZA_DB_USER", "traza_app"),
    password=os.getenv("TRAZA_DB_PASSWORD", "traza_dev"),
    # Las horas de registro (now()) salen siempre en hora de Costa Rica, sin importar la zona del servidor.
    options="-c timezone=America/Costa_Rica",
)


# Conexiones reutilizables: abrir una conexión nueva a PostgreSQL en cada petición era lo más lento de la app.
# El semáforo hace que, si todas están ocupadas, la petición espere su turno en lugar de fallar.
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
