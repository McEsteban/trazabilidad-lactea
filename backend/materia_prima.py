"""
Trazabilidad Láctea · Pestaña RECEPCIÓN Y DESPACHO de materia prima
Recepción: proveedor, producto, peso, características físicas. Despacho: salidas con destino.
Existencias: saldo diario de materia prima por producto y lote (entra = recepción, sale = despacho).
"""
import logging
from fastapi import APIRouter, HTTPException
from modelos import Modelo
from typing import Optional
from datetime import date
import psycopg2.extras
from database import query, get_conn
from documentos import insertar_movimiento, saldo_mp, validar_temperatura, validar_lote
from produccion import hoy
from claves import verificar_operario

router = APIRouter(prefix="/mp", tags=["Materia prima"])


class CaracteristicaFisica(Modelo):
    caracteristica: str
    conforme: bool


class NuevaRecepcionMP(Modelo):
    lote_mp: str
    proveedor_id: int
    producto: str
    cantidad: float                    # peso recibido
    unidad: str = "kg"
    temperatura: Optional[float] = None
    operario_id: int
    clave: str = ""                               # PIN del operario: se verifica y nunca se guarda
    observaciones: Optional[str] = None
    caracteristicas: list[CaracteristicaFisica] = []
    chofer: Optional[str] = None
    hora_llegada: Optional[str] = None
    hora_salida: Optional[str] = None
    temperatura_camion: Optional[float] = None


class NuevoDespachoMP(Modelo):
    lote_mp: str
    cantidad: float
    unidad: str = "kg"
    destino: str
    operario_id: int
    clave: str = ""                               # PIN del operario: se verifica y nunca se guarda
    observaciones: Optional[str] = None
    chofer: Optional[str] = None
    hora_llegada: Optional[str] = None
    hora_salida: Optional[str] = None
    temperatura_camion: Optional[float] = None


@router.get("/caracteristicas")
def caracteristicas():
    return query("SELECT id, nombre FROM caracteristicas_fisicas WHERE activo ORDER BY orden, nombre;")


@router.post("/recepciones", status_code=201)
def registrar_recepcion(r: NuevaRecepcionMP):
    verificar_operario(r.operario_id, r.clave, "Recepción")
    lote = r.lote_mp.strip()
    if not lote:
        raise HTTPException(status_code=400, detail="Falta el lote del proveedor")
    validar_lote(lote, "El lote del proveedor")
    if r.cantidad <= 0:
        raise HTTPException(status_code=400, detail="El peso debe ser mayor que cero")
    validar_temperatura(r.temperatura, "La temperatura del producto")
    validar_temperatura(r.temperatura_camion, "La temperatura del camión")
    conocidas = {c["nombre"] for c in query("SELECT nombre FROM caracteristicas_fisicas;")}
    desconocida = [c.caracteristica for c in r.caracteristicas if c.caracteristica not in conocidas]
    if desconocida:
        raise HTTPException(status_code=400, detail=f"Característica desconocida: {', '.join(desconocida)}")
    if query("SELECT 1 AS ok FROM recepcion_materia_prima WHERE lote_mp = %s;", (lote,), fetch="one"):
        raise HTTPException(status_code=409, detail=f"El lote {lote} ya fue recibido")
    try:
        with get_conn() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(
                    """INSERT INTO recepcion_materia_prima
                       (lote_mp, proveedor_id, producto, cantidad, unidad, temperatura, operario_id, observaciones)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id, fecha_recepcion;""",
                    (lote, r.proveedor_id, r.producto.strip(), r.cantidad, r.unidad, r.temperatura,
                     r.operario_id, (r.observaciones or "").strip() or None))
                nueva = dict(cur.fetchone())
                for c in r.caracteristicas:
                    cur.execute(
                        "INSERT INTO recepcion_mp_caracteristicas (recepcion_id, caracteristica, conforme) VALUES (%s,%s,%s);",
                        (nueva["id"], c.caracteristica, c.conforme))
                mov_id = insertar_movimiento(
                    cur, "recepcion_proveedor", r.operario_id, [{"lote": lote, "producto": r.producto.strip(), "cantidad": r.cantidad, "unidad": r.unidad}],
                    proveedor_id=r.proveedor_id, chofer=r.chofer, hora_llegada=r.hora_llegada, hora_salida=r.hora_salida,
                    temperatura_camion=r.temperatura_camion, observaciones=r.observaciones)
    except HTTPException:
        raise
    except Exception as e:
        logging.getLogger("trazabilidad").exception("materia_prima.py"); raise HTTPException(status_code=400, detail="No se pudo registrar la recepción. Intente de nuevo; si sigue fallando avise al administrador.") from e
    no_conformes = [c.caracteristica for c in r.caracteristicas if not c.conforme]
    return {**nueva, "lote_mp": lote, "no_conformes": no_conformes, "movimiento_id": mov_id}


