"""
Trazabilidad Láctea · INVENTARIO Y TRAZABILIDAD de producto terminado (solo lectura).
  saldo de un lote = producido − despachado + devuelto   (la devolución es la entrada que regresa de un agente)
El saldo de cada día arranca con el saldo final del día anterior: lo que entró (producción, devoluciones) suma
y lo que salió (despachos) resta. Los lotes se muestran del más viejo al más nuevo (FIFO: sale primero el más viejo).
"""
from datetime import date
from typing import Optional
from fastapi import APIRouter, HTTPException
from database import query
from produccion import hoy
from documentos import validar_lote

router = APIRouter(prefix="/inventario", tags=["Inventario"])

# Una fila por lote con lo que entró y salió antes del día, y durante el día.
SQL_DIARIO = """
WITH lotes AS (
    SELECT l.codigo_lote AS lote, r.unidades_total AS producidas, r.fecha_elaboracion AS fecha_prod,
           r.fecha_registro::date AS dia_prod, l.fecha_vencimiento AS vence,
           concat_ws(' · ', c.producto, c.marca, c.presentacion) AS producto
    FROM lotes_produccion l
    JOIN registros_produccion r ON r.lote_id = l.id
    LEFT JOIN catalogo_codificacion c ON c.id = l.catalogo_id
    WHERE r.unidades_total > 0
), mov AS (
    SELECT ml.lote, m.tipo, m.fecha_registro::date AS dia, ml.cantidad
    FROM movimiento_lineas ml JOIN movimientos m ON m.id = ml.movimiento_id
    WHERE m.tipo IN ('despacho_agente', 'recepcion_agente')
      AND ml.lote IN (SELECT lote FROM lotes)
), agg AS (
    SELECT lote,
      COALESCE(SUM(cantidad) FILTER (WHERE tipo='despacho_agente'  AND dia <  %(f)s), 0) AS desp_antes,
      COALESCE(SUM(cantidad) FILTER (WHERE tipo='recepcion_agente' AND dia <  %(f)s), 0) AS dev_antes,
      COALESCE(SUM(cantidad) FILTER (WHERE tipo='despacho_agente'  AND dia =  %(f)s), 0) AS desp_hoy,
      COALESCE(SUM(cantidad) FILTER (WHERE tipo='recepcion_agente' AND dia =  %(f)s), 0) AS dev_hoy
    FROM mov GROUP BY lote
)
SELECT l.lote, l.producto, l.fecha_prod, l.vence,
       CASE WHEN l.dia_prod < %(f)s THEN l.producidas ELSE 0 END - COALESCE(a.desp_antes,0) + COALESCE(a.dev_antes,0) AS saldo_inicial,
       CASE WHEN l.dia_prod = %(f)s THEN l.producidas ELSE 0 END AS producido,
       COALESCE(a.dev_hoy,0)  AS devuelto,
       COALESCE(a.desp_hoy,0) AS despachado
FROM lotes l LEFT JOIN agg a ON a.lote = l.lote
WHERE l.dia_prod <= %(f)s
ORDER BY l.fecha_prod, l.lote;
"""


def diario(f: date):
    filas = []
    for r in query(SQL_DIARIO, {"f": f}):
        ini, prod, dev, desp = (float(r[k]) for k in ("saldo_inicial", "producido", "devuelto", "despachado"))
        fin = ini + prod + dev - desp
        if ini == prod == dev == desp == fin == 0:
            continue
        filas.append({"lote": r["lote"], "producto": r["producto"], "fecha_produccion": r["fecha_prod"], "vence": r["vence"],
                      "saldo_inicial": ini, "producido": prod, "devuelto": dev, "despachado": desp, "saldo_final": fin,
                      "dias": (f - r["fecha_prod"]).days if r["fecha_prod"] else None})
    return filas


@router.get("/diario")
def inventario_diario(fecha: Optional[date] = None, solo_con_saldo: bool = False):
    f = fecha or hoy()
    filas = diario(f)
    if solo_con_saldo:
        filas = [x for x in filas if x["saldo_final"] > 0]
    tot = {k: sum(x[k] for x in filas) for k in ("saldo_inicial", "producido", "devuelto", "despachado", "saldo_final")}
    return {"fecha": f, "filas": filas, "totales": tot}


@router.get("/trazabilidad/{lote}")
def trazabilidad(lote: str):
    validar_lote(lote)
    prod = query(
        """SELECT l.codigo_lote, r.fecha_elaboracion, r.unidades_total AS producidas, r.pt_total_kg, l.fecha_vencimiento,
                  p.nombre AS proceso, o.nombre AS operario, concat_ws(' · ', c.producto, c.marca, c.presentacion) AS producto,
                  l.lote_materia_prima
           FROM lotes_produccion l
           LEFT JOIN registros_produccion r ON r.lote_id = l.id
           LEFT JOIN procesos p ON p.id = l.proceso_id
           LEFT JOIN operarios o ON o.id = l.operario_id
           LEFT JOIN catalogo_codificacion c ON c.id = l.catalogo_id
           WHERE l.codigo_lote = %s ORDER BY r.fecha_registro LIMIT 1;""", (lote,), fetch="one")
    if not prod:
        raise HTTPException(status_code=404, detail="No existe ese lote")
    movs = query(
        """SELECT m.fecha_registro, m.tipo, ml.cantidad, ml.unidad, a.nombre AS agente, m.chofer
           FROM movimiento_lineas ml JOIN movimientos m ON m.id = ml.movimiento_id
           LEFT JOIN agentes a ON a.id = m.agente_id
           WHERE ml.lote = %s AND m.tipo IN ('despacho_agente','recepcion_agente') ORDER BY m.fecha_registro, m.id;""", (lote,))
    desp = sum(float(m["cantidad"]) for m in movs if m["tipo"] == "despacho_agente")
    dev = sum(float(m["cantidad"]) for m in movs if m["tipo"] == "recepcion_agente")
    prd = float(prod["producidas"] or 0)
    return {"lote": prod, "movimientos": movs,
            "resumen": {"producido": prd, "despachado": desp, "devuelto": dev, "vendido": desp - dev, "saldo": prd - desp + dev}}
