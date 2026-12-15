-- ============================================================
-- Dairy Traceability · Script 05 · PRODUCTION
--   Coding catalog products (with packaging), automatic lot, production areas and types,
--   allowed products per type and the F-FRA / F-EMP digital forms.
--
-- Can be run several times without losing data. Connected to the "trazabilidad" database as postgres,
-- AFTER 04.
-- ============================================================

-- Lot format:
--   [product code 2][brand/pack code 2][year 2][julian day 3][daily sequence 1]
--   E.g.: 2650262831 = 26 (Fresh soft cheese) · 50 (500 g) · 26 (2026) · 283 (October 10) · 1
-- SAMPLE catalog: products, brands, shelf lives and packaging are fictitious.
CREATE TABLE IF NOT EXISTS catalogo_codificacion (
    id               SERIAL PRIMARY KEY,
    cod_producto     CHAR(2) NOT NULL,
    cod_variante     CHAR(2) NOT NULL,
    producto         VARCHAR(150) NOT NULL,
    marca            VARCHAR(100) NOT NULL,
    presentacion     VARCHAR(100) NOT NULL,
    vencimiento_dias INTEGER,
    empaque          VARCHAR(100),                     -- bag or packaging type
    empaque_ancho    INTEGER,                          -- bag dimensions
    empaque_largo    INTEGER,
    activo           BOOLEAN NOT NULL DEFAULT TRUE,
    UNIQUE (cod_producto, cod_variante)
);
ALTER TABLE catalogo_codificacion ADD COLUMN IF NOT EXISTS empaque_ancho INTEGER;
ALTER TABLE catalogo_codificacion ADD COLUMN IF NOT EXISTS empaque_largo INTEGER;

-- Each production lot stores which catalog product it is and when it expires
ALTER TABLE lotes_produccion ADD COLUMN IF NOT EXISTS catalogo_id INTEGER REFERENCES catalogo_codificacion(id);
ALTER TABLE lotes_produccion ADD COLUMN IF NOT EXISTS fecha_vencimiento DATE;

