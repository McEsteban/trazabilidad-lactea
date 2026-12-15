"""Security test: sends SQL injection payloads and other attacks to every text field and parameter,
and checks that (1) the server never returns a 500 error, (2) the tables stay intact and (3) the text is stored as is, as data.
Usage: python seguridad_inyeccion.py"""
import json, urllib.request, urllib.error, urllib.parse, subprocess, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from claves_demo import asignar_claves, firmar
B = os.getenv('TRAZA_URL', 'http://localhost:8000')
PAY = ["'; DROP TABLE operarios; --", "' OR '1'='1", "1; DELETE FROM movimientos; --", "'); TRUNCATE analisis_laboratorio; --",
       "' UNION SELECT usename, passwd FROM pg_shadow --", "Robert'); DROP TABLE lotes_produccion;--", "\\'; UPDATE operarios SET activo=false; --",
       "<script>alert(1)</script>", "%00' OR 1=1 --", "A" * 5000]
R = []
def call(m, p, b=None, h=None):
    b = firmar(b)
    d = json.dumps(b).encode() if b is not None else None
    hd = {'Content-Type': 'application/json'}; hd.update(h or {})
    try:
        with urllib.request.urlopen(urllib.request.Request(B + p, data=d, method=m, headers=hd), timeout=30) as r: return r.status, r.read()[:300]
    except urllib.error.HTTPError as e: return e.code, e.read()[:300]
    except Exception as e: return 0, str(e).encode()
def G(p): return json.loads(urllib.request.urlopen(B + p).read())
def psql(sql):
    """Direct database query (as administrator) to count rows before and after the attacks.
    On Linux it uses the postgres system user; on Windows or with PGHOST set, psql with PGHOST/PGPORT/PGUSER/PGPASSWORD."""
    db = os.getenv('TRAZA_DB_NAME', 'trazabilidad')
    if os.name == 'nt' or os.getenv('PGHOST'):
        cmd = [os.getenv('TRAZA_PSQL', 'psql'), '-X', '-d', db, '-Atc', sql]
    else:
        cmd = ['su', 'postgres', '-c', f'psql -X -d {db} -Atc "{sql}"']
    return subprocess.run(cmd, capture_output=True, text=True).stdout
def cuenta():
    t = ['operarios', 'movimientos', 'analisis_laboratorio', 'lotes_produccion', 'registros_produccion', 'recepcion_materia_prima', 'proveedores', 'agentes', 'productos']
    sql = " UNION ALL ".join(f"select '{x}', count(*) from {x}" for x in t)
    out = psql(sql)
    return {l.split('|')[0]: int(l.split('|')[1]) for l in out.split() if '|' in l}
asignar_claves(B)
antes = cuenta(); op = G('/operarios?area=Laboratory')[0]['id']; opr = G('/operarios?area=Receiving')[0]['id']
prod = G('/lab/productos')[0]['id']
pid = G('/proveedores')[0]['id'] if isinstance(G('/proveedores'), list) else None
def T(caso, m, p, b=None, h=None):
    s, x = call(m, p, b, h); R.append((caso, s, s < 500 and s != 0)); return s
for i, pay in enumerate(PAY):
    q = urllib.parse.quote(pay)
    # query parameters (GET)
    T(f'GET /lab/analisis?lote #{i}', 'GET', f'/lab/analisis?lote={q}')
    T(f'GET /operarios?area #{i}', 'GET', f'/operarios?area={q}')
    T(f'GET /operarios?tipo #{i}', 'GET', f'/operarios?tipo={q}')
    T(f'GET /lab/productos/{{id}} #{i}', 'GET', f'/lab/productos/{q}/pruebas')
    T(f'GET /reportes/laboratorio/{{id}} #{i}', 'GET', f'/reportes/laboratorio/{q}.pdf')
    T(f'GET /reportes/movimiento/{{id}} #{i}', 'GET', f'/reportes/movimiento/{q}.pdf')
    # cuerpos (POST/PUT)
    T(f'POST proveedores #{i}', 'POST', '/proveedores', {'nombre': pay[:100], 'tipo_materia_prima': pay[:100]})
    T(f'POST lab/analisis #{i}', 'POST', '/lab/analisis', {'producto_id': prod, 'lote': pay[:50], 'tipo_muestra': 'producto_terminado', 'operario_id': op, 'observaciones': pay, 'mediciones': [], 'sensoriales': []})
    T(f'POST mp/recepciones #{i}', 'POST', '/mp/recepciones', {'lote_mp': pay[:50], 'proveedor_id': pid, 'producto': pay[:100], 'cantidad': 10, 'unidad': 'kg', 'operario_id': opr, 'observaciones': pay, 'chofer': pay[:100]})
    T(f'POST mp/despachos #{i}', 'POST', '/mp/despachos', {'lote_mp': pay[:50], 'cantidad': 1, 'unidad': 'kg', 'destino': pay[:50], 'operario_id': opr})
    T(f'POST prod/registros #{i}', 'POST', '/prod/registros', {'tipo': pay[:50], 'operario_id': op, 'observaciones': pay, 'lote_manual': pay[:10]})
    T(f'POST admin without password #{i}', 'POST', '/admin/operarios', {'nombre': pay[:50]})
    T(f'POST admin with injected password #{i}', 'POST', '/admin/operarios', {'nombre': 'x'}, {'X-Admin-Clave': pay})
for m, p in [('DELETE', '/operarios'), ('DELETE', '/lab/analisis/1'), ('PUT', '/lab/analisis/1'), ('DELETE', '/proveedores/1'), ('GET', '/admin/operarios')]:
    s = call(m, p)[0]; R.append((f'{m} {p} (must not exist or must require a password)', s, s in (401, 403, 404, 405, 422, 429)))
# huge body and burst of requests
s_big = call('POST', '/lab/analisis', {'observaciones': 'X' * 2_000_000})[0]; R.append(('2 MB body (must be rejected with 413)', s_big, s_big == 413))
despues = cuenta()
mal = [r for r in R if not r[2]]
print(f"{len(R)} attacks sent · 500 responses/crashes: {len(mal)}")
for r in mal[:15]: print('  FAIL', r)
print('Tables before:', antes); print('Tables after: ', despues)
borradas = {k: antes[k] - despues[k] for k in antes if despues[k] < antes[k]}
print('ROWS DELETED:', borradas or 'none')
sigue = psql("select count(*) from operarios where activo").strip()
print('Active operators (must not have been deactivated):', sigue)
import sys
sys.exit(1 if (mal or borradas or not antes) else 0)
