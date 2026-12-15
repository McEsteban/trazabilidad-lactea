"""
Dairy Traceability · Quality and food-safety capture backend (FastAPI + PostgreSQL)

Arranque:   python -m uvicorn main:app --host 0.0.0.0 --port 8000
Interactive API documentation:   http://localhost:8000/docs

Modules (one file per tab or topic):
  laboratorio.py          /lab/...          analyses with automatic ranges, sensory and melt (mozzarella)
  produccion.py           /prod/...         types and areas, coding catalog and automatic lot
  registros_produccion.py /prod/registros   every production sheet (F-...), with mass balance, loss and warnings
  materia_prima.py        /mp/...           raw material receiving and dispatch, stock (never dispatching more than the balance)
  agentes.py              /agentes/...      product dispatch to agents and settlement of what was sold
  proveedores.py          /proveedores, /estadistica/proveedores    sign-up, products per supplier, history
  inventario.py           /inventario/...   daily balance per lot (FIFO) and traceability, read-only
  chatbot.py              /chatbot          inventory query assistant (no external services)
  admin.py                /admin/...        Settings (password-protected): operators, suppliers and their products, agents, products by area
  reportes.py             /reportes/...pdf  PDF with template, logo and signature boxes
  documentos.py           (internal)        inbound/outbound documents with driver and balances per lot
  database.py             (internal)        PostgreSQL connection with a connection pool

Only the small lists shared by several tabs live here.
"""
import os, time, logging
from collections import defaultdict, deque
from fastapi import FastAPI, Request, HTTPException
from modelos import Modelo
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from database import query
from laboratorio import router as lab_router
from proveedores import router as prov_router
from produccion import router as prod_router
from registros_produccion import router as regprod_router
from materia_prima import router as mp_router
from agentes import router as agentes_router
from reportes import router as rep_router
from admin import router as admin_router
from inventario import router as inv_router
from chatbot import router as chat_router
from claves import verificar_operario, guardar_clave

app = FastAPI(title="Dairy Traceability", version="1.0.0")

for router in (lab_router, prov_router, prod_router, regprod_router, mp_router, agentes_router, rep_router, admin_router, inv_router, chat_router):
    app.include_router(router)

# In development any origin is allowed. In production: TRAZA_CORS="https://plant.example.com"
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.getenv("TRAZA_CORS", "*").split(",")],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---- API protection ----
MAX_CUERPO = int(os.getenv("TRAZA_MAX_CUERPO", str(1_000_000)))       # 1 MB: no form weighs more
MAX_POR_MINUTO = int(os.getenv("TRAZA_MAX_POR_MINUTO", "1200"))        # per device (IP address)
_visitas: dict = defaultdict(deque)
if os.getenv("TRAZA_ADMIN_CLAVE", "admin-demo") == "admin-demo":
    logging.getLogger("trazabilidad").warning("WARNING: the development admin password is in use; set TRAZA_ADMIN_CLAVE before using the app in the plant.")


@app.middleware("http")
async def proteger(request: Request, call_next):
    ip = request.client.host if request.client else "?"
    ahora = time.monotonic(); q = _visitas[ip]
    while q and ahora - q[0] > 60:
        q.popleft()
    if len(q) >= MAX_POR_MINUTO:
        return JSONResponse(status_code=429, content={"detail": "Too many requests from this device. Wait a moment."})
    q.append(ahora)
    if int(request.headers.get("content-length") or 0) > MAX_CUERPO:
        return JSONResponse(status_code=413, content={"detail": "The request is too large."})
    if "\x00" in request.url.query or "%00" in request.url.query:
        return JSONResponse(status_code=400, content={"detail": "Invalid parameter."})
    resp = await call_next(request)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "no-referrer"
    return resp


@app.get("/")
def root():
    return {"status": "ok", "servicio": "Dairy Traceability"}


@app.get("/operarios")
def listar_operarios(area: str = "", tipo: str = ""):
    """Active operators. ?area=Laboratory|Receiving|Portioning... or ?tipo=<production sheet>
    filter by the areas assigned in the Settings panel."""
    if tipo:  # a sheet (Bakery cheese, Pasteurization...) belongs to the area it hangs from
        f = query("SELECT COALESCE(area, etiqueta) AS a FROM tipos_produccion WHERE etiqueta = %s;", (tipo,), fetch="one")
        area = f["a"] if f else tipo
    if area:
        return query(
            """SELECT o.id, o.nombre, o.puesto FROM operarios o
               JOIN operario_areas oa ON oa.operario_id = o.id AND oa.area = %s
               WHERE o.activo ORDER BY o.nombre;""", (area,))
    return query("SELECT id, nombre, puesto FROM operarios WHERE activo ORDER BY nombre;")


class CambioClave(Modelo):
    actual: str
    nueva: str


@app.post("/operarios/{operario_id}/clave")
def cambiar_mi_clave(operario_id: int, c: CambioClave):
    """Operators change their own PIN: the current one is required (so nobody changes someone else's)."""
    verificar_operario(operario_id, c.actual)
    if c.actual.strip() == c.nueva.strip():
        raise HTTPException(status_code=400, detail="The new PIN must be different from the current one")
    guardar_clave(operario_id, c.nueva)
    return {"ok": True}


@app.get("/proveedores")
def listar_proveedores():
    return query("SELECT id, nombre, tipo_materia_prima FROM proveedores WHERE activo ORDER BY nombre;")


@app.get("/materia-prima")
def listar_materia_prima():
    """Raw material lots received (suggestions for the production forms)."""
    return query(
        """SELECT r.lote_mp, r.producto, r.cantidad, r.unidad, p.nombre AS proveedor
           FROM recepcion_materia_prima r JOIN proveedores p ON p.id = r.proveedor_id
           ORDER BY r.fecha_recepcion DESC;""")
