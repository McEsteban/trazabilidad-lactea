"""
Dairy Traceability · Settings panel (access with the admin password)

Everything here requires the X-Admin-Clave header. The password is set with the environment variable
TRAZA_ADMIN_CLAVE (if it is missing a development one is used: change it before using the app in the plant).

Nothing is deleted: operators, suppliers and agents are DEACTIVATED (they stop appearing in the lists but
are kept in earlier records and PDFs) and can be reactivated.
"""
import hmac
import os
import time
from fastapi import APIRouter, Depends, Header, HTTPException
from modelos import Modelo
from typing import Optional
from database import query, get_conn
from claves import validar_formato, generar_huella, guardar_clave

CLAVE_ADMIN = os.getenv("TRAZA_ADMIN_CLAVE", "admin-demo")

# Laboratory and Receiving plus the six Production areas (the buttons on the Production tab).
AREAS = ["Laboratory", "Receiving", "Portioning", "Mozzarella", "Packaging", "Smoked", "Production", "Dehydrated"]

_fallos: dict = {"n": 0, "hasta": 0.0}


def exigir_admin(x_admin_clave: Optional[str] = Header(default=None)):
    ahora = time.time()
    if ahora < _fallos["hasta"]:
        raise HTTPException(status_code=429, detail="Too many attempts. Wait a minute and try again.")
    ok = x_admin_clave is not None and hmac.compare_digest(x_admin_clave.encode(), CLAVE_ADMIN.encode())
    if not ok:
        _fallos["n"] += 1
        if _fallos["n"] >= 5:
            _fallos["n"], _fallos["hasta"] = 0, ahora + 60
        raise HTTPException(status_code=401, detail="Incorrect admin password")
    _fallos["n"] = 0


router = APIRouter(prefix="/admin", tags=["Settings"], dependencies=[Depends(exigir_admin)])


@router.post("/verificar")
def verificar():
    return {"ok": True}


@router.get("/areas")
def areas():
    return AREAS


# ---------------------------------------------------------------- operarios
class OperarioIn(Modelo):
    nombre: str
    areas: list[str]
    clave: Optional[str] = None      # optional when creating: the operator's initial PIN


class ClaveIn(Modelo):
    clave: str


class ActivoIn(Modelo):
    activo: bool


def _areas_validas(areas: list[str]) -> list[str]:
    malas = [a for a in areas if a not in AREAS]
    if malas:
        raise HTTPException(status_code=400, detail=f"Unknown area: {', '.join(malas)}")
    return sorted(set(areas), key=AREAS.index)


def _operarios():
    filas = query(
        """SELECT o.id, o.nombre, o.puesto, o.activo, (o.clave_hash IS NOT NULL) AS tiene_clave,
                  COALESCE(array_agg(oa.area) FILTER (WHERE oa.area IS NOT NULL), '{}') AS areas
           FROM operarios o LEFT JOIN operario_areas oa ON oa.operario_id = o.id
           GROUP BY o.id ORDER BY o.activo DESC, o.nombre;""")
    for f in filas:
        f["areas"] = sorted(f["areas"], key=lambda a: AREAS.index(a) if a in AREAS else 99)
    return filas


@router.get("/operarios")
def listar_operarios():
    return _operarios()


@router.post("/operarios", status_code=201)
def crear_operario(o: OperarioIn):
    nombre = " ".join(o.nombre.split())
    if not nombre:
        raise HTTPException(status_code=400, detail="The name is missing")
    areas = _areas_validas(o.areas)
    if not areas:
        raise HTTPException(status_code=400, detail="Choose at least one area")
    huella = generar_huella(validar_formato(o.clave)) if o.clave else None
    ya = query("SELECT id, activo FROM operarios WHERE lower(nombre) = lower(%s);", (nombre,), fetch="one")
    if ya:
        raise HTTPException(status_code=409, detail="An operator with that name already exists"
                            + ("" if ya["activo"] else " (it is deactivated: reactivate it in the list)"))
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("INSERT INTO operarios (nombre, puesto, clave_hash, clave_cambiada_en) VALUES (%s, 'Plant operator', %s, CASE WHEN %s IS NULL THEN NULL ELSE now() END) RETURNING id;",
                        (nombre, huella, huella))
            oid = cur.fetchone()[0]
            for a in areas:
                cur.execute("INSERT INTO operario_areas (operario_id, area) VALUES (%s, %s);", (oid, a))
    return {"id": oid}


