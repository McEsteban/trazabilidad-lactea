-- ============================================================
-- Trazabilidad Láctea · Script 05 · PRODUCCIÓN
--   Catálogo de productos catálogo de codificación (con empaque), lote automático, áreas y tipos de producción,
--   productos permitidos por tipo y formularios digitales F-FRA / F-EMP.
--
-- Se puede correr varias veces sin perder datos. Conectado a la base "trazabilidad" como postgres,
-- DESPUÉS del 04.
-- ============================================================

-- Formato del lote:
--   [cód. producto 2][cód. marca/presentación 2][año 2][día juliano 3][consecutivo del día 1]
--   Ej.: 2650262831 = 26 (Fresco y blando) · 50 (500 g) · 26 (2026) · 283 (10 de octubre) · 1
-- Catálogo de EJEMPLO: productos, marcas, vencimientos y empaques son ficticios.
CREATE TABLE IF NOT EXISTS catalogo_codificacion (
    id               SERIAL PRIMARY KEY,
    cod_producto     CHAR(2) NOT NULL,
    cod_variante     CHAR(2) NOT NULL,
    producto         VARCHAR(150) NOT NULL,
    marca            VARCHAR(100) NOT NULL,
    presentacion     VARCHAR(100) NOT NULL,
    vencimiento_dias INTEGER,
    empaque          VARCHAR(100),                     -- tipo de bolsa o empaque
    empaque_ancho    INTEGER,                          -- dimensiones de la bolsa
    empaque_largo    INTEGER,
    activo           BOOLEAN NOT NULL DEFAULT TRUE,
    UNIQUE (cod_producto, cod_variante)
);
ALTER TABLE catalogo_codificacion ADD COLUMN IF NOT EXISTS empaque_ancho INTEGER;
ALTER TABLE catalogo_codificacion ADD COLUMN IF NOT EXISTS empaque_largo INTEGER;

-- Cada lote de producción guarda de qué producto del catálogo es y cuándo vence
ALTER TABLE lotes_produccion ADD COLUMN IF NOT EXISTS catalogo_id INTEGER REFERENCES catalogo_codificacion(id);
ALTER TABLE lotes_produccion ADD COLUMN IF NOT EXISTS fecha_vencimiento DATE;