INSERT INTO catalogo_codificacion
  (cod_producto, cod_variante, producto, marca, presentacion, vencimiento_dias, empaque, empaque_ancho, empaque_largo, activo) VALUES
  ('10', '21', 'SEMI-HARD', 'Demo Dairy', 'Block', 35, 'Vacuum bag', NULL, NULL, TRUE),
  ('10', '30', 'SEMI-HARD', 'Demo Dairy', 'Portioned 300 g', 35, 'Vacuum bag', 6, 8, TRUE),
  ('10', '50', 'SEMI-HARD', 'Demo Dairy', 'Portioned 500 g', 35, 'Vacuum bag', 6, 8, TRUE),
  ('10', '55', 'SEMI-HARD', 'Selecta', 'Portioned 500 g', 35, 'Vacuum bag', 6, 8, TRUE),
  ('10', '71', 'SEMI-HARD', 'Demo Dairy', 'Portioned 1 kg', 35, 'Vacuum bag', 8, 10, TRUE),
  ('10', '03', 'SEMI-HARD', 'Demo Dairy', 'Grated 300 g', 60, 'Vacuum bag', 7, 9, TRUE),
  ('10', '10', 'SEMI-HARD', 'Demo Dairy', 'Grated 1 kg', 60, 'Polyethylene', 8, 12, TRUE),
  ('10', '42', 'SEMI-HARD', 'Client Brand A', 'Block', 35, 'Polyethylene', NULL, NULL, TRUE),
  ('10', '99', 'SEMI-HARD', 'Demo Dairy', 'Trimmings', 30, 'Polyethylene', NULL, NULL, TRUE),
  ('11', '50', 'TURRIALBA', 'Client Brand B', 'Portioned 500 g', 25, 'Vacuum bag', 6, 8, TRUE),
  ('11', '99', 'TURRIALBA', 'Demo Dairy', 'Trimmings', 20, 'Polyethylene', NULL, NULL, TRUE),
  ('12', '21', 'MOZZARELLA', 'Demo Dairy', 'Block', 40, 'Vacuum bag', 8, 16, TRUE),
  ('12', '03', 'MOZZARELLA', 'Demo Dairy', 'Grated 300 g', 40, 'Vacuum bag', 7, 9, TRUE),
  ('12', '10', 'MOZZARELLA', 'Demo Dairy', 'Grated 1 kg', 40, 'Vacuum bag', 9, 13, TRUE),
  ('12', '20', 'MOZZARELLA', 'Demo Dairy', 'Grated 2 kg', 40, 'Polyethylene', 10, 16, TRUE),
  ('12', '30', 'MOZZARELLA', 'Demo Dairy', 'Portioned 300 g', 40, 'Vacuum bag', 6, 8, TRUE),
  ('12', '50', 'MOZZARELLA', 'Demo Dairy', 'Portioned 500 g', 40, 'Vacuum bag', 7, 9, TRUE),
  ('12', '55', 'MOZZARELLA', 'Selecta', 'Portioned 500 g', 40, 'Vacuum bag', 7, 9, TRUE),
  ('12', '42', 'MOZZARELLA', 'Client Brand A', 'Block', 40, 'Vacuum bag', 8, 16, TRUE),
  ('12', '99', 'MOZZARELLA', 'Demo Dairy', 'Trimmings', 30, 'Polyethylene', NULL, NULL, TRUE),
  ('13', '03', 'PALMITO', 'Client Brand B', 'Ball 300 g', 50, 'Shrink wrap', NULL, NULL, TRUE),
  ('13', '05', 'PALMITO', 'Client Brand B', 'Ball 500 g', 50, 'Shrink wrap', NULL, NULL, TRUE),
  ('14', '21', 'SMOKED', 'Demo Dairy', 'Block intermediate product', 45, 'NA', NULL, NULL, TRUE),
  ('14', '25', 'SMOKED', 'Demo Dairy', 'Portioned 250 g', 40, 'Vacuum bag', 6, 8, TRUE),
  ('14', '50', 'SMOKED', 'Demo Dairy', 'Portioned 500 g', 40, 'Vacuum bag', 7, 9, TRUE),
  ('14', '99', 'SMOKED', 'Demo Dairy', 'Trimmings', 30, 'Polyethylene', NULL, NULL, TRUE),
  ('15', '30', 'CREAMY', 'Demo Dairy', 'Portioned 300 g', 30, 'Vacuum bag', 6, 8, TRUE),
  ('15', '50', 'CREAMY', 'Demo Dairy', 'Portioned 500 g', 30, 'Vacuum bag', 7, 9, TRUE),
  ('15', '42', 'CREAMY', 'Client Brand A', 'Block', 40, 'Vacuum bag', 8, 16, TRUE),
  ('15', '99', 'CREAMY', 'Demo Dairy', 'Trimmings', 30, 'Polyethylene', NULL, NULL, TRUE),
  ('16', '03', 'SOUR CREAM', 'Client Brand B', 'Bag 300 g', 45, 'Polyethylene', NULL, NULL, TRUE),
  ('16', '05', 'SOUR CREAM', 'Client Brand B', 'Bag 500 g', 45, 'Polyethylene', NULL, NULL, TRUE),
  ('17', '12', 'YELLOW', 'Demo Dairy', '12 units', NULL, 'Polypropylene', 5, 7, TRUE),
  ('17', '71', 'YELLOW', 'Demo Dairy', '1 kg', NULL, 'Polypropylene', NULL, NULL, TRUE),
  ('18', '15', 'CURD', 'Demo Dairy', 'Unit 150 g', 15, 'Vacuum bag', 6, 8, TRUE),
  ('18', '30', 'CURD', 'Demo Dairy', 'Unit 300 g', 15, 'Vacuum bag', 6, 8, TRUE),
  ('19', '03', 'BAKERY BLEND', 'Demo Dairy', '300 g - sample', 60, 'Vacuum bag', 7, 9, TRUE),
  ('19', '71', 'BAKERY BLEND', 'Demo Dairy', '1 kg', 60, 'Polyethylene', 8, 12, TRUE),
  ('19', '72', 'BAKERY BLEND', 'Demo Dairy', '2 kg', 60, 'Polyethylene', 10, 16, TRUE),
  ('20', '21', 'CHONTALEÑO', 'Demo Dairy', 'Block', 60, 'Vacuum bag', 8, 16, TRUE),
  ('20', '03', 'CHONTALEÑO', 'Demo Dairy', 'Grated 300 g', 60, 'Vacuum bag', 7, 9, TRUE),
  ('20', '20', 'CHONTALEÑO', 'Demo Dairy', 'Grated 2 kg', 60, 'Polyethylene', 10, 16, TRUE),
  ('21', '02', 'CHEDDAR SAUCE', 'Demo Dairy', '200 g', 60, 'Vacuum bag', 5, 8, TRUE),
  ('22', '03', 'PIZZA BLEND', 'Demo Dairy', 'Grated 300 g - sample', 40, 'Vacuum bag', 7, 9, TRUE),
  ('22', '10', 'PIZZA BLEND', 'Demo Dairy', 'Grated 1 kg', 40, 'Vacuum bag', 9, 13, TRUE),
  ('22', '20', 'PIZZA BLEND', 'Demo Dairy', 'Grated 2 kg', 40, 'Polyethylene', 10, 16, TRUE),
  ('23', '41', 'CREAM CHEESE', 'Client Brand B', '1 kg', 45, 'Polyethylene', NULL, NULL, TRUE),
  ('24', '21', 'BAGACES', 'Demo Dairy', 'Block', 60, 'NA', NULL, NULL, TRUE),
  ('24', '71', 'BAGACES', 'Demo Dairy', 'Ground 1 kg', 60, 'Polyethylene', 7, 11, TRUE),
  ('25', '21', 'BAKERY CHEESE', 'Demo Dairy', 'Block intermediate product', 150, 'NA', NULL, NULL, TRUE),
  ('26', '21', 'FRESH SOFT CHEESE', 'Demo Dairy', 'Block', 20, 'Polyethylene', NULL, NULL, TRUE),
  ('26', '25', 'FRESH SOFT CHEESE', 'Demo Dairy', 'Portioned 250 g', 20, 'Vacuum bag', 6, 8, TRUE),
  ('26', '50', 'FRESH SOFT CHEESE', 'Demo Dairy', 'Portioned 500 g', 20, 'Vacuum bag', 6, 8, TRUE),
  ('26', '55', 'FRESH SOFT CHEESE', 'Selecta', 'Portioned 500 g', 20, 'Vacuum bag', 6, 8, TRUE),
  ('26', '71', 'FRESH SOFT CHEESE', 'Demo Dairy', 'Portioned 1 kg', 20, 'Vacuum bag', 8, 10, TRUE),
  ('26', '42', 'FRESH SOFT CHEESE', 'Client Brand A', 'Block', 20, 'Polyethylene', NULL, NULL, TRUE),
  ('26', '36', 'FRESH SOFT CHEESE', 'Client Brand B', 'Bar', 22, 'Vacuum bag', NULL, NULL, TRUE),
  ('26', '99', 'FRESH SOFT CHEESE', 'Demo Dairy', 'Trimmings', 20, 'Polyethylene', NULL, NULL, TRUE),
  ('27', '71', 'SOUR CREAM BLEND', 'Demo Dairy', 'Grated 1 kg', 40, 'Vacuum bag', 9, 13, TRUE),
  ('28', '21', 'FRESH SOFT MELTING CHEESE', 'Demo Dairy', 'Block', 25, 'Polyethylene', NULL, NULL, TRUE),
  ('28', '30', 'FRESH SOFT MELTING CHEESE', 'Demo Dairy', 'Portioned 300 g', 20, 'Vacuum bag', 6, 8, TRUE),
  ('28', '50', 'FRESH SOFT MELTING CHEESE', 'Demo Dairy', 'Portioned 500 g', 20, 'Vacuum bag', 6, 8, TRUE),
  ('28', '99', 'FRESH SOFT MELTING CHEESE', 'Demo Dairy', 'Trimmings', 25, 'Polyethylene', NULL, NULL, TRUE),
  ('29', '21', 'PIZZA CHEESE', 'Demo Dairy', 'Block', 40, 'Vacuum bag', 8, 16, TRUE),
  ('29', '03', 'PIZZA CHEESE', 'Demo Dairy', 'Grated 300 g', 40, 'Vacuum bag', 7, 9, TRUE),
  ('29', '10', 'PIZZA CHEESE', 'Demo Dairy', 'Grated 1 kg', 40, 'Vacuum bag', 9, 13, TRUE),
  ('29', '42', 'PIZZA CHEESE', 'Client Brand A', 'Block', 40, 'Vacuum bag', 8, 16, TRUE),
  ('29', '99', 'PIZZA CHEESE', 'Demo Dairy', 'Trimmings', 30, 'Polyethylene', NULL, NULL, TRUE),
  ('30', '21', 'REWORK', 'Demo Dairy', 'NA', NULL, 'Polyethylene (rework label)', NULL, NULL, TRUE),
  ('31', '21', 'MOZZARELLA ANALOG', 'Demo Dairy', 'Block', 150, 'NA', NULL, NULL, TRUE),
  ('32', '20', 'PIZZA TOPPING', 'Demo Dairy', 'Grated 2 kg', 40, 'Polyethylene', 10, 16, TRUE),
  ('33', '21', 'DEHYDRATED SMOKED', 'Demo Dairy', 'Block', 60, 'NA', NULL, NULL, TRUE),
  ('33', '72', 'DEHYDRATED SMOKED', 'Demo Dairy', 'Grated 2 kg', 60, 'Polyethylene', 12, 18, TRUE),
  ('33', '75', 'DEHYDRATED SMOKED', 'Demo Dairy', 'Grated 5 kg', 60, 'Polyethylene', 14, 20, TRUE),
  ('40', '38', 'BUTTER', 'Client Brand B', 'Bar', 60, 'Vacuum bag', NULL, NULL, TRUE),
  ('41', '01', 'STRAWBERRY YOGURT 1 LT', 'Client Brand B', 'Liquid - 1L', NULL, 'Polyethylene bottle', NULL, NULL, TRUE),
  ('42', '20', 'DULCE DE LECHE', 'Client Brand B', '200 g', 80, 'Vacuum bag', 7, 9, TRUE),
  ('42', '75', 'DULCE DE LECHE', 'Client Brand B', 'Bucket 5 kg', 80, 'NA', NULL, NULL, TRUE)