@router.get("/recepciones")
def listar_recepciones(limit: int = 30, desde: Optional[date] = None, hasta: Optional[date] = None):
    return query(
        """SELECT r.id, r.fecha_recepcion, r.lote_mp, r.producto, r.cantidad, r.unidad, r.temperatura,
                  p.nombre AS proveedor, o.nombre AS operario,
                  COALESCE((SELECT string_agg(c.caracteristica, ', ') FROM recepcion_mp_caracteristicas c
                            WHERE c.recepcion_id = r.id AND NOT c.conforme), '') AS no_conformes,
                  COALESCE((SELECT SUM(d.cantidad) FROM despachos_materia_prima d WHERE d.lote_mp = r.lote_mp), 0)
                      AS despachado
           FROM recepcion_materia_prima r
           LEFT JOIN proveedores p ON p.id = r.proveedor_id
           LEFT JOIN operarios o ON o.id = r.operario_id
           WHERE (%s::date IS NULL OR r.fecha_recepcion::date >= %s) AND (%s::date IS NULL OR r.fecha_recepcion::date <= %s)
           ORDER BY r.fecha_recepcion DESC LIMIT %s;""", (desde, desde, hasta, hasta, min(max(limit, 1), 200)))


@router.get("/lotes-disponibles")
def lotes_disponibles():
    """Lotes recibidos que todavía tienen saldo para despachar (se muestran como botones)."""
    return query(
        """SELECT r.lote_mp, r.producto, r.cantidad AS recibido, r.unidad, p.nombre AS proveedor,
                  r.cantidad - COALESCE((SELECT SUM(d.cantidad) FROM despachos_materia_prima d WHERE d.lote_mp = r.lote_mp), 0) AS saldo
           FROM recepcion_materia_prima r LEFT JOIN proveedores p ON p.id = r.proveedor_id
           WHERE r.cantidad - COALESCE((SELECT SUM(d.cantidad) FROM despachos_materia_prima d WHERE d.lote_mp = r.lote_mp), 0) > 0
           ORDER BY r.fecha_recepcion DESC;""")


@router.post("/despachos", status_code=201)
def registrar_despacho(d: NuevoDespachoMP):
    verificar_operario(d.operario_id, d.clave, "Recepción")
    validar_lote(d.lote_mp, "El lote de materia prima")
    if d.cantidad <= 0 or not d.destino.strip():
        raise HTTPException(status_code=400, detail="Indique la cantidad y el destino")
    validar_temperatura(d.temperatura_camion, "La temperatura del camión")
    try:
        with get_conn() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute("SELECT pg_advisory_xact_lock(hashtext(%s));", ("mp-" + d.lote_mp,))
                sd = saldo_mp(cur, d.lote_mp)
                if sd is None:
                    raise HTTPException(status_code=404, detail=f"El lote {d.lote_mp} no está registrado en recepción")
                recibido, despachado, unidad, producto = sd
                saldo = recibido - despachado
                if d.cantidad > saldo + 1e-9:
                    raise HTTPException(status_code=409, detail=f"No se puede despachar {d.cantidad:g} {unidad}: del lote {d.lote_mp} "
                                        f"solo quedan {saldo:g} {unidad} (recibido {recibido:g}, ya despachado {despachado:g}).")
                cur.execute(
                    """INSERT INTO despachos_materia_prima (lote_mp, cantidad, unidad, destino, operario_id, observaciones)
                       VALUES (%s,%s,%s,%s,%s,%s) RETURNING id, fecha_registro;""",
                    (d.lote_mp, d.cantidad, d.unidad, d.destino.strip(), d.operario_id, (d.observaciones or "").strip() or None))
                nuevo = dict(cur.fetchone())
                mov_id = insertar_movimiento(
                    cur, "despacho_mp", d.operario_id, [{"lote": d.lote_mp, "producto": producto, "cantidad": d.cantidad, "unidad": d.unidad}],
                    chofer=d.chofer, hora_llegada=d.hora_llegada, hora_salida=d.hora_salida,
                    temperatura_camion=d.temperatura_camion, destino=d.destino, observaciones=d.observaciones)
    except HTTPException:
        raise
    except Exception as e:
        logging.getLogger("trazabilidad").exception("materia_prima.py"); raise HTTPException(status_code=400, detail="No se pudo registrar el despacho. Intente de nuevo; si sigue fallando avise al administrador.") from e
    return {**nuevo, "movimiento_id": mov_id, "total_despachado": despachado + d.cantidad, "recibido": recibido,
            "saldo": recibido - despachado - d.cantidad, "unidad": unidad}