INSERT INTO catalogo_codificacion
  (cod_producto, cod_variante, producto, marca, presentacion, vencimiento_dias, empaque, empaque_ancho, empaque_largo, activo) VALUES
  ('10', '21', 'SEMIDURO', 'Lácteos Demo', 'Block', 35, 'Para vacío', NULL, NULL, TRUE),
  ('10', '30', 'SEMIDURO', 'Lácteos Demo', 'Fraccionado 300 g', 35, 'Para vacío', 6, 8, TRUE),
  ('10', '50', 'SEMIDURO', 'Lácteos Demo', 'Fraccionado 500 g', 35, 'Para vacío', 6, 8, TRUE),
  ('10', '55', 'SEMIDURO', 'Selecta', 'Fraccionado 500 g', 35, 'Para vacío', 6, 8, TRUE),
  ('10', '71', 'SEMIDURO', 'Lácteos Demo', 'Fraccionado 1 kg', 35, 'Para vacío', 8, 10, TRUE),
  ('10', '03', 'SEMIDURO', 'Lácteos Demo', 'Rallado 300 g', 60, 'Para vacío', 7, 9, TRUE),
  ('10', '10', 'SEMIDURO', 'Lácteos Demo', 'Rallado 1 kg', 60, 'Polietileno', 8, 12, TRUE),
  ('10', '42', 'SEMIDURO', 'Marca Cliente A', 'Block', 35, 'Polietileno', NULL, NULL, TRUE),
  ('10', '99', 'SEMIDURO', 'Lácteos Demo', 'Recortes', 30, 'Polietileno', NULL, NULL, TRUE),
  ('11', '50', 'TURRIALBA', 'Marca Cliente B', 'Fraccionado 500 g', 25, 'Para vacío', 6, 8, TRUE),
  ('11', '99', 'TURRIALBA', 'Lácteos Demo', 'Recortes', 20, 'Polietileno', NULL, NULL, TRUE),
  ('12', '21', 'MOZZARELLA', 'Lácteos Demo', 'Block', 40, 'Para vacío', 8, 16, TRUE),
  ('12', '03', 'MOZZARELLA', 'Lácteos Demo', 'Rallado 300 g', 40, 'Para vacío', 7, 9, TRUE),
  ('12', '10', 'MOZZARELLA', 'Lácteos Demo', 'Rallado 1 kg', 40, 'Para vacío', 9, 13, TRUE),
  ('12', '20', 'MOZZARELLA', 'Lácteos Demo', 'Rallado 2 kg', 40, 'Polietileno', 10, 16, TRUE),
  ('12', '30', 'MOZZARELLA', 'Lácteos Demo', 'Fraccionado 300 g', 40, 'Para vacío', 6, 8, TRUE),
  ('12', '50', 'MOZZARELLA', 'Lácteos Demo', 'Fraccionado 500 g', 40, 'Para vacío', 7, 9, TRUE),
  ('12', '55', 'MOZZARELLA', 'Selecta', 'Fraccionado 500 g', 40, 'Para vacío', 7, 9, TRUE),
  ('12', '42', 'MOZZARELLA', 'Marca Cliente A', 'Block', 40, 'Para vacío', 8, 16, TRUE),
  ('12', '99', 'MOZZARELLA', 'Lácteos Demo', 'Recortes', 30, 'Polietileno', NULL, NULL, TRUE),
  ('13', '03', 'PALMITO', 'Marca Cliente B', 'Bola 300 g', 50, 'Termoencogible', NULL, NULL, TRUE),
  ('13', '05', 'PALMITO', 'Marca Cliente B', 'Bola 500 g', 50, 'Termoencogible', NULL, NULL, TRUE),
  ('14', '21', 'AHUMADO', 'Lácteos Demo', 'Block producto intermedio', 45, 'NA', NULL, NULL, TRUE),
  ('14', '25', 'AHUMADO', 'Lácteos Demo', 'Fraccionado 250 g', 40, 'Para vacío', 6, 8, TRUE),
  ('14', '50', 'AHUMADO', 'Lácteos Demo', 'Fraccionado 500 g', 40, 'Para vacío', 7, 9, TRUE),
  ('14', '99', 'AHUMADO', 'Lácteos Demo', 'Recortes', 30, 'Polietileno', NULL, NULL, TRUE),
  ('15', '30', 'CREMOSO', 'Lácteos Demo', 'Fraccionado 300 g', 30, 'Para vacío', 6, 8, TRUE),
  ('15', '50', 'CREMOSO', 'Lácteos Demo', 'Fraccionado 500 g', 30, 'Para vacío', 7, 9, TRUE),
  ('15', '42', 'CREMOSO', 'Marca Cliente A', 'Block', 40, 'Para vacío', 8, 16, TRUE),
  ('15', '99', 'CREMOSO', 'Lácteos Demo', 'Recortes', 30, 'Polietileno', NULL, NULL, TRUE),
  ('16', '03', 'NATILLA', 'Marca Cliente B', 'Bolsa 300 g', 45, 'Polietileno', NULL, NULL, TRUE),
  ('16', '05', 'NATILLA', 'Marca Cliente B', 'Bolsa 500 g', 45, 'Polietileno', NULL, NULL, TRUE),
  ('17', '12', 'AMARILLO', 'Lácteos Demo', '12 unidades', NULL, 'Polipropileno', 5, 7, TRUE),
  ('17', '71', 'AMARILLO', 'Lácteos Demo', '1 kg', NULL, 'Polipropileno', NULL, NULL, TRUE),
  ('18', '15', 'CUAJADA', 'Lácteos Demo', 'Unidad 150 g', 15, 'Para vacío', 6, 8, TRUE),
  ('18', '30', 'CUAJADA', 'Lácteos Demo', 'Unidad 300 g', 15, 'Para vacío', 6, 8, TRUE),
  ('19', '03', 'MEZCLA PANADERA', 'Lácteos Demo', '300 g - muestra', 60, 'Para vacío', 7, 9, TRUE),
  ('19', '71', 'MEZCLA PANADERA', 'Lácteos Demo', '1 kg', 60, 'Polietileno', 8, 12, TRUE),
  ('19', '72', 'MEZCLA PANADERA', 'Lácteos Demo', '2 kg', 60, 'Polietileno', 10, 16, TRUE),
  ('20', '21', 'CHONTALEÑO', 'Lácteos Demo', 'Block', 60, 'Para vacío', 8, 16, TRUE),
  ('20', '03', 'CHONTALEÑO', 'Lácteos Demo', 'Rallado 300 g', 60, 'Para vacío', 7, 9, TRUE),
  ('20', '20', 'CHONTALEÑO', 'Lácteos Demo', 'Rallado 2 kg', 60, 'Polietileno', 10, 16, TRUE),
  ('21', '02', 'SALSA CHEDDAR', 'Lácteos Demo', '200 g', 60, 'Para vacío', 5, 8, TRUE),
  ('22', '03', 'MEZCLA PIZZERA', 'Lácteos Demo', 'Rallado 300 g - muestra', 40, 'Para vacío', 7, 9, TRUE),
  ('22', '10', 'MEZCLA PIZZERA', 'Lácteos Demo', 'Rallado 1 kg', 40, 'Para vacío', 9, 13, TRUE),
  ('22', '20', 'MEZCLA PIZZERA', 'Lácteos Demo', 'Rallado 2 kg', 40, 'Polietileno', 10, 16, TRUE),
  ('23', '41', 'QUESO CREMA', 'Marca Cliente B', '1 kg', 45, 'Polietileno', NULL, NULL, TRUE),
  ('24', '21', 'BAGACES', 'Lácteos Demo', 'Block', 60, 'NA', NULL, NULL, TRUE),
  ('24', '71', 'BAGACES', 'Lácteos Demo', 'Molido 1 kg', 60, 'Polietileno', 7, 11, TRUE),
  ('25', '21', 'PANADERO', 'Lácteos Demo', 'Block producto intermedio', 150, 'NA', NULL, NULL, TRUE),
  ('26', '21', 'QUESO FRESCO Y BLANDO', 'Lácteos Demo', 'Block', 20, 'Polietileno', NULL, NULL, TRUE),
  ('26', '25', 'QUESO FRESCO Y BLANDO', 'Lácteos Demo', 'Fraccionado 250 g', 20, 'Para vacío', 6, 8, TRUE),
  ('26', '50', 'QUESO FRESCO Y BLANDO', 'Lácteos Demo', 'Fraccionado 500 g', 20, 'Para vacío', 6, 8, TRUE),
  ('26', '55', 'QUESO FRESCO Y BLANDO', 'Selecta', 'Fraccionado 500 g', 20, 'Para vacío', 6, 8, TRUE),
  ('26', '71', 'QUESO FRESCO Y BLANDO', 'Lácteos Demo', 'Fraccionado 1 kg', 20, 'Para vacío', 8, 10, TRUE),
  ('26', '42', 'QUESO FRESCO Y BLANDO', 'Marca Cliente A', 'Block', 20, 'Polietileno', NULL, NULL, TRUE),
  ('26', '36', 'QUESO FRESCO Y BLANDO', 'Marca Cliente B', 'Barra', 22, 'Para vacío', NULL, NULL, TRUE),
  ('26', '99', 'QUESO FRESCO Y BLANDO', 'Lácteos Demo', 'Recortes', 20, 'Polietileno', NULL, NULL, TRUE),
  ('27', '71', 'MEZCLA NATILLERA', 'Lácteos Demo', 'Rallado 1 kg', 40, 'Para vacío', 9, 13, TRUE),
  ('28', '21', 'FRESCO Y BLANDO PARA FUNDIR', 'Lácteos Demo', 'Block', 25, 'Polietileno', NULL, NULL, TRUE),
  ('28', '30', 'FRESCO Y BLANDO PARA FUNDIR', 'Lácteos Demo', 'Fraccionado 300 g', 20, 'Para vacío', 6, 8, TRUE),
  ('28', '50', 'FRESCO Y BLANDO PARA FUNDIR', 'Lácteos Demo', 'Fraccionado 500 g', 20, 'Para vacío', 6, 8, TRUE),
  ('28', '99', 'FRESCO Y BLANDO PARA FUNDIR', 'Lácteos Demo', 'Recortes', 25, 'Polietileno', NULL, NULL, TRUE),
  ('29', '21', 'PIZZERO', 'Lácteos Demo', 'Block', 40, 'Para vacío', 8, 16, TRUE),
  ('29', '03', 'PIZZERO', 'Lácteos Demo', 'Rallado 300 g', 40, 'Para vacío', 7, 9, TRUE),
  ('29', '10', 'PIZZERO', 'Lácteos Demo', 'Rallado 1 kg', 40, 'Para vacío', 9, 13, TRUE),
  ('29', '42', 'PIZZERO', 'Marca Cliente A', 'Block', 40, 'Para vacío', 8, 16, TRUE),
  ('29', '99', 'PIZZERO', 'Lácteos Demo', 'Recortes', 30, 'Polietileno', NULL, NULL, TRUE),
  ('30', '21', 'REPROCESO', 'Lácteos Demo', 'NA', NULL, 'Polietileno (etiqueta de reproceso)', NULL, NULL, TRUE),
  ('31', '21', 'ANÁLOGO MOZZARELLA', 'Lácteos Demo', 'Block', 150, 'NA', NULL, NULL, TRUE),
  ('32', '20', 'ALIMENTO PARA PIZZA', 'Lácteos Demo', 'Rallado 2 kg', 40, 'Polietileno', 10, 16, TRUE),
  ('33', '21', 'AHUMADO DESHIDRATADO', 'Lácteos Demo', 'Block', 60, 'NA', NULL, NULL, TRUE),
  ('33', '72', 'AHUMADO DESHIDRATADO', 'Lácteos Demo', 'Rallado 2 kg', 60, 'Polietileno', 12, 18, TRUE),
  ('33', '75', 'AHUMADO DESHIDRATADO', 'Lácteos Demo', 'Rallado 5 kg', 60, 'Polietileno', 14, 20, TRUE),
  ('40', '38', 'MANTEQUILLA', 'Marca Cliente B', 'Barra', 60, 'Para vacío', NULL, NULL, TRUE),
  ('41', '01', 'YOGURT FRESA 1 LT', 'Marca Cliente B', 'Líquido - 1L', NULL, 'Botella de polietileno', NULL, NULL, TRUE),
  ('42', '20', 'DULCE DE LECHE', 'Marca Cliente B', '200 g', 80, 'Para vacío', 7, 9, TRUE),
  ('42', '75', 'DULCE DE LECHE', 'Marca Cliente B', 'Balde 5 kg', 80, 'NA', NULL, NULL, TRUE)