ON CONFLICT (cod_producto, cod_variante) DO UPDATE SET
  producto = EXCLUDED.producto, marca = EXCLUDED.marca, presentacion = EXCLUDED.presentacion,
  vencimiento_dias = EXCLUDED.vencimiento_dias, empaque = EXCLUDED.empaque,
  empaque_ancho = EXCLUDED.empaque_ancho, empaque_largo = EXCLUDED.empaque_largo;

-- ---------- Production areas and types ----------
-- Buttons on the Production tab. Portioning uses the F-FRA sheet; Mozzarella and Packaging share F-EMP.
-- "Production" groups Pasteurization, Classic Analog, Mozzarella Analog and Bakery cheese (sheets to be digitized).
CREATE TABLE IF NOT EXISTS tipos_produccion (
    id             SERIAL PRIMARY KEY,
    etiqueta       VARCHAR(50) NOT NULL UNIQUE,
    proceso_codigo VARCHAR(20),                                  -- process (F-xxx) its lots belong to
    orden          INTEGER NOT NULL DEFAULT 0,
    formulario     VARCHAR(20),                                  -- digitized sheet; NULL = not digitized yet
    area           VARCHAR(50) REFERENCES tipos_produccion(etiqueta)   -- NULL = main button
);
ALTER TABLE tipos_produccion ALTER COLUMN proceso_codigo DROP NOT NULL;
ALTER TABLE tipos_produccion ADD COLUMN IF NOT EXISTS formulario VARCHAR(20);
ALTER TABLE tipos_produccion ADD COLUMN IF NOT EXISTS area VARCHAR(50) REFERENCES tipos_produccion(etiqueta);

