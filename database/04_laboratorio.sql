-- ============================================================
-- Trazabilidad Láctea · Script 04 · LABORATORIO
--   Productos, rangos de la guía de muestreos, análisis de laboratorio y proveedores.
--
-- Se instala con instalar.sh / instalar.ps1 (ver README.md), que corre todos los scripts en el orden correcto.
-- Se puede correr varias veces sin perder datos. Conectado a la base "trazabilidad" como postgres.
--
-- Los rangos de humedad, pH y sal y las descripciones sensoriales viven en
-- parametros_producto / criterios_sensoriales: se cambian sin tocar el código.
-- ============================================================

-- Catálogo de productos del laboratorio
CREATE TABLE IF NOT EXISTS productos (
    id             SERIAL PRIMARY KEY,
    nombre         VARCHAR(150) NOT NULL UNIQUE,
    activo         BOOLEAN NOT NULL DEFAULT TRUE,
    aplica_fundido BOOLEAN NOT NULL DEFAULT FALSE      -- TRUE: la prueba de fundido es obligatoria (mozzarella)
);

-- Rango aceptable de cada prueba fisicoquímica para cada producto (uno o dos lados: "Máximo 41 %")
CREATE TABLE IF NOT EXISTS parametros_producto (
    id           SERIAL PRIMARY KEY,
    producto_id  INTEGER NOT NULL REFERENCES productos(id) ON DELETE CASCADE,
    prueba       VARCHAR(50) NOT NULL,            -- Humedad, pH, Sal
    unidad       VARCHAR(20),
    valor_min    NUMERIC(10,3),
    valor_max    NUMERIC(10,3),
    confirmado   BOOLEAN NOT NULL DEFAULT FALSE,  -- TRUE cuando calidad lo validó
    UNIQUE (producto_id, prueba),
    CHECK (valor_min IS NULL OR valor_max IS NULL OR valor_min <= valor_max)
);

-- Instalaciones anteriores creaban la columna con un ALTER: se conserva por si la tabla ya existía
ALTER TABLE productos ADD COLUMN IF NOT EXISTS aplica_fundido BOOLEAN NOT NULL DEFAULT FALSE;


CREATE TABLE IF NOT EXISTS criterios_sensoriales (
    id           SERIAL PRIMARY KEY,
    producto_id  INTEGER NOT NULL REFERENCES productos(id) ON DELETE CASCADE,
    atributo     VARCHAR(30) NOT NULL,         -- Color, Sabor, Olor, Textura
    descripcion  TEXT NOT NULL,
    UNIQUE (producto_id, atributo)
);

-- Un análisis de laboratorio = una fila. El lote se ESCRIBE (viene de producción o del proveedor).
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
    conforme        BOOLEAN,                    -- para pruebas sensoriales / fundido / hilado
    valor_min       NUMERIC(10,3),
    valor_max       NUMERIC(10,3),
    dentro_rango    BOOLEAN                     -- numéricas: según rango; sensoriales: = conforme
);

CREATE INDEX IF NOT EXISTS idx_analisis_producto  ON analisis_laboratorio (producto_id);
CREATE INDEX IF NOT EXISTS idx_analisis_proveedor ON analisis_laboratorio (proveedor_id);
CREATE INDEX IF NOT EXISTS idx_analisis_lote      ON analisis_laboratorio (lote);
CREATE INDEX IF NOT EXISTS idx_analisis_det       ON analisis_lab_detalle (analisis_id);

-- Qué productos trae cada proveedor (se llena desde la app o con INSERT)
CREATE TABLE IF NOT EXISTS proveedor_productos (
    proveedor_id INTEGER NOT NULL REFERENCES proveedores(id) ON DELETE CASCADE,
    producto_id  INTEGER NOT NULL REFERENCES productos(id) ON DELETE CASCADE,
    PRIMARY KEY (proveedor_id, producto_id)
);