ON CONFLICT (cod_producto, cod_variante) DO UPDATE SET
  producto = EXCLUDED.producto, marca = EXCLUDED.marca, presentacion = EXCLUDED.presentacion,
  vencimiento_dias = EXCLUDED.vencimiento_dias, empaque = EXCLUDED.empaque,
  empaque_ancho = EXCLUDED.empaque_ancho, empaque_largo = EXCLUDED.empaque_largo;

-- ---------- Áreas y tipos de producción ----------
-- Botones de la pestaña Producción. Fraccionado usa la hoja F-FRA; Mozzarella y Empaque comparten F-EMP.
-- "Producción" agrupa Pasteurización, Análogo Clásico, Análogo Mozzarella y Panadero (hojas por digitalizar).
CREATE TABLE IF NOT EXISTS tipos_produccion (
    id             SERIAL PRIMARY KEY,
    etiqueta       VARCHAR(50) NOT NULL UNIQUE,
    proceso_codigo VARCHAR(20),                                  -- proceso (F-xxx) al que pertenecen sus lotes
    orden          INTEGER NOT NULL DEFAULT 0,
    formulario     VARCHAR(20),                                  -- hoja digitalizada; NULL = por digitalizar
    area           VARCHAR(50) REFERENCES tipos_produccion(etiqueta)   -- NULL = botón principal
);
ALTER TABLE tipos_produccion ALTER COLUMN proceso_codigo DROP NOT NULL;
ALTER TABLE tipos_produccion ADD COLUMN IF NOT EXISTS formulario VARCHAR(20);
ALTER TABLE tipos_produccion ADD COLUMN IF NOT EXISTS area VARCHAR(50) REFERENCES tipos_produccion(etiqueta);

