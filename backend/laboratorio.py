"""
Trazabilidad Láctea · Pestaña LABORATORIO
Análisis fisicoquímicos (humedad, pH, sal) con evaluación automática contra el rango del
producto, análisis sensorial (conforme / no conforme) y, solo en la mozzarella, fundido e hilado.
El lote se ESCRIBE (viene de producción o del proveedor).
"""
import logging
from fastapi import APIRouter, HTTPException
from modelos import Modelo
from typing import Optional
from datetime import date
import psycopg2.extras
from database import query, get_conn
from documentos import validar_lote
from documentos import validar_temperatura
from claves import verificar_operario

router = APIRouter(prefix="/lab", tags=["Laboratorio"])

ATRIBUTOS_SENSORIALES = ["Color", "Sabor", "Olor", "Textura"]
PRUEBAS_FUNDIDO = ["Fundido", "Hilado"]   # solo productos con aplica_fundido


def dentro_de_rango(valor, vmin, vmax):
    """Rango de uno o dos lados. Sin ningún límite no se puede evaluar (None)."""
    if vmin is None and vmax is None:
        return None
    if vmin is not None and valor < float(vmin):
        return False
    if vmax is not None and valor > float(vmax):
        return False
    return True


class PruebaNumerica(Modelo):
    prueba: str
    valor: float


class PruebaConforme(Modelo):
    prueba: str
    conforme: bool


class NuevoAnalisis(Modelo):
    producto_id: int
    lote: str
    tipo_muestra: str = "producto_terminado"      # materia_prima | producto_terminado
    proveedor_id: Optional[int] = None
    operario_id: int
    clave: str = ""                               # PIN del operario: se verifica y nunca se guarda
    temperatura_prueba: Optional[float] = None
    observaciones: Optional[str] = None
    numericas: list[PruebaNumerica] = []          # las pruebas "No aplica" no se envían
    conformes: list[PruebaConforme] = []


@router.get("/productos")
def productos_laboratorio(para: Optional[str] = None):
    """Laboratorio solo ve los productos que se analizan; Recepción (para=recepcion) ve también los que solo se reciben."""
    extra = "" if para == "recepcion" else " AND NOT solo_recepcion"
    return query(f"SELECT id, nombre, aplica_fundido FROM productos WHERE activo{extra} ORDER BY nombre;")


@router.get("/productos/{producto_id}/pruebas")
def pruebas_del_producto(producto_id: int):
    prod = query("SELECT id, nombre, aplica_fundido FROM productos WHERE id = %s;", (producto_id,), fetch="one")
    if not prod:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    numericas = query(
        """SELECT id, prueba, unidad, valor_min, valor_max, confirmado
           FROM parametros_producto WHERE producto_id = %s ORDER BY id;""", (producto_id,))
    desc = {r["atributo"]: r["descripcion"] for r in query(
        "SELECT atributo, descripcion FROM criterios_sensoriales WHERE producto_id = %s;", (producto_id,))}
    sensoriales = [{"prueba": a, "descripcion": desc.get(a)} for a in ATRIBUTOS_SENSORIALES]
    if prod["aplica_fundido"]:
        sensoriales += [{"prueba": a, "descripcion": "Prueba de fundido a la temperatura indicada por Calidad"
                         if a == "Fundido" else None, "obligatoria": a == "Fundido"} for a in PRUEBAS_FUNDIDO]
    return {"producto": prod, "numericas": numericas, "sensoriales": sensoriales}