@router.put("/operarios/{operario_id}")
def editar_operario(operario_id: int, o: OperarioIn):
    nombre = " ".join(o.nombre.split())
    if not nombre:
        raise HTTPException(status_code=400, detail="The name is missing")
    areas = _areas_validas(o.areas)
    if not query("SELECT 1 AS ok FROM operarios WHERE id = %s;", (operario_id,), fetch="one"):
        raise HTTPException(status_code=404, detail="Operator not found")
    if query("SELECT 1 AS ok FROM operarios WHERE lower(nombre) = lower(%s) AND id <> %s;", (nombre, operario_id), fetch="one"):
        raise HTTPException(status_code=409, detail="Another operator with that name already exists")
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE operarios SET nombre = %s WHERE id = %s;", (nombre, operario_id))
            cur.execute("DELETE FROM operario_areas WHERE operario_id = %s;", (operario_id,))
            for a in areas:
                cur.execute("INSERT INTO operario_areas (operario_id, area) VALUES (%s, %s);", (operario_id, a))
    return {"ok": True}


@router.put("/operarios/{operario_id}/clave")
def asignar_clave(operario_id: int, b: ClaveIn):
    """Assigns or resets the operator's PIN. The administrator hands it over in person."""
    if not query("SELECT 1 AS ok FROM operarios WHERE id = %s;", (operario_id,), fetch="one"):
        raise HTTPException(status_code=404, detail="Operator not found")
    guardar_clave(operario_id, b.clave)
    return {"ok": True}


@router.post("/operarios/{operario_id}/activo")
def activar_operario(operario_id: int, b: ActivoIn):
    if not query("SELECT 1 AS ok FROM operarios WHERE id = %s;", (operario_id,), fetch="one"):
        raise HTTPException(status_code=404, detail="Operator not found")
    query("UPDATE operarios SET activo = %s WHERE id = %s;", (b.activo, operario_id), fetch="none")
    return {"ok": True}


# ---------------------------------------------------------------- suppliers and agents
class NombreIn(Modelo):
    nombre: str


def _alta(tabla: str, nombre: str, etiqueta: str):
    nombre = " ".join(nombre.split())
    if not nombre:
        raise HTTPException(status_code=400, detail="The name is missing")
    if query(f"SELECT 1 AS ok FROM {tabla} WHERE lower(nombre) = lower(%s);", (nombre,), fetch="one"):
        raise HTTPException(status_code=409, detail=f"{etiqueta} with that name already exists (if it is deactivated, reactivate it in the list)")
    return query(f"INSERT INTO {tabla} (nombre) VALUES (%s) RETURNING id;", (nombre,), fetch="one")


def _activar(tabla: str, fila_id: int, activo: bool):
    if not query(f"SELECT 1 AS ok FROM {tabla} WHERE id = %s;", (fila_id,), fetch="one"):
        raise HTTPException(status_code=404, detail="Not found")
    query(f"UPDATE {tabla} SET activo = %s WHERE id = %s;", (activo, fila_id), fetch="none")
    return {"ok": True}


@router.get("/proveedores")
def listar_proveedores():
    return query(
        """SELECT p.id, p.nombre, p.activo,
                  (SELECT COUNT(*) FROM proveedor_productos pp WHERE pp.proveedor_id = p.id) AS n_productos
           FROM proveedores p ORDER BY p.activo DESC, p.nombre;""")


@router.get("/proveedores/{fila_id}/productos")
def productos_de_proveedor(fila_id: int):
    """Products assigned to the supplier and active products not yet assigned (so they can be added)."""
    if not query("SELECT 1 AS ok FROM proveedores WHERE id = %s;", (fila_id,), fetch="one"):
        raise HTTPException(status_code=404, detail="Supplier not found")
    asignados = query(
        """SELECT pr.id, pr.nombre FROM proveedor_productos pp JOIN productos pr ON pr.id = pp.producto_id
           WHERE pp.proveedor_id = %s ORDER BY pr.nombre;""", (fila_id,))
    disponibles = query(
        """SELECT pr.id, pr.nombre FROM productos pr
           WHERE pr.activo AND NOT EXISTS (SELECT 1 FROM proveedor_productos pp WHERE pp.proveedor_id = %s AND pp.producto_id = pr.id)
           ORDER BY pr.nombre;""", (fila_id,))
    return {"asignados": asignados, "disponibles": disponibles}


@router.post("/proveedores/{fila_id}/productos/{producto_id}")
def asignar_producto(fila_id: int, producto_id: int):
    if not query("SELECT 1 AS ok FROM proveedores WHERE id = %s;", (fila_id,), fetch="one"):
        raise HTTPException(status_code=404, detail="Supplier not found")
    if not query("SELECT 1 AS ok FROM productos WHERE id = %s;", (producto_id,), fetch="one"):
        raise HTTPException(status_code=404, detail="Product not found")
    query("INSERT INTO proveedor_productos (proveedor_id, producto_id) VALUES (%s, %s) ON CONFLICT DO NOTHING;",
          (fila_id, producto_id), fetch="none")
    return {"ok": True}