INSERT INTO tipos_produccion (etiqueta, proceso_codigo, orden, formulario) VALUES
  ('Fraccionado',  'F-FRA', 1, 'F-FRA'),
  ('Mozzarella',   'F-ANA', 2, 'F-EMP'),
  ('Deshidratado', 'F-DES', 3, NULL),
  ('Empaque',      'F-EMP', 4, 'F-EMP')
ON CONFLICT (etiqueta) DO NOTHING;
UPDATE tipos_produccion SET formulario = 'F-FRA' WHERE etiqueta = 'Fraccionado' AND formulario IS NULL;
UPDATE tipos_produccion SET formulario = 'F-EMP' WHERE etiqueta IN ('Mozzarella', 'Empaque') AND formulario IS NULL;
INSERT INTO tipos_produccion (etiqueta, proceso_codigo, orden, area) VALUES
  ('Producción',        NULL,       5, NULL),
  ('Ahumado',           'F-AHU', 6, NULL),
  ('Pasteurización',    NULL,       1, 'Producción'),
  ('Análogo Clásico',     'F-ANA', 2, 'Producción'),
  ('Análogo Mozzarella','F-ANA', 3, 'Producción'),
  ('Panadero',          'F-PAN', 4, 'Producción')
ON CONFLICT (etiqueta) DO NOTHING;


