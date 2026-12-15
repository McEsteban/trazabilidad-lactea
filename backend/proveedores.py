"""
Trazabilidad Láctea · Proveedores: alta, lista de productos que trae cada uno e historial de calidad
(cuántos análisis y cuántos productos salieron de rango).
"""
import logging
from fastapi import APIRouter, HTTPException
from modelos import Modelo
from typing import Optional
from database import query, get_conn

router = APIRouter(tags=["Proveedores"])


class NuevoProveedor(Modelo):
    nombre: str
    tipo_materia_prima: Optional[str] = None


class ProductosDeProveedor(Modelo):
    producto_ids: list[int]


@router.post("/proveedores", status_code=201)
def crear_proveedor(p: NuevoProveedor):
    nombre = p.nombre.strip()
    if not nombre:
        raise HTTPException(status_code=400, detail="Falta el nombre del proveedor")
    if query("SELECT 1 AS ok FROM proveedores WHERE lower(nombre) = lower(%s);", (nombre,), fetch="one"):
        raise HTTPException(status_code=409, detail="Ya existe un proveedor con ese nombre")
    return query(
        "INSERT INTO proveedores (nombre, tipo_materia_prima) VALUES (%s, %s) RETURNING id, nombre, tipo_materia_prima;",
        (nombre, (p.tipo_materia_prima or "").strip() or None), fetch="one")


@router.get("/proveedores/{proveedor_id}/productos")
def productos_del_proveedor(proveedor_id: int):
    return query(
        """SELECT pr.id, pr.nombre FROM proveedor_productos pp
           JOIN productos pr ON pr.id = pp.producto_id
           WHERE pp.proveedor_id = %s ORDER BY pr.nombre;""", (proveedor_id,))


@router.put("/proveedores/{proveedor_id}/productos")
def definir_productos_del_proveedor(proveedor_id: int, body: ProductosDeProveedor):
    if not query("SELECT 1 AS ok FROM proveedores WHERE id = %s;", (proveedor_id,), fetch="one"):
        raise HTTPException(status_code=404, detail="Proveedor no encontrado")
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM proveedor_productos WHERE proveedor_id = %s;", (proveedor_id,))
                for pid in sorted(set(body.producto_ids)):
                    cur.execute("INSERT INTO proveedor_productos (proveedor_id, producto_id) VALUES (%s, %s);",
                                (proveedor_id, pid))
    except Exception as e:
        logging.getLogger("trazabilidad").exception("proveedores.py"); raise HTTPException(status_code=400, detail="No se pudo guardar la lista. Intente de nuevo; si sigue fallando avise al administrador.") from e
    return productos_del_proveedor(proveedor_id)


@router.get("/estadistica/proveedores")
def estadistica_proveedores():
    """Por proveedor y producto: análisis hechos y cuántos salieron fuera de rango."""
    return query(
        """SELECT prov.id AS proveedor_id, prov.nombre AS proveedor, p.nombre AS producto,
                  COUNT(*) AS analisis,
                  SUM(CASE WHEN a.resultado = 'no_conforme' THEN 1 ELSE 0 END) AS fuera_de_rango,
                  ROUND(100.0 * SUM(CASE WHEN a.resultado = 'no_conforme' THEN 1 ELSE 0 END) / COUNT(*), 1)
                      AS pct_fuera_de_rango
           FROM analisis_laboratorio a
           JOIN proveedores prov ON prov.id = a.proveedor_id
           JOIN productos p ON p.id = a.producto_id
           GROUP BY prov.id, prov.nombre, p.nombre
           ORDER BY prov.nombre, p.nombre;""")


@router.get("/estadistica/proveedores/{proveedor_id}")
def historial_proveedor(proveedor_id: int):
    prov = query("SELECT id, nombre FROM proveedores WHERE id = %s;", (proveedor_id,), fetch="one")
    if not prov:
        raise HTTPException(status_code=404, detail="Proveedor no encontrado")
    por_prueba = query(
        """SELECT d.prueba, COUNT(*) AS medidas,
                  SUM(CASE WHEN d.dentro_rango = FALSE THEN 1 ELSE 0 END) AS fuera_de_rango
           FROM analisis_lab_detalle d JOIN analisis_laboratorio a ON a.id = d.analisis_id
           WHERE a.proveedor_id = %s AND d.dentro_rango IS NOT NULL
           GROUP BY d.prueba ORDER BY d.prueba;""", (proveedor_id,))
    ultimos = query(
        """SELECT a.id, a.fecha_registro, a.lote, p.nombre AS producto, a.resultado
           FROM analisis_laboratorio a JOIN productos p ON p.id = a.producto_id
           WHERE a.proveedor_id = %s ORDER BY a.fecha_registro DESC LIMIT 20;""", (proveedor_id,))
    resumen = query(
        """SELECT COUNT(*) AS analisis,
                  COALESCE(SUM(CASE WHEN resultado = 'no_conforme' THEN 1 ELSE 0 END), 0) AS fuera_de_rango
           FROM analisis_laboratorio WHERE proveedor_id = %s;""", (proveedor_id,), fetch="one")
    return {"proveedor": prov, "resumen": resumen, "por_prueba": por_prueba, "ultimos": ultimos,
            "productos": productos_del_proveedor(proveedor_id)}


@router.get("/productos/{producto_id}/proveedores")
def proveedores_del_producto(producto_id: int):
    """Proveedores que traen ese producto (según la lista cargada en proveedor_productos)."""
    return query(
        """SELECT pv.id, pv.nombre FROM proveedor_productos pp
           JOIN proveedores pv ON pv.id = pp.proveedor_id
           WHERE pp.producto_id = %s AND pv.activo ORDER BY pv.nombre;""", (producto_id,))