INSERT INTO tipos_produccion (etiqueta, proceso_codigo, orden, formulario) VALUES
  ('Portioning',  'F-FRA', 1, 'F-FRA'),
  ('Mozzarella',   'F-ANA', 2, 'F-EMP'),
  ('Dehydrated', 'F-DES', 3, NULL),
  ('Packaging',      'F-EMP', 4, 'F-EMP')
ON CONFLICT (etiqueta) DO NOTHING;
UPDATE tipos_produccion SET formulario = 'F-FRA' WHERE etiqueta = 'Portioning' AND formulario IS NULL;
UPDATE tipos_produccion SET formulario = 'F-EMP' WHERE etiqueta IN ('Mozzarella', 'Packaging') AND formulario IS NULL;
INSERT INTO tipos_produccion (etiqueta, proceso_codigo, orden, area) VALUES
  ('Production',        NULL,       5, NULL),
  ('Smoked',           'F-AHU', 6, NULL),
  ('Pasteurization',    NULL,       1, 'Production'),
  ('Classic Analog',     'F-ANA', 2, 'Production'),
  ('Mozzarella Analog','F-ANA', 3, 'Production'),
  ('Bakery cheese',          'F-PAN', 4, 'Production')
ON CONFLICT (etiqueta) DO NOTHING;