-- Hojas digitalizadas por área (cada tipo apunta a la hoja en papel que usa)
--   Análogo Clásico y Análogo Mozzarella comparten F-ANA; Deshidratado tiene Entrada (F-DES-E) y Salida (F-DES-S).
INSERT INTO tipos_produccion (etiqueta, proceso_codigo, orden, area, formulario) VALUES
  ('Entrada a deshidratado', 'F-DES-E', 1, 'Deshidratado', 'F-DES-E'),
  ('Salida de deshidratado', 'F-DES-S', 2, 'Deshidratado', 'F-DES-S')
ON CONFLICT (etiqueta) DO NOTHING;
UPDATE tipos_produccion SET formulario = 'F-ANA' WHERE etiqueta IN ('Análogo Clásico', 'Análogo Mozzarella');
UPDATE tipos_produccion SET formulario = 'F-PAN' WHERE etiqueta = 'Panadero';
UPDATE tipos_produccion SET formulario = 'F-AHU' WHERE etiqueta = 'Ahumado';
UPDATE tipos_produccion SET formulario = NULL, proceso_codigo = NULL WHERE etiqueta = 'Deshidratado';

-- ---------- Productos permitidos por tipo ----------
-- Editable: INSERT / DELETE sobre esta tabla cambia lo que ve el operario en cada tipo.
-- El primer bloque la llena la primera vez (si ya tiene filas no se toca); el segundo aplica los
-- ajustes de la planta y se puede repetir.
CREATE TABLE IF NOT EXISTS tipo_produccion_catalogo (
    tipo_etiqueta VARCHAR(50) NOT NULL REFERENCES tipos_produccion(etiqueta) ON DELETE CASCADE,
    catalogo_id   INTEGER NOT NULL REFERENCES catalogo_codificacion(id) ON DELETE CASCADE,
    PRIMARY KEY (tipo_etiqueta, catalogo_id)
);

INSERT INTO tipo_produccion_catalogo (tipo_etiqueta, catalogo_id)
SELECT t.etiqueta, c.id
FROM tipos_produccion t
JOIN catalogo_codificacion c ON (
       -- Fraccionado: solo las presentaciones "Fraccionado ..." (no yogur, no mezclas, no rallados)
       (t.etiqueta = 'Fraccionado' AND c.presentacion ILIKE 'Fraccionado%')
       -- Mozzarella: familia mozzarella / pizza, sin fraccionados ni recortes
    OR (t.etiqueta = 'Mozzarella'
        AND c.producto IN ('ANÁLOGO MOZZARELLA', 'MOZZARELLA', 'PIZZERO', 'MEZCLA PIZZERA',
                           'MEZCLA PIZZERA RETAIL', 'ALIMENTO PARA PIZZA')
        AND c.presentacion NOT ILIKE 'Fraccionado%' AND c.presentacion NOT ILIKE 'Recortes%')
       -- Deshidratado: productos deshidratados
    OR (t.etiqueta = 'Deshidratado' AND c.producto ILIKE '%DESHIDRATADO%')
       -- Empaque y transformación de quesos: quesos y mezclas de queso (no yogur, dulce de leche, etc.)
    OR (t.etiqueta = 'Empaque'
        AND c.producto NOT IN ('ANÁLOGO MOZZARELLA', 'MOZZARELLA', 'PIZZERO', 'MEZCLA PIZZERA',
                               'MEZCLA PIZZERA RETAIL', 'ALIMENTO PARA PIZZA', 'REPROCESO', 'MANTEQUILLA',
                               'NATILLA', 'PALMITO', 'FRUTA CONFITADA', 'SALSA CHEDDAR')
        AND c.producto NOT ILIKE 'YOGURT%' AND c.producto NOT ILIKE 'DULCE DE LECHE%'
        AND c.producto NOT ILIKE '%DESHIDRATADO%'
        AND c.presentacion NOT ILIKE 'Fraccionado%' AND c.presentacion NOT ILIKE 'Recortes%')
)
WHERE NOT EXISTS (SELECT 1 FROM tipo_produccion_catalogo);

