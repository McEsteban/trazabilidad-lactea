-- ============================================================
-- Trazabilidad Láctea · Script 06 · RECEPCIÓN Y DESPACHO
--   Materia prima (proveedores), producto terminado (agentes) y documentos de entrada/salida con chofer.
--
-- Se puede correr varias veces sin perder datos. Conectado a la base "trazabilidad" como postgres,
-- DESPUÉS del 05.
-- ============================================================

-- ---------- Materia prima: recepción y despacho ----------
ALTER TABLE recepcion_materia_prima ADD COLUMN IF NOT EXISTS temperatura NUMERIC(5,1);
ALTER TABLE recepcion_materia_prima ADD COLUMN IF NOT EXISTS operario_id INTEGER REFERENCES operarios(id);
ALTER TABLE recepcion_materia_prima ADD COLUMN IF NOT EXISTS observaciones TEXT;

-- Características físicas que se revisan al recibir (editable sin tocar código)
CREATE TABLE IF NOT EXISTS caracteristicas_fisicas (
    id      SERIAL PRIMARY KEY,
    nombre  VARCHAR(60) NOT NULL UNIQUE,
    orden   INTEGER NOT NULL DEFAULT 0,
    activo  BOOLEAN NOT NULL DEFAULT TRUE
);
INSERT INTO caracteristicas_fisicas (nombre, orden) VALUES
  ('Color', 1), ('Olor', 2), ('Textura / aspecto', 3), ('Empaque íntegro y limpio', 4)
ON CONFLICT (nombre) DO NOTHING;

CREATE TABLE IF NOT EXISTS recepcion_mp_caracteristicas (
    id            SERIAL PRIMARY KEY,
    recepcion_id  INTEGER NOT NULL REFERENCES recepcion_materia_prima(id) ON DELETE CASCADE,
    caracteristica VARCHAR(60) NOT NULL,
    conforme      BOOLEAN NOT NULL
);

-- Salidas de materia prima (solo registro de trazabilidad; no es control de inventario)
CREATE TABLE IF NOT EXISTS despachos_materia_prima (
    id             SERIAL PRIMARY KEY,
    lote_mp        VARCHAR(50) NOT NULL REFERENCES recepcion_materia_prima(lote_mp),
    cantidad       NUMERIC(10,2) NOT NULL CHECK (cantidad > 0),
    unidad         VARCHAR(20) NOT NULL DEFAULT 'kg',
    destino        VARCHAR(100) NOT NULL,
    operario_id    INTEGER NOT NULL REFERENCES operarios(id),
    observaciones  TEXT,
    fecha_registro TIMESTAMP NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_despachos_lote ON despachos_materia_prima (lote_mp);

-- ---------- Agentes ----------
-- Un agente se lleva producto (despacho) y regresa con lo que no vendió (recepción).
CREATE TABLE IF NOT EXISTS agentes (
    id      SERIAL PRIMARY KEY,
    nombre  VARCHAR(120) NOT NULL UNIQUE,
    activo  BOOLEAN NOT NULL DEFAULT TRUE
);

-- ---------- Documentos de entrada y salida ----------
-- Un documento = un viaje: chofer, hora de llegada y de salida, temperatura del camión, producto y firmas (PDF).
CREATE TABLE IF NOT EXISTS movimientos (
    id                 SERIAL PRIMARY KEY,
    tipo               VARCHAR(25) NOT NULL
                       CHECK (tipo IN ('recepcion_proveedor', 'despacho_mp', 'despacho_agente', 'recepcion_agente')),
    proveedor_id       INTEGER REFERENCES proveedores(id),
    agente_id          INTEGER REFERENCES agentes(id),
    despacho_ref_id    INTEGER REFERENCES movimientos(id),   -- la recepción de un agente cierra un despacho
    chofer             VARCHAR(120),
    hora_llegada       TIME,
    hora_salida        TIME,
    temperatura_camion NUMERIC(5,1),
    destino            VARCHAR(100),
    operario_id        INTEGER NOT NULL REFERENCES operarios(id),
    observaciones      TEXT,
    fecha_registro     TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS movimiento_lineas (
    id            SERIAL PRIMARY KEY,
    movimiento_id INTEGER NOT NULL REFERENCES movimientos(id) ON DELETE CASCADE,
    lote          VARCHAR(50) NOT NULL,
    producto      VARCHAR(200),
    cantidad      NUMERIC(12,3) NOT NULL CHECK (cantidad >= 0),     -- despachada, recibida o devuelta
    unidad        VARCHAR(10) NOT NULL DEFAULT 'kg'
);

CREATE INDEX IF NOT EXISTS idx_mov_tipo    ON movimientos (tipo, fecha_registro);
CREATE INDEX IF NOT EXISTS idx_mov_agente  ON movimientos (agente_id);
CREATE INDEX IF NOT EXISTS idx_mov_lin_lote ON movimiento_lineas (lote);

-- Vista plana para Power BI: ventas por agente (lo despachado menos lo que regresó)
CREATE OR REPLACE VIEW vista_agentes_resumen AS
SELECT a.nombre AS agente, d.id AS despacho_id, d.fecha_registro AS fecha_despacho, d.chofer,
       l.lote, l.producto, l.unidad,
       l.cantidad AS despachado,
       COALESCE((SELECT SUM(rl.cantidad) FROM movimientos r
                  JOIN movimiento_lineas rl ON rl.movimiento_id = r.id AND rl.lote = l.lote
                 WHERE r.tipo = 'recepcion_agente' AND r.despacho_ref_id = d.id), 0) AS devuelto
FROM movimientos d
JOIN agentes a ON a.id = d.agente_id
JOIN movimiento_lineas l ON l.movimiento_id = d.id
WHERE d.tipo = 'despacho_agente';

GRANT SELECT, INSERT, UPDATE ON caracteristicas_fisicas, recepcion_mp_caracteristicas, despachos_materia_prima,
      agentes, movimientos, movimiento_lineas TO traza_app;
GRANT INSERT, UPDATE ON recepcion_materia_prima TO traza_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO traza_app;
GRANT SELECT ON vista_agentes_resumen TO traza_app;