-- Digitized sheets per area (each type points to the paper sheet it uses)
--   Classic Analog and Mozzarella Analog share F-ANA; Dehydrated has Input (F-DES-E) and Output (F-DES-S).
INSERT INTO tipos_produccion (etiqueta, proceso_codigo, orden, area, formulario) VALUES
  ('Dehydration input', 'F-DES-E', 1, 'Dehydrated', 'F-DES-E'),
  ('Dehydration output', 'F-DES-S', 2, 'Dehydrated', 'F-DES-S')
ON CONFLICT (etiqueta) DO NOTHING;
UPDATE tipos_produccion SET formulario = 'F-ANA' WHERE etiqueta IN ('Classic Analog', 'Mozzarella Analog');
UPDATE tipos_produccion SET formulario = 'F-PAN' WHERE etiqueta = 'Bakery cheese';
UPDATE tipos_produccion SET formulario = 'F-AHU' WHERE etiqueta = 'Smoked';
UPDATE tipos_produccion SET formulario = NULL, proceso_codigo = NULL WHERE etiqueta = 'Dehydrated';

-- ---------- Allowed products per type ----------
-- Editable: INSERT / DELETE on this table changes what the operator sees for each type.
-- The first block fills it the first time (if it already has rows it is left alone); the second applies the
-- plant's adjustments and can be repeated.
CREATE TABLE IF NOT EXISTS tipo_produccion_catalogo (
    tipo_etiqueta VARCHAR(50) NOT NULL REFERENCES tipos_produccion(etiqueta) ON DELETE CASCADE,
    catalogo_id   INTEGER NOT NULL REFERENCES catalogo_codificacion(id) ON DELETE CASCADE,
    PRIMARY KEY (tipo_etiqueta, catalogo_id)
);

INSERT INTO tipo_produccion_catalogo (tipo_etiqueta, catalogo_id)
SELECT t.etiqueta, c.id
FROM tipos_produccion t
JOIN catalogo_codificacion c ON (
       -- Portioning: only the "Portioned ..." pack sizes (no yogurt, no blends, no grated)
       (t.etiqueta = 'Portioning' AND c.presentacion ILIKE 'Portioned%')
       -- Mozzarella: mozzarella / pizza family, no portioned or trimmings
    OR (t.etiqueta = 'Mozzarella'
        AND c.producto IN ('MOZZARELLA ANALOG', 'MOZZARELLA', 'PIZZA CHEESE', 'PIZZA BLEND',
                           'PIZZA BLEND RETAIL', 'PIZZA TOPPING')
        AND c.presentacion NOT ILIKE 'Portioned%' AND c.presentacion NOT ILIKE 'Trimmings%')
       -- Dehydrated: dehydrated products
    OR (t.etiqueta = 'Dehydrated' AND c.producto ILIKE '%DEHYDRATED%')
       -- Cheese packaging and processing: cheeses and cheese blends (no yogurt, dulce de leche, etc.)
    OR (t.etiqueta = 'Packaging'
        AND c.producto NOT IN ('MOZZARELLA ANALOG', 'MOZZARELLA', 'PIZZA CHEESE', 'PIZZA BLEND',
                               'PIZZA BLEND RETAIL', 'PIZZA TOPPING', 'REWORK', 'BUTTER',
                               'SOUR CREAM', 'PALMITO', 'CANDIED FRUIT', 'CHEDDAR SAUCE')
        AND c.producto NOT ILIKE '%YOGURT%' AND c.producto NOT ILIKE 'DULCE DE LECHE%'
        AND c.producto NOT ILIKE '%DEHYDRATED%'
        AND c.presentacion NOT ILIKE 'Portioned%' AND c.presentacion NOT ILIKE 'Trimmings%')
)
WHERE NOT EXISTS (SELECT 1 FROM tipo_produccion_catalogo);