-- Productos de EJEMPLO. Los rangos y descripciones son valores ilustrativos, no la especificación
-- de ninguna empresa: cada planta debe cargar los de su propia guía de muestreos.
INSERT INTO productos (nombre) VALUES
  ('Semiduro'),
  ('Semiduro Rallado'),
  ('Fresco y blando'),
  ('Fresco y blando para fundir'),
  ('Turrialba'),
  ('Mozzarella'),
  ('Palmito'),
  ('Ahumado'),
  ('Cremoso'),
  ('Natilla'),
  ('Cuajada'),
  ('Bagaces'),
  ('Chontaleño'),
  ('Parmesano'),
  ('Queso crema'),
  ('Salsa de queso cheddar'),
  ('Rebanadas amarillas'),
  ('Mezcla pizzera'),
  ('Mezcla natillera'),
  ('Mezcla panadera'),
  ('Pizzero'),
  ('Alimento para pizza tipo Mozzarella')
ON CONFLICT (nombre) DO NOTHING;

-- Rangos fisicoquímicos de ejemplo (uno o dos lados)
INSERT INTO parametros_producto (producto_id, prueba, unidad, valor_min, valor_max, confirmado)
SELECT p.id, v.prueba, v.unidad, v.vmin, v.vmax, TRUE FROM (VALUES
  ('Semiduro', 'Humedad', '%', 48::numeric, 54::numeric),
  ('Semiduro', 'pH', NULL, 5.6::numeric, 6.4::numeric),
  ('Semiduro', 'Sal', '%', 1.5::numeric, 2.5::numeric),
  ('Semiduro Rallado', 'Humedad', '%', 45::numeric, 52::numeric),
  ('Semiduro Rallado', 'pH', NULL, 5.6::numeric, 6.4::numeric),
  ('Semiduro Rallado', 'Sal', '%', 1.8::numeric, 2.8::numeric),
  ('Fresco y blando', 'Humedad', '%', 52::numeric, 58::numeric),
  ('Fresco y blando', 'pH', NULL, 6.2::numeric, 6.8::numeric),
  ('Fresco y blando', 'Sal', '%', 1.2::numeric, 2.0::numeric),
  ('Fresco y blando para fundir', 'Humedad', '%', 52::numeric, 57::numeric),
  ('Fresco y blando para fundir', 'pH', NULL, 5.8::numeric, 6.4::numeric),
  ('Fresco y blando para fundir', 'Sal', '%', 1.5::numeric, 2.2::numeric),
  ('Turrialba', 'Humedad', '%', NULL::numeric, 56::numeric),
  ('Turrialba', 'pH', NULL, 6.3::numeric, 6.8::numeric),
  ('Turrialba', 'Sal', '%', 1.0::numeric, 1.8::numeric),
  ('Mozzarella', 'Humedad', '%', 45::numeric, 52::numeric),
  ('Mozzarella', 'pH', NULL, 5.1::numeric, 5.5::numeric),
  ('Mozzarella', 'Sal', '%', 1.2::numeric, 2.0::numeric),
  ('Palmito', 'Humedad', '%', 46::numeric, 54::numeric),
  ('Palmito', 'pH', NULL, 5.1::numeric, 5.6::numeric),
  ('Palmito', 'Sal', '%', 1.5::numeric, 2.5::numeric),
  ('Ahumado', 'Humedad', '%', 40::numeric, 46::numeric),
  ('Ahumado', 'pH', NULL, 5.6::numeric, 6.2::numeric),
  ('Ahumado', 'Sal', '%', 1.5::numeric, 2.5::numeric),
  ('Cremoso', 'Humedad', '%', 50::numeric, 56::numeric),
  ('Cremoso', 'pH', NULL, 5.0::numeric, 5.8::numeric),
  ('Cremoso', 'Sal', '%', 1.2::numeric, 2.0::numeric),
  ('Natilla', 'Humedad', '%', 72::numeric, 80::numeric),
  ('Natilla', 'pH', NULL, 4.3::numeric, 4.8::numeric),
  ('Natilla', 'Sal', '%', 0.0::numeric, 0.5::numeric),
  ('Cuajada', 'Humedad', '%', 55::numeric, 62::numeric),
  ('Cuajada', 'pH', NULL, 6.2::numeric, 6.8::numeric),
  ('Cuajada', 'Sal', '%', 0.8::numeric, 1.5::numeric),
  ('Bagaces', 'Humedad', '%', NULL::numeric, 40::numeric),
  ('Bagaces', 'pH', NULL, 5.4::numeric, 6.0::numeric),
  ('Bagaces', 'Sal', '%', 5.0::numeric, 7.0::numeric),
  ('Chontaleño', 'Humedad', '%', 38::numeric, 46::numeric),
  ('Chontaleño', 'pH', NULL, 5.4::numeric, 6.0::numeric),
  ('Chontaleño', 'Sal', '%', 3.0::numeric, 4.5::numeric),
  ('Parmesano', 'Humedad', '%', 28::numeric, 34::numeric),
  ('Parmesano', 'pH', NULL, 5.0::numeric, 5.4::numeric),
  ('Parmesano', 'Sal', '%', 1.8::numeric, 2.8::numeric),
  ('Queso crema', 'Humedad', '%', 55::numeric, 62::numeric),
  ('Queso crema', 'pH', NULL, 4.5::numeric, 5.0::numeric),
  ('Queso crema', 'Sal', '%', 0.5::numeric, 1.0::numeric),
  ('Salsa de queso cheddar', 'Humedad', '%', 70::numeric, 78::numeric),
  ('Salsa de queso cheddar', 'pH', NULL, 5.6::numeric, 6.2::numeric),
  ('Salsa de queso cheddar', 'Sal', '%', 1.0::numeric, 1.6::numeric),
  ('Rebanadas amarillas', 'Humedad', '%', 52::numeric, 58::numeric),
  ('Rebanadas amarillas', 'pH', NULL, 5.6::numeric, 6.0::numeric),
  ('Rebanadas amarillas', 'Sal', '%', 1.6::numeric, 2.4::numeric),
  ('Mezcla pizzera', 'Humedad', '%', 45::numeric, 52::numeric),
  ('Mezcla pizzera', 'pH', NULL, 5.3::numeric, 5.9::numeric),
  ('Mezcla pizzera', 'Sal', '%', 1.5::numeric, 2.5::numeric),
  ('Mezcla natillera', 'Humedad', '%', 40::numeric, 48::numeric),
  ('Mezcla natillera', 'pH', NULL, 5.4::numeric, 6.0::numeric),
  ('Mezcla natillera', 'Sal', '%', 3.5::numeric, 5.0::numeric),
  ('Mezcla panadera', 'Humedad', '%', 34::numeric, 42::numeric),
  ('Mezcla panadera', 'pH', NULL, 5.6::numeric, 6.4::numeric),
  ('Mezcla panadera', 'Sal', '%', 4.0::numeric, 6.0::numeric),
  ('Pizzero', 'Humedad', '%', 44::numeric, 50::numeric),
  ('Pizzero', 'pH', NULL, 5.2::numeric, 5.7::numeric),
  ('Pizzero', 'Sal', '%', 1.4::numeric, 2.2::numeric),
  ('Alimento para pizza tipo Mozzarella', 'Humedad', '%', 46::numeric, 52::numeric),
  ('Alimento para pizza tipo Mozzarella', 'pH', NULL, 5.6::numeric, 6.2::numeric),
  ('Alimento para pizza tipo Mozzarella', 'Sal', '%', 1.5::numeric, 2.5::numeric)
) AS v(nombre, prueba, unidad, vmin, vmax)
JOIN productos p ON p.nombre = v.nombre
ON CONFLICT (producto_id, prueba) DO UPDATE
  SET unidad = EXCLUDED.unidad, valor_min = EXCLUDED.valor_min, valor_max = EXCLUDED.valor_max, confirmado = TRUE;

