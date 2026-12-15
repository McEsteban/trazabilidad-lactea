-- ============================================================
-- Dairy Traceability · Script 04 · LABORATORY
--   Products, sampling-guide ranges, laboratory analyses and suppliers.
--
-- Installed with instalar.sh / instalar.ps1 (see README.md), which runs every script in the right order.
-- Can be run several times without losing data. Connected to the "trazabilidad" database as postgres.
--
-- The moisture, pH and salt ranges and the sensory descriptions live in
-- parametros_producto / criterios_sensoriales: they change without touching the code.
-- ============================================================

-- Laboratory product catalog
CREATE TABLE IF NOT EXISTS productos (
    id             SERIAL PRIMARY KEY,
    nombre         VARCHAR(150) NOT NULL UNIQUE,
    activo         BOOLEAN NOT NULL DEFAULT TRUE,
    aplica_fundido BOOLEAN NOT NULL DEFAULT FALSE      -- TRUE: the melt test is required (mozzarella)
);

-- Acceptable range of each physicochemical test for each product (one or two sides: "Maximum 41 %")
CREATE TABLE IF NOT EXISTS parametros_producto (
    id           SERIAL PRIMARY KEY,
    producto_id  INTEGER NOT NULL REFERENCES productos(id) ON DELETE CASCADE,
    prueba       VARCHAR(50) NOT NULL,            -- Humedad, pH, Sal
    unidad       VARCHAR(20),
    valor_min    NUMERIC(10,3),
    valor_max    NUMERIC(10,3),
    confirmado   BOOLEAN NOT NULL DEFAULT FALSE,  -- TRUE once quality has validated it
    UNIQUE (producto_id, prueba),
    CHECK (valor_min IS NULL OR valor_max IS NULL OR valor_min <= valor_max)
);

-- Earlier installs created the column with an ALTER: kept in case the table already existed
ALTER TABLE productos ADD COLUMN IF NOT EXISTS aplica_fundido BOOLEAN NOT NULL DEFAULT FALSE;


CREATE TABLE IF NOT EXISTS criterios_sensoriales (
    id           SERIAL PRIMARY KEY,
    producto_id  INTEGER NOT NULL REFERENCES productos(id) ON DELETE CASCADE,
    atributo     VARCHAR(30) NOT NULL,         -- Color, Sabor, Olor, Textura
    descripcion  TEXT NOT NULL,
    UNIQUE (producto_id, atributo)
);