-- Plant adjustments: Chontaleño goes in Mozzarella; Pizza cheese is not portioned; Mozzarella analog is
-- raw material (not product); Cream cheese is brought by a supplier; Curd, Creamy, Yellow and Smoked are portioned.
DELETE FROM tipo_produccion_catalogo t USING catalogo_codificacion c
 WHERE c.id = t.catalogo_id
   AND ( (t.tipo_etiqueta = 'Portioning' AND c.producto IN ('PIZZA CHEESE', 'CHONTALEÑO'))
      OR (t.tipo_etiqueta = 'Packaging'     AND c.producto IN ('CHONTALEÑO', 'CREAM CHEESE', 'CURD'))
      OR (t.tipo_etiqueta = 'Mozzarella'  AND c.producto IN ('MOZZARELLA ANALOG', 'PIZZA TOPPING')) );

INSERT INTO tipo_produccion_catalogo (tipo_etiqueta, catalogo_id)
SELECT 'Portioning', c.id FROM catalogo_codificacion c
 WHERE c.producto IN ('CURD', 'CREAMY', 'YELLOW', 'SMOKED') AND c.presentacion NOT ILIKE 'Trimmings%'
ON CONFLICT DO NOTHING;

INSERT INTO tipo_produccion_catalogo (tipo_etiqueta, catalogo_id)
SELECT 'Mozzarella', c.id FROM catalogo_codificacion c
 WHERE c.producto = 'CHONTALEÑO' AND c.presentacion NOT ILIKE 'Portioned%' AND c.presentacion NOT ILIKE 'Trimmings%'
ON CONFLICT DO NOTHING;

-- Products for the new sheets: Dehydration input (dehydrated product lot), Smoked,
-- Bakery cheese and Mozzarella Analog. "Classic Analog" does not have a product in the coding catalog yet: it is added
-- with an INSERT into tipo_produccion_catalogo once it has its code.
DELETE FROM tipo_produccion_catalogo WHERE tipo_etiqueta = 'Dehydrated';
INSERT INTO tipo_produccion_catalogo (tipo_etiqueta, catalogo_id)
SELECT t.etiqueta, c.id
FROM tipos_produccion t
JOIN catalogo_codificacion c ON (
       (t.etiqueta = 'Dehydration input' AND c.producto = 'DEHYDRATED SMOKED')
    OR (t.etiqueta = 'Smoked'            AND c.producto = 'SMOKED'            AND c.presentacion ILIKE 'Block%')
    OR (t.etiqueta = 'Bakery cheese'           AND c.producto = 'BAKERY CHEESE'           AND c.presentacion ILIKE 'Block%')
    OR (t.etiqueta = 'Mozzarella Analog' AND c.producto = 'MOZZARELLA ANALOG' AND c.presentacion ILIKE 'Block%'))
ON CONFLICT DO NOTHING;

-- ---------- Digital forms (one record = one product / one lot) ----------
-- One record = one digitized form (one product, one lot)
CREATE TABLE IF NOT EXISTS registros_produccion (
    id                 SERIAL PRIMARY KEY,
    lote_id            INTEGER NOT NULL UNIQUE REFERENCES lotes_produccion(id) ON DELETE CASCADE,
    formulario         VARCHAR(20) NOT NULL,                -- paper sheet: F-FRA, F-EMP, F-ANA, F-PAN, F-AHU, F-DES-E, F-DES-S
    tipo_produccion    VARCHAR(50),                        -- Fraccionado, Mozzarella, Empaque...
    fecha_elaboracion  DATE NOT NULL,
    revisado_por       VARCHAR(100),
    proceso            JSONB NOT NULL DEFAULT '{}',        -- kettle, times, temperature, molds, bin...
    equipo             JSONB NOT NULL DEFAULT '{}',        -- balanza, selladora, molino...
    responsables       JSONB NOT NULL DEFAULT '{}',        -- fraccionado, empaque, colaboradores...
    hora_inicio        TIME,
    hora_final         TIME,
    observaciones      TEXT,
    unidades_total     INTEGER,
    kg_por_unidad      NUMERIC(10,4),                      -- derived from the pack size (500 g = 0.5)
    mp_total_kg        NUMERIC(12,3),
    recortes_total_kg  NUMERIC(12,3),
    pt_total_kg        NUMERIC(12,3),
    sobrante_kg        NUMERIC(12,3),
    merma_kg           NUMERIC(12,3),
    merma_pct          NUMERIC(7,3),
    fecha_registro     TIMESTAMP NOT NULL DEFAULT NOW()
);