-- Descripción sensorial esperada (Color, Sabor, Olor, Textura)
INSERT INTO criterios_sensoriales (producto_id, atributo, descripcion)
SELECT p.id, v.atributo, v.descripcion FROM (VALUES
  ('Semiduro', 'Color', 'Blanco marfil uniforme'),
  ('Semiduro', 'Sabor', 'Lácteo, suave, poco salado'),
  ('Semiduro', 'Olor', 'Lácteo, limpio, sin olores extraños'),
  ('Semiduro', 'Textura', 'Firme y compacta'),
  ('Semiduro Rallado', 'Color', 'Blanco marfil uniforme'),
  ('Semiduro Rallado', 'Sabor', 'Lácteo, suave'),
  ('Semiduro Rallado', 'Olor', 'Lácteo, limpio, sin olores extraños'),
  ('Semiduro Rallado', 'Textura', 'Hebras sueltas, sin grumos'),
  ('Fresco y blando', 'Color', 'Blanco uniforme'),
  ('Fresco y blando', 'Sabor', 'Fresco a leche, poco ácido'),
  ('Fresco y blando', 'Olor', 'Lácteo, limpio, sin olores extraños'),
  ('Fresco y blando', 'Textura', 'Suave, húmedo'),
  ('Fresco y blando para fundir', 'Color', 'Blanco marfil uniforme'),
  ('Fresco y blando para fundir', 'Sabor', 'Fresco a leche'),
  ('Fresco y blando para fundir', 'Olor', 'Lácteo, limpio, sin olores extraños'),
  ('Fresco y blando para fundir', 'Textura', 'Blanda y lisa, sin grietas'),
  ('Turrialba', 'Color', 'Blanco marfil uniforme'),
  ('Turrialba', 'Sabor', 'Fresco a leche, poco salado'),
  ('Turrialba', 'Olor', 'Lácteo, limpio, sin olores extraños'),
  ('Turrialba', 'Textura', 'Blanda y lisa, sin grietas'),
  ('Mozzarella', 'Color', 'Blanco marfil con brillo'),
  ('Mozzarella', 'Sabor', 'Lácteo, ligeramente ácido'),
  ('Mozzarella', 'Olor', 'Suave, a leche'),
  ('Mozzarella', 'Textura', 'Firme, lisa, elástica'),
  ('Palmito', 'Color', 'Blanco brillante'),
  ('Palmito', 'Sabor', 'Lácteo, ligeramente ácido'),
  ('Palmito', 'Olor', 'Lácteo con leve nota ácida'),
  ('Palmito', 'Textura', 'Fibrosa, se separa en hebras'),
  ('Ahumado', 'Color', 'Corteza dorada, interior marfil'),
  ('Ahumado', 'Sabor', 'Ahumado suave y agradable'),
  ('Ahumado', 'Olor', 'Ahumado suave y agradable'),
  ('Ahumado', 'Textura', 'Firme, seco'),
  ('Cremoso', 'Color', 'Blanco marfil uniforme'),
  ('Cremoso', 'Sabor', 'Lácteo, ligeramente ácido'),
  ('Cremoso', 'Olor', 'A leche'),
  ('Cremoso', 'Textura', 'Suave, untuoso'),
  ('Natilla', 'Color', 'Marfil claro'),
  ('Natilla', 'Sabor', 'Fresca con leve acidez'),
  ('Natilla', 'Olor', 'Lácteo, ligeramente ácido'),
  ('Natilla', 'Textura', 'Viscosa y uniforme'),
  ('Cuajada', 'Color', 'Blanco uniforme'),
  ('Cuajada', 'Sabor', 'Fresco a leche'),
  ('Cuajada', 'Olor', 'Lácteo, limpio, sin olores extraños'),
  ('Cuajada', 'Textura', 'Suave, desmoronable'),
  ('Bagaces', 'Color', 'Blanco a crema'),
  ('Bagaces', 'Sabor', 'Salado con leve acidez'),
  ('Bagaces', 'Olor', 'A queso maduro'),
  ('Bagaces', 'Textura', 'Compacta y desmenuzable'),
  ('Chontaleño', 'Color', 'Blanco marfil uniforme'),
  ('Chontaleño', 'Sabor', 'Salado'),
  ('Chontaleño', 'Olor', 'Propio del producto, sin olores extraños'),
  ('Chontaleño', 'Textura', 'Seco y firme'),
  ('Parmesano', 'Color', 'Amarillo pálido'),
  ('Parmesano', 'Sabor', 'Intenso, ligeramente a nuez'),
  ('Parmesano', 'Olor', 'A queso maduro'),
  ('Parmesano', 'Textura', 'Duro, seco'),
  ('Queso crema', 'Color', 'Blanco uniforme'),
  ('Queso crema', 'Sabor', 'Suave, ligeramente ácido'),
  ('Queso crema', 'Olor', 'Lácteo'),
  ('Queso crema', 'Textura', 'Untable y homogéneo'),
  ('Salsa de queso cheddar', 'Color', 'Naranja brillante'),
  ('Salsa de queso cheddar', 'Sabor', 'A queso cheddar'),
  ('Salsa de queso cheddar', 'Olor', 'A queso cheddar'),
  ('Salsa de queso cheddar', 'Textura', 'Viscosa y uniforme'),
  ('Rebanadas amarillas', 'Color', 'Amarillo crema'),
  ('Rebanadas amarillas', 'Sabor', 'Suave a leche'),
  ('Rebanadas amarillas', 'Olor', 'Suave a leche'),
  ('Rebanadas amarillas', 'Textura', 'Lisa, flexible'),
  ('Mezcla pizzera', 'Color', 'Blanco marfil uniforme'),
  ('Mezcla pizzera', 'Sabor', 'Lácteo'),
  ('Mezcla pizzera', 'Olor', 'Lácteo'),
  ('Mezcla pizzera', 'Textura', 'Hebras sueltas'),
  ('Mezcla natillera', 'Color', 'Blanco crema, opaco'),
  ('Mezcla natillera', 'Sabor', 'Ligeramente salado'),
  ('Mezcla natillera', 'Olor', 'Propio del producto, sin olores extraños'),
  ('Mezcla natillera', 'Textura', 'Hebras y polvo'),
  ('Mezcla panadera', 'Color', 'Blanco a crema'),
  ('Mezcla panadera', 'Sabor', 'Salado'),
  ('Mezcla panadera', 'Olor', 'Propio del producto, sin olores extraños'),
  ('Mezcla panadera', 'Textura', 'Partículas secas'),
  ('Pizzero', 'Color', 'Blanco marfil uniforme'),
  ('Pizzero', 'Sabor', 'Lácteo, poco salado'),
  ('Pizzero', 'Olor', 'A leche'),
  ('Pizzero', 'Textura', 'Firme y compacta'),
  ('Alimento para pizza tipo Mozzarella', 'Color', 'Blanco marfil uniforme'),
  ('Alimento para pizza tipo Mozzarella', 'Sabor', 'Lácteo'),
  ('Alimento para pizza tipo Mozzarella', 'Olor', 'Lácteo'),
  ('Alimento para pizza tipo Mozzarella', 'Textura', 'Lisa')
) AS v(nombre, atributo, descripcion)
JOIN productos p ON p.nombre = v.nombre
ON CONFLICT (producto_id, atributo) DO UPDATE SET descripcion = EXCLUDED.descripcion;

-- Fundido: solo aplica a la mozzarella (para activarlo en otro producto:
--   UPDATE productos SET aplica_fundido = TRUE WHERE nombre = '...';)
UPDATE productos SET aplica_fundido = TRUE
 WHERE nombre IN ('Mozzarella', 'Alimento para pizza tipo Mozzarella');

-- Los análogos son materia prima, no producto: no salen en las listas de Laboratorio, Recepción ni Proveedores.
-- Para volver a mostrarlo:  UPDATE productos SET activo = TRUE WHERE nombre = 'Alimento para pizza tipo Mozzarella';
UPDATE productos SET activo = FALSE WHERE nombre = 'Alimento para pizza tipo Mozzarella';

-- Vista plana para Power BI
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