-- One laboratory analysis = one row. The lot is TYPED in (it comes from production or the supplier).
CREATE TABLE IF NOT EXISTS analisis_laboratorio (
    id               SERIAL PRIMARY KEY,
    producto_id      INTEGER NOT NULL REFERENCES productos(id),
    lote             VARCHAR(50) NOT NULL,
    tipo_muestra     VARCHAR(20) NOT NULL DEFAULT 'producto_terminado'
                     CHECK (tipo_muestra IN ('materia_prima', 'producto_terminado')),
    proveedor_id     INTEGER REFERENCES proveedores(id),
    operario_id      INTEGER NOT NULL REFERENCES operarios(id),
    temperatura_prueba NUMERIC(5,1),
    resultado        VARCHAR(20) NOT NULL DEFAULT 'pendiente'
                     CHECK (resultado IN ('conforme', 'no_conforme', 'pendiente')),
    observaciones    TEXT,
    fecha_registro   TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS analisis_lab_detalle (
    id              SERIAL PRIMARY KEY,
    analisis_id     INTEGER NOT NULL REFERENCES analisis_laboratorio(id) ON DELETE CASCADE,
    prueba          VARCHAR(50) NOT NULL,
    tipo            VARCHAR(10) NOT NULL CHECK (tipo IN ('numerica', 'conforme')),
    unidad          VARCHAR(20),
    valor_numerico  NUMERIC(10,3),
    conforme        BOOLEAN,                    -- for sensory / melt / stretch tests
    valor_min       NUMERIC(10,3),
    valor_max       NUMERIC(10,3),
    dentro_rango    BOOLEAN                     -- numeric: per range; sensory: = conforme
);

CREATE INDEX IF NOT EXISTS idx_analisis_producto  ON analisis_laboratorio (producto_id);
CREATE INDEX IF NOT EXISTS idx_analisis_proveedor ON analisis_laboratorio (proveedor_id);
CREATE INDEX IF NOT EXISTS idx_analisis_lote      ON analisis_laboratorio (lote);
CREATE INDEX IF NOT EXISTS idx_analisis_det       ON analisis_lab_detalle (analisis_id);

-- Which products each supplier brings (filled from the app or with INSERT)
CREATE TABLE IF NOT EXISTS proveedor_productos (
    proveedor_id INTEGER NOT NULL REFERENCES proveedores(id) ON DELETE CASCADE,
    producto_id  INTEGER NOT NULL REFERENCES productos(id) ON DELETE CASCADE,
    PRIMARY KEY (proveedor_id, producto_id)
);

-- SAMPLE products. The ranges and descriptions are illustrative values, not the specification
-- of any company: each plant must load the ones from its own sampling guide.
INSERT INTO productos (nombre) VALUES
  ('Semi-hard'),
  ('Grated semi-hard'),
  ('Fresh soft cheese'),
  ('Fresh soft melting cheese'),
  ('Turrialba'),
  ('Mozzarella'),
  ('Palmito'),
  ('Smoked'),
  ('Creamy'),
  ('Sour cream'),
  ('Curd'),
  ('Bagaces'),
  ('Chontaleño'),
  ('Parmesan'),
  ('Cream cheese'),
  ('Cheddar cheese sauce'),
  ('Yellow slices'),
  ('Pizza blend'),
  ('Sour cream blend'),
  ('Bakery blend'),
  ('Pizza cheese'),
  ('Mozzarella-style pizza topping')
ON CONFLICT (nombre) DO NOTHING;

-- Sample physicochemical ranges (one or two sides)
INSERT INTO parametros_producto (producto_id, prueba, unidad, valor_min, valor_max, confirmado)
SELECT p.id, v.prueba, v.unidad, v.vmin, v.vmax, TRUE FROM (VALUES
  ('Semi-hard', 'Moisture', '%', 48::numeric, 54::numeric),
  ('Semi-hard', 'pH', NULL, 5.6::numeric, 6.4::numeric),
  ('Semi-hard', 'Salt', '%', 1.5::numeric, 2.5::numeric),
  ('Grated semi-hard', 'Moisture', '%', 45::numeric, 52::numeric),
  ('Grated semi-hard', 'pH', NULL, 5.6::numeric, 6.4::numeric),
  ('Grated semi-hard', 'Salt', '%', 1.8::numeric, 2.8::numeric),
  ('Fresh soft cheese', 'Moisture', '%', 52::numeric, 58::numeric),
  ('Fresh soft cheese', 'pH', NULL, 6.2::numeric, 6.8::numeric),
  ('Fresh soft cheese', 'Salt', '%', 1.2::numeric, 2.0::numeric),
  ('Fresh soft melting cheese', 'Moisture', '%', 52::numeric, 57::numeric),
  ('Fresh soft melting cheese', 'pH', NULL, 5.8::numeric, 6.4::numeric),
  ('Fresh soft melting cheese', 'Salt', '%', 1.5::numeric, 2.2::numeric),
  ('Turrialba', 'Moisture', '%', NULL::numeric, 56::numeric),
  ('Turrialba', 'pH', NULL, 6.3::numeric, 6.8::numeric),
  ('Turrialba', 'Salt', '%', 1.0::numeric, 1.8::numeric),
  ('Mozzarella', 'Moisture', '%', 45::numeric, 52::numeric),
  ('Mozzarella', 'pH', NULL, 5.1::numeric, 5.5::numeric),
  ('Mozzarella', 'Salt', '%', 1.2::numeric, 2.0::numeric),
  ('Palmito', 'Moisture', '%', 46::numeric, 54::numeric),
  ('Palmito', 'pH', NULL, 5.1::numeric, 5.6::numeric),
  ('Palmito', 'Salt', '%', 1.5::numeric, 2.5::numeric),
  ('Smoked', 'Moisture', '%', 40::numeric, 46::numeric),
  ('Smoked', 'pH', NULL, 5.6::numeric, 6.2::numeric),
  ('Smoked', 'Salt', '%', 1.5::numeric, 2.5::numeric),
  ('Creamy', 'Moisture', '%', 50::numeric, 56::numeric),
  ('Creamy', 'pH', NULL, 5.0::numeric, 5.8::numeric),
  ('Creamy', 'Salt', '%', 1.2::numeric, 2.0::numeric),
  ('Sour cream', 'Moisture', '%', 72::numeric, 80::numeric),
  ('Sour cream', 'pH', NULL, 4.3::numeric, 4.8::numeric),
  ('Sour cream', 'Salt', '%', 0.0::numeric, 0.5::numeric),
  ('Curd', 'Moisture', '%', 55::numeric, 62::numeric),
  ('Curd', 'pH', NULL, 6.2::numeric, 6.8::numeric),
  ('Curd', 'Salt', '%', 0.8::numeric, 1.5::numeric),
  ('Bagaces', 'Moisture', '%', NULL::numeric, 40::numeric),
  ('Bagaces', 'pH', NULL, 5.4::numeric, 6.0::numeric),
  ('Bagaces', 'Salt', '%', 5.0::numeric, 7.0::numeric),
  ('Chontaleño', 'Moisture', '%', 38::numeric, 46::numeric),
  ('Chontaleño', 'pH', NULL, 5.4::numeric, 6.0::numeric),
  ('Chontaleño', 'Salt', '%', 3.0::numeric, 4.5::numeric),
  ('Parmesan', 'Moisture', '%', 28::numeric, 34::numeric),
  ('Parmesan', 'pH', NULL, 5.0::numeric, 5.4::numeric),
  ('Parmesan', 'Salt', '%', 1.8::numeric, 2.8::numeric),
  ('Cream cheese', 'Moisture', '%', 55::numeric, 62::numeric),
  ('Cream cheese', 'pH', NULL, 4.5::numeric, 5.0::numeric),
  ('Cream cheese', 'Salt', '%', 0.5::numeric, 1.0::numeric),
  ('Cheddar cheese sauce', 'Moisture', '%', 70::numeric, 78::numeric),
  ('Cheddar cheese sauce', 'pH', NULL, 5.6::numeric, 6.2::numeric),
  ('Cheddar cheese sauce', 'Salt', '%', 1.0::numeric, 1.6::numeric),
  ('Yellow slices', 'Moisture', '%', 52::numeric, 58::numeric),
  ('Yellow slices', 'pH', NULL, 5.6::numeric, 6.0::numeric),
  ('Yellow slices', 'Salt', '%', 1.6::numeric, 2.4::numeric),
  ('Pizza blend', 'Moisture', '%', 45::numeric, 52::numeric),
  ('Pizza blend', 'pH', NULL, 5.3::numeric, 5.9::numeric),
  ('Pizza blend', 'Salt', '%', 1.5::numeric, 2.5::numeric),
  ('Sour cream blend', 'Moisture', '%', 40::numeric, 48::numeric),
  ('Sour cream blend', 'pH', NULL, 5.4::numeric, 6.0::numeric),
  ('Sour cream blend', 'Salt', '%', 3.5::numeric, 5.0::numeric),
  ('Bakery blend', 'Moisture', '%', 34::numeric, 42::numeric),
  ('Bakery blend', 'pH', NULL, 5.6::numeric, 6.4::numeric),
  ('Bakery blend', 'Salt', '%', 4.0::numeric, 6.0::numeric),
  ('Pizza cheese', 'Moisture', '%', 44::numeric, 50::numeric),
  ('Pizza cheese', 'pH', NULL, 5.2::numeric, 5.7::numeric),
  ('Pizza cheese', 'Salt', '%', 1.4::numeric, 2.2::numeric),
  ('Mozzarella-style pizza topping', 'Moisture', '%', 46::numeric, 52::numeric),
  ('Mozzarella-style pizza topping', 'pH', NULL, 5.6::numeric, 6.2::numeric),
  ('Mozzarella-style pizza topping', 'Salt', '%', 1.5::numeric, 2.5::numeric)
) AS v(nombre, prueba, unidad, vmin, vmax)
JOIN productos p ON p.nombre = v.nombre
ON CONFLICT (producto_id, prueba) DO UPDATE
  SET unidad = EXCLUDED.unidad, valor_min = EXCLUDED.valor_min, valor_max = EXCLUDED.valor_max, confirmado = TRUE;

-- Expected sensory description (Color, Flavor, Odor, Texture)
INSERT INTO criterios_sensoriales (producto_id, atributo, descripcion)
SELECT p.id, v.atributo, v.descripcion FROM (VALUES
  ('Semi-hard', 'Color', 'Uniform ivory white'),
  ('Semi-hard', 'Flavor', 'Dairy, mild, lightly salted'),
  ('Semi-hard', 'Odor', 'Dairy, clean, no off-odors'),
  ('Semi-hard', 'Texture', 'Firm and compact'),
  ('Grated semi-hard', 'Color', 'Uniform ivory white'),
  ('Grated semi-hard', 'Flavor', 'Dairy, mild'),
  ('Grated semi-hard', 'Odor', 'Dairy, clean, no off-odors'),
  ('Grated semi-hard', 'Texture', 'Loose strands, no lumps'),
  ('Fresh soft cheese', 'Color', 'Uniform white'),
  ('Fresh soft cheese', 'Flavor', 'Fresh milk, mildly acidic'),
  ('Fresh soft cheese', 'Odor', 'Dairy, clean, no off-odors'),
  ('Fresh soft cheese', 'Texture', 'Soft, moist'),
  ('Fresh soft melting cheese', 'Color', 'Uniform ivory white'),
  ('Fresh soft melting cheese', 'Flavor', 'Fresh milk'),
  ('Fresh soft melting cheese', 'Odor', 'Dairy, clean, no off-odors'),
  ('Fresh soft melting cheese', 'Texture', 'Soft and smooth, no cracks'),
  ('Turrialba', 'Color', 'Uniform ivory white'),
  ('Turrialba', 'Flavor', 'Fresh milk, lightly salted'),
  ('Turrialba', 'Odor', 'Dairy, clean, no off-odors'),
  ('Turrialba', 'Texture', 'Soft and smooth, no cracks'),
  ('Mozzarella', 'Color', 'Glossy ivory white'),
  ('Mozzarella', 'Flavor', 'Dairy, slightly acidic'),
  ('Mozzarella', 'Odor', 'Mild, milky'),
  ('Mozzarella', 'Texture', 'Firm, smooth, elastic'),
  ('Palmito', 'Color', 'Bright white'),
  ('Palmito', 'Flavor', 'Dairy, slightly acidic'),
  ('Palmito', 'Odor', 'Dairy with a slight acidic note'),
  ('Palmito', 'Texture', 'Fibrous, pulls apart into strands'),
  ('Smoked', 'Color', 'Golden rind, ivory interior'),
  ('Smoked', 'Flavor', 'Mild, pleasant smoke'),
  ('Smoked', 'Odor', 'Mild, pleasant smoke'),
  ('Smoked', 'Texture', 'Firm, dry'),
  ('Creamy', 'Color', 'Uniform ivory white'),
  ('Creamy', 'Flavor', 'Dairy, slightly acidic'),
  ('Creamy', 'Odor', 'Milky'),
  ('Creamy', 'Texture', 'Smooth, creamy'),
  ('Sour cream', 'Color', 'Light ivory'),
  ('Sour cream', 'Flavor', 'Fresh with slight acidity'),
  ('Sour cream', 'Odor', 'Dairy, slightly acidic'),
  ('Sour cream', 'Texture', 'Viscous and uniform'),
  ('Curd', 'Color', 'Uniform white'),
  ('Curd', 'Flavor', 'Fresh milk'),
  ('Curd', 'Odor', 'Dairy, clean, no off-odors'),
  ('Curd', 'Texture', 'Soft, crumbly'),
  ('Bagaces', 'Color', 'White to cream'),
  ('Bagaces', 'Flavor', 'Salty with slight acidity'),
  ('Bagaces', 'Odor', 'Aged cheese'),
  ('Bagaces', 'Texture', 'Compact and crumbly'),
  ('Chontaleño', 'Color', 'Uniform ivory white'),
  ('Chontaleño', 'Flavor', 'Salty'),
  ('Chontaleño', 'Odor', 'Typical of the product, no off-odors'),
  ('Chontaleño', 'Texture', 'Dry and firm'),
  ('Parmesan', 'Color', 'Pale yellow'),
  ('Parmesan', 'Flavor', 'Intense, slightly nutty'),
  ('Parmesan', 'Odor', 'Aged cheese'),
  ('Parmesan', 'Texture', 'Hard, dry'),
  ('Cream cheese', 'Color', 'Uniform white'),
  ('Cream cheese', 'Flavor', 'Mild, slightly acidic'),
  ('Cream cheese', 'Odor', 'Dairy'),
  ('Cream cheese', 'Texture', 'Spreadable and uniform'),
  ('Cheddar cheese sauce', 'Color', 'Bright orange'),
  ('Cheddar cheese sauce', 'Flavor', 'Cheddar cheese'),
  ('Cheddar cheese sauce', 'Odor', 'Cheddar cheese'),
  ('Cheddar cheese sauce', 'Texture', 'Viscous and uniform'),
  ('Yellow slices', 'Color', 'Cream yellow'),
  ('Yellow slices', 'Flavor', 'Mild milk'),
  ('Yellow slices', 'Odor', 'Mild milk'),
  ('Yellow slices', 'Texture', 'Smooth, flexible'),
  ('Pizza blend', 'Color', 'Uniform ivory white'),
  ('Pizza blend', 'Flavor', 'Dairy'),
  ('Pizza blend', 'Odor', 'Dairy'),
  ('Pizza blend', 'Texture', 'Loose strands'),
  ('Sour cream blend', 'Color', 'Creamy white, opaque'),
  ('Sour cream blend', 'Flavor', 'Slightly salty'),
  ('Sour cream blend', 'Odor', 'Typical of the product, no off-odors'),
  ('Sour cream blend', 'Texture', 'Strands and powder'),
  ('Bakery blend', 'Color', 'White to cream'),
  ('Bakery blend', 'Flavor', 'Salty'),
  ('Bakery blend', 'Odor', 'Typical of the product, no off-odors'),
  ('Bakery blend', 'Texture', 'Dry particles'),
  ('Pizza cheese', 'Color', 'Uniform ivory white'),
  ('Pizza cheese', 'Flavor', 'Dairy, lightly salted'),
  ('Pizza cheese', 'Odor', 'Milky'),
  ('Pizza cheese', 'Texture', 'Firm and compact'),
  ('Mozzarella-style pizza topping', 'Color', 'Uniform ivory white'),
  ('Mozzarella-style pizza topping', 'Flavor', 'Dairy'),
  ('Mozzarella-style pizza topping', 'Odor', 'Dairy'),
  ('Mozzarella-style pizza topping', 'Texture', 'Smooth')
) AS v(nombre, atributo, descripcion)
JOIN productos p ON p.nombre = v.nombre
ON CONFLICT (producto_id, atributo) DO UPDATE SET descripcion = EXCLUDED.descripcion;

-- Melt: only applies to mozzarella (to enable it for another product:
--   UPDATE productos SET aplica_fundido = TRUE WHERE nombre = '...';)
UPDATE productos SET aplica_fundido = TRUE
 WHERE nombre IN ('Mozzarella', 'Mozzarella-style pizza topping');

-- Analogs are raw material, not product: they do not appear in the Laboratory, Receiving or Suppliers lists.
-- To show it again:  UPDATE productos SET activo = TRUE WHERE nombre = 'Mozzarella-style pizza topping';
UPDATE productos SET activo = FALSE WHERE nombre = 'Mozzarella-style pizza topping';

-- Flat view for Power BI
CREATE OR REPLACE VIEW vista_laboratorio_detalle AS
SELECT a.id AS analisis_id, a.fecha_registro, a.lote, a.tipo_muestra, a.resultado,
       p.nombre AS producto, prov.nombre AS proveedor, o.nombre AS operario,
       a.temperatura_prueba, d.prueba, d.tipo, d.unidad, d.valor_numerico AS valor,
       d.conforme, d.valor_min, d.valor_max, d.dentro_rango
FROM analisis_laboratorio a
JOIN productos p ON p.id = a.producto_id
JOIN operarios o ON o.id = a.operario_id
LEFT JOIN proveedores prov ON prov.id = a.proveedor_id
LEFT JOIN analisis_lab_detalle d ON d.analisis_id = a.id;

GRANT SELECT, INSERT, UPDATE ON productos, parametros_producto, criterios_sensoriales,
      analisis_laboratorio, analisis_lab_detalle, proveedor_productos TO traza_app;
GRANT DELETE ON proveedor_productos TO traza_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO traza_app;
GRANT SELECT ON vista_laboratorio_detalle TO traza_app;