-- Ajustes de la planta: Chontaleño va en Mozzarella; Pizzero no se fracciona; Análogo mozzarella es
-- materia prima (no producto); Queso crema lo trae un proveedor; Cuajada, Cremoso, Amarillo y Ahumado se fraccionan.
DELETE FROM tipo_produccion_catalogo t USING catalogo_codificacion c
 WHERE c.id = t.catalogo_id
   AND ( (t.tipo_etiqueta = 'Fraccionado' AND c.producto IN ('PIZZERO', 'CHONTALEÑO'))
      OR (t.tipo_etiqueta = 'Empaque'     AND c.producto IN ('CHONTALEÑO', 'QUESO CREMA', 'CUAJADA'))
      OR (t.tipo_etiqueta = 'Mozzarella'  AND c.producto IN ('ANÁLOGO MOZZARELLA', 'ALIMENTO PARA PIZZA')) );

INSERT INTO tipo_produccion_catalogo (tipo_etiqueta, catalogo_id)
SELECT 'Fraccionado', c.id FROM catalogo_codificacion c
 WHERE c.producto IN ('CUAJADA', 'CREMOSO', 'AMARILLO', 'AHUMADO') AND c.presentacion NOT ILIKE 'Recortes%'
ON CONFLICT DO NOTHING;

INSERT INTO tipo_produccion_catalogo (tipo_etiqueta, catalogo_id)
SELECT 'Mozzarella', c.id FROM catalogo_codificacion c
 WHERE c.producto = 'CHONTALEÑO' AND c.presentacion NOT ILIKE 'Fraccionado%' AND c.presentacion NOT ILIKE 'Recortes%'
ON CONFLICT DO NOTHING;

-- Productos de las hojas nuevas: Entrada a deshidratado (lote del producto deshidratado), Ahumado,
-- Panadero y Análogo Mozzarella. "Análogo Clásico" todavía no tiene producto en catálogo de codificación: se agrega
-- con un INSERT en tipo_produccion_catalogo cuando tenga su código.
DELETE FROM tipo_produccion_catalogo WHERE tipo_etiqueta = 'Deshidratado';
INSERT INTO tipo_produccion_catalogo (tipo_etiqueta, catalogo_id)
SELECT t.etiqueta, c.id
FROM tipos_produccion t
JOIN catalogo_codificacion c ON (
       (t.etiqueta = 'Entrada a deshidratado' AND c.producto = 'AHUMADO DESHIDRATADO')
    OR (t.etiqueta = 'Ahumado'            AND c.producto = 'AHUMADO'            AND c.presentacion ILIKE 'Block%')
    OR (t.etiqueta = 'Panadero'           AND c.producto = 'PANADERO'           AND c.presentacion ILIKE 'Block%')
    OR (t.etiqueta = 'Análogo Mozzarella' AND c.producto = 'ANÁLOGO MOZZARELLA' AND c.presentacion ILIKE 'Block%'))
ON CONFLICT DO NOTHING;