@router.delete("/proveedores/{fila_id}/productos/{producto_id}")
def quitar_producto(fila_id: int, producto_id: int):
    query("DELETE FROM proveedor_productos WHERE proveedor_id = %s AND producto_id = %s;",
          (fila_id, producto_id), fetch="none")
    return {"ok": True}


@router.post("/proveedores", status_code=201)
def crear_proveedor(b: NombreIn):
    return _alta("proveedores", b.nombre, "A supplier")


@router.post("/proveedores/{fila_id}/activo")
def activar_proveedor(fila_id: int, b: ActivoIn):
    return _activar("proveedores", fila_id, b.activo)


@router.get("/agentes")
def listar_agentes():
    return query("SELECT id, nombre, activo FROM agentes ORDER BY activo DESC, nombre;")


@router.post("/agentes", status_code=201)
def crear_agente(b: NombreIn):
    return _alta("agentes", b.nombre, "An agent")


@router.post("/agentes/{fila_id}/activo")
def activar_agente(fila_id: int, b: ActivoIn):
    return _activar("agentes", fila_id, b.activo)


# ---------------------------------------------------------------- products by area
class ProductosAreaIn(Modelo):
    tipo: str
    productos: list[str]


def _regla_presentacion(tipo: str) -> str:
    """Which catalog pack sizes are included when a product is added to a sheet."""
    if tipo == "Portioning":
        return "c.presentacion ILIKE 'Portioned%%'"
    if tipo in ("Smoked", "Bakery cheese", "Dehydration input"):
        return "c.presentacion NOT ILIKE 'Trimmings%%'"
    return "c.presentacion NOT ILIKE 'Portioned%%' AND c.presentacion NOT ILIKE 'Trimmings%%'"


def _tipos_con_catalogo():
    # Sheets that pick a product from the catalog (Dehydration output works with lots already open).
    return [r["etiqueta"] for r in query(
        "SELECT etiqueta FROM tipos_produccion WHERE activo AND formulario IS NOT NULL AND etiqueta <> 'Dehydration output' ORDER BY orden;")]


@router.get("/productos-area")
def productos_area(tipo: Optional[str] = None):
    tipos = _tipos_con_catalogo()
    if not tipo:
        return {"tipos": tipos}
    if tipo not in tipos:
        raise HTTPException(status_code=404, detail="Sheet not found")
    filas = query(
        """SELECT c.producto,
                  COUNT(t.catalogo_id) AS incluidas, COUNT(*) AS total
           FROM catalogo_codificacion c
           LEFT JOIN tipo_produccion_catalogo t ON t.catalogo_id = c.id AND t.tipo_etiqueta = %s
           WHERE c.activo GROUP BY c.producto ORDER BY c.producto;""", (tipo,))
    return {"tipos": tipos,
            "productos": [{"producto": f["producto"], "incluido": f["incluidas"] > 0} for f in filas]}


@router.put("/productos-area")
def guardar_productos_area(b: ProductosAreaIn):
    if b.tipo not in _tipos_con_catalogo():
        raise HTTPException(status_code=404, detail="Sheet not found")
    elegidos = set(b.productos)
    existentes = {r["producto"] for r in query("SELECT DISTINCT producto FROM catalogo_codificacion WHERE activo;")}
    if not elegidos <= existentes:
        raise HTTPException(status_code=400, detail="Some products do not exist in the catalog")
    regla = _regla_presentacion(b.tipo)
    with get_conn() as conn:
        with conn.cursor() as cur:
            # Remove the ones that are no longer chosen
            cur.execute(
                """DELETE FROM tipo_produccion_catalogo t USING catalogo_codificacion c
                   WHERE c.id = t.catalogo_id AND t.tipo_etiqueta = %s AND NOT (c.producto = ANY(%s));""",
                (b.tipo, list(elegidos)))
            # Add the new ones (the ones already there keep their pack sizes as they are)
            cur.execute(
                f"""INSERT INTO tipo_produccion_catalogo (tipo_etiqueta, catalogo_id)
                    SELECT %s, c.id FROM catalogo_codificacion c
                    WHERE c.activo AND c.producto = ANY(%s) AND ({regla})
                      AND NOT EXISTS (SELECT 1 FROM tipo_produccion_catalogo x
                                      WHERE x.tipo_etiqueta = %s AND x.catalogo_id IN
                                        (SELECT id FROM catalogo_codificacion WHERE producto = c.producto))
                    ON CONFLICT DO NOTHING;""", (b.tipo, list(elegidos), b.tipo))
    return productos_area(b.tipo)