-- The repeated rows of the form (raw material, trimmings, finished product, packaging...)
CREATE TABLE IF NOT EXISTS registro_prod_lineas (
    id                  SERIAL PRIMARY KEY,
    registro_id         INTEGER NOT NULL REFERENCES registros_produccion(id) ON DELETE CASCADE,
    seccion             VARCHAR(30) NOT NULL
                        CHECK (seccion IN ('materia_prima', 'recorte', 'aditivo', 'producto_terminado', 'material_empaque')),
    tipo                VARCHAR(60),                       -- raw material name, material type, additive
    lote                VARCHAR(50),
    dimensiones         VARCHAR(30),
    cantidad_kg         NUMERIC(12,3),
    detalle             VARCHAR(100),                      -- cheese supplier, etc.
    unidades            INTEGER,                           -- used / of the finished product
    unidades_desechadas INTEGER,
    orden               INTEGER NOT NULL DEFAULT 0
);
ALTER TABLE registros_produccion ADD COLUMN IF NOT EXISTS tipo_produccion VARCHAR(50);
ALTER TABLE registros_produccion ADD COLUMN IF NOT EXISTS proceso JSONB NOT NULL DEFAULT '{}';
ALTER TABLE registro_prod_lineas ADD COLUMN IF NOT EXISTS detalle VARCHAR(100);
ALTER TABLE registros_produccion DROP COLUMN IF EXISTS orden_sap;      -- the company does not use an SAP order code
-- Digitized sheets (the list grows every time a new sheet is added)
ALTER TABLE registros_produccion DROP CONSTRAINT IF EXISTS registros_produccion_formulario_check;
ALTER TABLE registros_produccion ADD CONSTRAINT registros_produccion_formulario_check
  CHECK (formulario IN ('F-FRA', 'F-EMP', 'F-ANA', 'F-PAN', 'F-AHU', 'F-DES-E', 'F-DES-S'));

CREATE INDEX IF NOT EXISTS idx_registros_prod_fecha  ON registros_produccion (fecha_elaboracion);
CREATE INDEX IF NOT EXISTS idx_registro_lineas_reg   ON registro_prod_lineas (registro_id);
CREATE INDEX IF NOT EXISTS idx_registro_lineas_lote  ON registro_prod_lineas (lote);

-- Flat view for Power BI: mass balance per lot (raw material, product, trimmings, loss)
CREATE OR REPLACE VIEW vista_produccion_balance AS
SELECT r.id AS registro_id, l.codigo_lote, r.formulario, r.fecha_elaboracion,
       c.producto, c.marca, c.presentacion, r.unidades_total,
       r.mp_total_kg, r.pt_total_kg, r.recortes_total_kg, r.sobrante_kg, r.merma_kg, r.merma_pct,
       r.hora_inicio, r.hora_final, r.revisado_por
FROM registros_produccion r
JOIN lotes_produccion l ON l.id = r.lote_id
LEFT JOIN catalogo_codificacion c ON c.id = l.catalogo_id;

-- Process variables (measurements per lot) for Power BI
CREATE OR REPLACE VIEW vista_mediciones_detalle AS
SELECT m.id AS medicion_id, m.fecha_medicion, l.id AS lote_id, l.codigo_lote, l.lote_materia_prima,
       l.estado::text AS estado_lote, p.codigo AS proceso_codigo, p.nombre AS proceso,
       v.id AS variable_id, v.nombre AS variable, v.categoria::text AS categoria, v.unidad,
       v.valor_min, v.valor_max, m.valor_numerico AS valor, m.dentro_rango,
       o.nombre AS operario, pr.nombre AS proveedor
FROM mediciones m
JOIN lotes_produccion l  ON l.id = m.lote_id
JOIN variables_control v ON v.id = m.variable_id
JOIN procesos p          ON p.id = l.proceso_id
JOIN operarios o         ON o.id = l.operario_id
LEFT JOIN proveedores pr ON pr.id = l.proveedor_id;

GRANT SELECT, INSERT, UPDATE ON catalogo_codificacion, tipos_produccion, registros_produccion, registro_prod_lineas TO traza_app;
GRANT SELECT, INSERT, DELETE ON tipo_produccion_catalogo TO traza_app;
GRANT INSERT, UPDATE ON lotes_produccion TO traza_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO traza_app;
GRANT SELECT ON vista_produccion_balance, vista_mediciones_detalle TO traza_app;