-- ---------- Formularios digitales (un registro = un producto / un lote) ----------
-- Un registro = un formulario digitalizado (un producto, un lote)
CREATE TABLE IF NOT EXISTS registros_produccion (
    id                 SERIAL PRIMARY KEY,
    lote_id            INTEGER NOT NULL UNIQUE REFERENCES lotes_produccion(id) ON DELETE CASCADE,
    formulario         VARCHAR(20) NOT NULL,                -- hoja en papel: F-FRA, F-EMP, F-ANA, F-PAN, F-AHU, F-DES-E, F-DES-S
    tipo_produccion    VARCHAR(50),                        -- Fraccionado, Mozzarella, Empaque...
    fecha_elaboracion  DATE NOT NULL,
    revisado_por       VARCHAR(100),
    proceso            JSONB NOT NULL DEFAULT '{}',        -- marmita, tiempos, temperatura, moldes, cajón...
    equipo             JSONB NOT NULL DEFAULT '{}',        -- balanza, selladora, molino...
    responsables       JSONB NOT NULL DEFAULT '{}',        -- fraccionado, empaque, colaboradores...
    hora_inicio        TIME,
    hora_final         TIME,
    observaciones      TEXT,
    unidades_total     INTEGER,
    kg_por_unidad      NUMERIC(10,4),                      -- sale de la presentación (500 g = 0,5)
    mp_total_kg        NUMERIC(12,3),
    recortes_total_kg  NUMERIC(12,3),
    pt_total_kg        NUMERIC(12,3),
    sobrante_kg        NUMERIC(12,3),
    merma_kg           NUMERIC(12,3),
    merma_pct          NUMERIC(7,3),
    fecha_registro     TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Las filas repetidas del formulario (materia prima, recortes, producto terminado, empaque...)
CREATE TABLE IF NOT EXISTS registro_prod_lineas (
    id                  SERIAL PRIMARY KEY,
    registro_id         INTEGER NOT NULL REFERENCES registros_produccion(id) ON DELETE CASCADE,
    seccion             VARCHAR(30) NOT NULL
                        CHECK (seccion IN ('materia_prima', 'recorte', 'aditivo', 'producto_terminado', 'material_empaque')),
    tipo                VARCHAR(60),                       -- nombre de la materia prima, tipo de material, aditivo
    lote                VARCHAR(50),
    dimensiones         VARCHAR(30),
    cantidad_kg         NUMERIC(12,3),
    detalle             VARCHAR(100),                      -- proveedor del queso, etc.
    unidades            INTEGER,                           -- utilizadas / del producto terminado
    unidades_desechadas INTEGER,
    orden               INTEGER NOT NULL DEFAULT 0
);
ALTER TABLE registros_produccion ADD COLUMN IF NOT EXISTS tipo_produccion VARCHAR(50);
ALTER TABLE registros_produccion ADD COLUMN IF NOT EXISTS proceso JSONB NOT NULL DEFAULT '{}';
ALTER TABLE registro_prod_lineas ADD COLUMN IF NOT EXISTS detalle VARCHAR(100);
ALTER TABLE registros_produccion DROP COLUMN IF EXISTS orden_sap;      -- la empresa no maneja código de orden SAP
-- Hojas digitalizadas (la lista se amplía cada vez que se incorpora una hoja nueva)
ALTER TABLE registros_produccion DROP CONSTRAINT IF EXISTS registros_produccion_formulario_check;
ALTER TABLE registros_produccion ADD CONSTRAINT registros_produccion_formulario_check
  CHECK (formulario IN ('F-FRA', 'F-EMP', 'F-ANA', 'F-PAN', 'F-AHU', 'F-DES-E', 'F-DES-S'));

CREATE INDEX IF NOT EXISTS idx_registros_prod_fecha  ON registros_produccion (fecha_elaboracion);
CREATE INDEX IF NOT EXISTS idx_registro_lineas_reg   ON registro_prod_lineas (registro_id);
CREATE INDEX IF NOT EXISTS idx_registro_lineas_lote  ON registro_prod_lineas (lote);

-- Vista plana para Power BI: balance de masa por lote (materia prima, producto, recortes, merma)
CREATE OR REPLACE VIEW vista_produccion_balance AS
SELECT r.id AS registro_id, l.codigo_lote, r.formulario, r.fecha_elaboracion,
       c.producto, c.marca, c.presentacion, r.unidades_total,
       r.mp_total_kg, r.pt_total_kg, r.recortes_total_kg, r.sobrante_kg, r.merma_kg, r.merma_pct,
       r.hora_inicio, r.hora_final, r.revisado_por
FROM registros_produccion r
JOIN lotes_produccion l ON l.id = r.lote_id
LEFT JOIN catalogo_codificacion c ON c.id = l.catalogo_id;

-- Variables de proceso (mediciones por lote) para Power BI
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

