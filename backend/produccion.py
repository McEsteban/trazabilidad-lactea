"""
Trazabilidad Láctea · Pestaña PRODUCCIÓN
Producto -> marca -> presentación (catálogo de codificación) y lote generado automáticamente.

Formato del lote (deducido de los lotes reales):
  [cód. producto 2][cód. marca/variante 2][año 2][día juliano 3][consecutivo del día 1]
  Ej.: 3042251474 = 30 · 42 · 25 · 147 · 4
"""
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from fastapi import APIRouter, HTTPException
from typing import Optional
import re
import psycopg2.extras
from database import query, get_conn

router = APIRouter(prefix="/prod", tags=["Producción"])
try:
    ZONA = ZoneInfo("America/Costa_Rica")
except Exception:  # Windows sin el paquete tzdata: Costa Rica es UTC-6 todo el año
    ZONA = timezone(timedelta(hours=-6))


def hoy():
    return datetime.now(ZONA).date()


def prefijo_lote(cod_producto: str, cod_variante: str, fecha: date) -> str:
    return f"{cod_producto}{cod_variante}{fecha.strftime('%y')}{fecha.timetuple().tm_yday:03d}"


def siguiente_consecutivo(cur, prefijo: str) -> int:
    cur.execute("SELECT codigo_lote FROM lotes_produccion WHERE codigo_lote LIKE %s;", (prefijo + "_",))
    usados = [int(r["codigo_lote"][-1]) for r in cur.fetchall() if r["codigo_lote"][-1].isdigit()]
    return (max(usados) + 1) if usados else 1


def kg_por_unidad(presentacion: str):
    """'Fraccionado 500 g' -> 0.5 ; '2 kg' -> 2.0 ; 'Block (2.8kg)' -> 2.8 ; sin peso -> None."""
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(kg|g)\b", presentacion or "", flags=re.IGNORECASE)
    if not m:
        return None
    n = float(m.group(1).replace(",", "."))
    return n if m.group(2).lower() == "kg" else n / 1000



@router.get("/tipos")
def tipos():
    return query("SELECT etiqueta, proceso_codigo, formulario, area, lote_manual FROM tipos_produccion WHERE activo ORDER BY orden;")


@router.get("/catalogo")
def catalogo(tipo: Optional[str] = None):
    """Catálogo de codificación. Con ?tipo=Fraccionado solo devuelve lo que se puede producir de ese tipo."""
    if tipo:
        filas = query(
            """SELECT c.id, c.cod_producto, c.cod_variante, c.producto, c.marca, c.presentacion, c.vencimiento_dias,
                      c.empaque, c.empaque_ancho, c.empaque_largo
               FROM catalogo_codificacion c
               JOIN tipo_produccion_catalogo t ON t.catalogo_id = c.id
               WHERE c.activo AND t.tipo_etiqueta = %s ORDER BY c.producto, c.marca, c.presentacion;""", (tipo,))
    else:
        filas = query(
            """SELECT id, cod_producto, cod_variante, producto, marca, presentacion, vencimiento_dias,
                      empaque, empaque_ancho, empaque_largo
               FROM catalogo_codificacion WHERE activo ORDER BY producto, marca, presentacion;""")
    for f in filas:
        f["kg_por_unidad"] = kg_por_unidad(f["presentacion"])
    return filas


@router.get("/lote-sugerido")
def lote_sugerido(catalogo_id: int, fecha: Optional[date] = None, tanda: int = 1):
    c = query("SELECT * FROM catalogo_codificacion WHERE id = %s;", (catalogo_id,), fetch="one")
    if not c:
        raise HTTPException(status_code=404, detail="Producto del catálogo no encontrado")
    f = fecha or hoy()
    with get_conn() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            pref = prefijo_lote(c["cod_producto"], c["cod_variante"], f)
            cur.execute("SELECT 1 FROM lotes_produccion WHERE codigo_lote = %s;", (f"{pref}{tanda}",))
            ya = cur.fetchone() is not None
            cur.execute("SELECT right(codigo_lote,1) AS t FROM lotes_produccion WHERE codigo_lote LIKE %s;", (pref + "_",))
            usadas = sorted(int(x["t"]) for x in cur.fetchall() if x["t"].isdigit())
    venc = f + timedelta(days=c["vencimiento_dias"]) if c["vencimiento_dias"] else None
    return {"codigo_lote": f"{pref}{tanda}", "fecha_vencimiento": venc, "fecha_produccion": f, "tanda": tanda, "ya_existe": ya, "tandas_usadas": usadas}