@router.get("/despachos")
def listar_despachos(limit: int = 30, desde: Optional[date] = None, hasta: Optional[date] = None):
    return query(
        """SELECT d.id, d.fecha_registro, d.lote_mp, d.cantidad, d.unidad, d.destino, o.nombre AS operario
           FROM despachos_materia_prima d JOIN operarios o ON o.id = d.operario_id
           WHERE (%s::date IS NULL OR d.fecha_registro::date >= %s) AND (%s::date IS NULL OR d.fecha_registro::date <= %s)
           ORDER BY d.fecha_registro DESC LIMIT %s;""", (desde, desde, hasta, hasta, min(max(limit, 1), 200)))


# ---------------- Existencias de materia prima (solo lectura) ----------------
SQL_EXISTENCIAS = """
WITH lotes AS (
    SELECT r.lote_mp, r.producto, r.unidad, COALESCE(p.nombre, '—') AS proveedor,
           r.fecha_recepcion::date AS dia_rec, r.cantidad
    FROM recepcion_materia_prima r LEFT JOIN proveedores p ON p.id = r.proveedor_id
    WHERE r.fecha_recepcion::date <= %(f)s
), sal AS (
    SELECT d.lote_mp,
      COALESCE(SUM(d.cantidad) FILTER (WHERE d.fecha_registro::date <  %(f)s), 0) AS sal_antes,
      COALESCE(SUM(d.cantidad) FILTER (WHERE d.fecha_registro::date =  %(f)s), 0) AS sal_hoy
    FROM despachos_materia_prima d GROUP BY d.lote_mp
)
SELECT l.lote_mp, l.producto, l.unidad, l.proveedor, l.dia_rec,
       CASE WHEN l.dia_rec <  %(f)s THEN l.cantidad ELSE 0 END - COALESCE(s.sal_antes, 0) AS inicio,
       CASE WHEN l.dia_rec =  %(f)s THEN l.cantidad ELSE 0 END AS entro,
       COALESCE(s.sal_hoy, 0) AS salio
FROM lotes l LEFT JOIN sal s ON s.lote_mp = l.lote_mp
ORDER BY l.dia_rec, l.lote_mp;
"""


@router.get("/existencias")
def existencias(fecha: Optional[date] = None, solo_con_saldo: bool = True):
    """Saldo de materia prima al día `fecha`: lo que entra suma y lo que sale resta; el saldo inicial de un día es el final del anterior.
    Agrupado por producto, con el detalle por lote del más viejo al más nuevo (el primero en entrar es el primero en salir)."""
    f = fecha or hoy()
    grupos: dict = {}
    for r in query(SQL_EXISTENCIAS, {"f": f}):
        ini, ent, sal = float(r["inicio"]), float(r["entro"]), float(r["salio"])
        fin = ini + ent - sal
        if solo_con_saldo and ini == ent == sal == fin == 0:
            continue
        if solo_con_saldo and fin <= 1e-9 and ent == 0 and sal == 0:
            continue
        clave = ((r["producto"] or "").strip().lower(), r["unidad"])
        g = grupos.setdefault(clave, {"producto": (r["producto"] or "").strip(), "unidad": r["unidad"],
                                      "inicio": 0.0, "entro": 0.0, "salio": 0.0, "final": 0.0, "lotes": []})
        g["inicio"] += ini; g["entro"] += ent; g["salio"] += sal; g["final"] += fin
        g["lotes"].append({"lote_mp": r["lote_mp"], "proveedor": r["proveedor"], "fecha_recepcion": r["dia_rec"],
                           "inicio": ini, "entro": ent, "salio": sal, "final": fin, "dias": (f - r["dia_rec"]).days})
    productos = sorted(grupos.values(), key=lambda g: g["producto"].lower())
    return {"fecha": f, "productos": productos}