@router.post("/analisis", status_code=201)
def registrar_analisis(a: NuevoAnalisis):
    verificar_operario(a.operario_id, a.clave, "Laboratorio")
    lote = a.lote.strip()
    if not lote:
        raise HTTPException(status_code=400, detail="Falta el número de lote")
    validar_lote(lote, "El número de lote")
    if a.tipo_muestra not in ("materia_prima", "producto_terminado"):
        raise HTTPException(status_code=400, detail="Tipo de muestra inválido")
    if a.tipo_muestra == "materia_prima" and not a.proveedor_id:
        raise HTTPException(status_code=400, detail="Elija el proveedor de la materia prima")
    if not a.numericas and not a.conformes:
        raise HTTPException(status_code=400, detail="Registre al menos una medición o una prueba sensorial")
    for lista, etiqueta in ((a.numericas, "numéricas"), (a.conformes, "sensoriales")):
        nombres = [x.prueba for x in lista]
        if len(nombres) != len(set(nombres)):
            raise HTTPException(status_code=400, detail=f"Hay una prueba repetida entre las {etiqueta}")
    validar_temperatura(a.temperatura_prueba, "La temperatura de la prueba", 0, 100)
    prod = query("SELECT aplica_fundido FROM productos WHERE id = %s;", (a.producto_id,), fetch="one")
    if not prod:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    if prod["aplica_fundido"] and "Fundido" not in {c.prueba for c in a.conformes}:
        raise HTTPException(status_code=400, detail="La prueba de fundido es obligatoria para este producto")

    params = {p["prueba"]: p for p in query(
        "SELECT prueba, unidad, valor_min, valor_max FROM parametros_producto WHERE producto_id = %s;",
        (a.producto_id,))}
    detalle = []
    for n in a.numericas:
        p = params.get(n.prueba)
        if p is None:
            raise HTTPException(status_code=400, detail=f"La prueba '{n.prueba}' no está definida para este producto")
        if n.valor < 0:
            raise HTTPException(status_code=400, detail=f"{n.prueba}: el valor no puede ser negativo")
        if (p["unidad"] == "%" and n.valor > 100) or (n.prueba.lower() == "ph" and n.valor > 14):
            raise HTTPException(status_code=400, detail=f"{n.prueba}: {n.valor:g} no es un valor posible"
                                + (" (un porcentaje no pasa de 100)" if p["unidad"] == "%" else " (el pH va de 0 a 14)"))
        vmin = float(p["valor_min"]) if p["valor_min"] is not None else None
        vmax = float(p["valor_max"]) if p["valor_max"] is not None else None
        detalle.append({"prueba": n.prueba, "tipo": "numerica", "unidad": p["unidad"], "valor": n.valor,
                        "conforme": None, "valor_min": vmin, "valor_max": vmax,
                        "dentro_rango": dentro_de_rango(n.valor, vmin, vmax)})
    permitidas = set(ATRIBUTOS_SENSORIALES) | (set(PRUEBAS_FUNDIDO) if prod["aplica_fundido"] else set())
    for c in a.conformes:
        if c.prueba not in permitidas:
            raise HTTPException(status_code=400, detail=f"La prueba '{c.prueba}' no aplica a este producto")
        detalle.append({"prueba": c.prueba, "tipo": "conforme", "unidad": None, "valor": None,
                        "conforme": c.conforme, "valor_min": None, "valor_max": None,
                        "dentro_rango": c.conforme})

    evaluadas = [d["dentro_rango"] for d in detalle if d["dentro_rango"] is not None]
    resultado = "pendiente" if not evaluadas else ("conforme" if all(evaluadas) else "no_conforme")

    # todo o nada: el análisis y su detalle se guardan en una sola transacción
    try:
        with get_conn() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(
                    """INSERT INTO analisis_laboratorio
                       (producto_id, lote, tipo_muestra, proveedor_id, operario_id,
                        temperatura_prueba, resultado, observaciones)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id, fecha_registro;""",
                    (a.producto_id, lote, a.tipo_muestra, a.proveedor_id, a.operario_id,
                     a.temperatura_prueba, resultado, (a.observaciones or "").strip() or None))
                nuevo = dict(cur.fetchone())
                for d in detalle:
                    cur.execute(
                        """INSERT INTO analisis_lab_detalle
                           (analisis_id, prueba, tipo, unidad, valor_numerico, conforme,
                            valor_min, valor_max, dentro_rango)
                           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s);""",
                        (nuevo["id"], d["prueba"], d["tipo"], d["unidad"], d["valor"], d["conforme"],
                         d["valor_min"], d["valor_max"], d["dentro_rango"]))
    except Exception as e:
        logging.getLogger("trazabilidad").exception("laboratorio.py"); raise HTTPException(status_code=400, detail="No se pudo registrar el análisis. Intente de nuevo; si sigue fallando avise al administrador.") from e
    return {"id": nuevo["id"], "fecha_registro": nuevo["fecha_registro"], "resultado": resultado, "detalle": detalle}


@router.get("/analisis")
def listar_analisis(limit: int = 30, lote: Optional[str] = None, desde: Optional[date] = None, hasta: Optional[date] = None):
    cond, params = [], []
    if lote: cond.append("a.lote ILIKE %s"); params.append(f"%{lote.strip()}%")
    if desde: cond.append("a.fecha_registro::date >= %s"); params.append(desde)
    if hasta: cond.append("a.fecha_registro::date <= %s"); params.append(hasta)
    filtro = ("WHERE " + " AND ".join(cond)) if cond else ""
    return query(
        f"""SELECT a.id, a.fecha_registro, a.lote, a.tipo_muestra, a.resultado, p.nombre AS producto,
                   prov.nombre AS proveedor, o.nombre AS operario
            FROM analisis_laboratorio a
            JOIN productos p ON p.id = a.producto_id
            JOIN operarios o ON o.id = a.operario_id
            LEFT JOIN proveedores prov ON prov.id = a.proveedor_id
            {filtro} ORDER BY a.fecha_registro DESC LIMIT %s;""",
        tuple(params + [min(max(limit, 1), 200)]))


def analisis_completo(analisis_id: int):
    cab = query(
        """SELECT a.id, a.fecha_registro, a.lote, a.tipo_muestra, a.resultado, a.temperatura_prueba,
                  a.observaciones, p.nombre AS producto, prov.nombre AS proveedor, o.nombre AS operario
           FROM analisis_laboratorio a
           JOIN productos p ON p.id = a.producto_id
           JOIN operarios o ON o.id = a.operario_id
           LEFT JOIN proveedores prov ON prov.id = a.proveedor_id
           WHERE a.id = %s;""", (analisis_id,), fetch="one")
    if not cab:
        raise HTTPException(status_code=404, detail="Análisis no encontrado")
    cab["detalle"] = query(
        """SELECT prueba, tipo, unidad, valor_numerico, conforme, valor_min, valor_max, dentro_rango
           FROM analisis_lab_detalle WHERE analisis_id = %s ORDER BY id;""", (analisis_id,))
    return cab


@router.get("/analisis/{analisis_id}")
def obtener_analisis(analisis_id: int):
    return analisis_completo(analisis_id)
