-- ============================================================
-- Trazabilidad Láctea · 08 Configuración: operarios por área y panel de administración
-- Repetible. Ejecutar después del 07, en pgAdmin conectado a la base trazabilidad.
-- ============================================================

-- Qué operario trabaja en qué área. Áreas: Laboratorio, Recepción y las seis de Producción
-- (Fraccionado, Mozzarella, Empaque, Ahumado, Producción, Deshidratado).
CREATE TABLE IF NOT EXISTS operario_areas (
    operario_id INTEGER NOT NULL REFERENCES operarios(id) ON DELETE CASCADE,
    area        VARCHAR(50) NOT NULL,
    PRIMARY KEY (operario_id, area)
);

-- Personal de producción de ejemplo (nombres ficticios).
INSERT INTO operarios (nombre, puesto)
SELECT v.nombre, 'Operario de planta'
FROM (VALUES
    ('Carlos Méndez'), ('Daniela Vargas'), ('Jorge Castro'), ('Laura Jiménez'), ('Pablo Herrera'), ('Sofía Ramírez'), ('Andrés Mora'), ('Valeria Chaves'), ('Diego Alvarado'), ('Gabriela Brenes'), ('Kevin Soto'), ('Paola Núñez')
) AS v(nombre)
WHERE NOT EXISTS (SELECT 1 FROM operarios o WHERE o.nombre = v.nombre);

-- Asignación inicial (solo la primera vez, para no deshacer lo que se cambie desde el panel):
-- el personal de producción va a las seis áreas de Producción; el resto, a Laboratorio y Recepción.
INSERT INTO operario_areas (operario_id, area)
SELECT o.id, a.area
FROM operarios o
JOIN LATERAL (
    SELECT unnest(CASE WHEN o.nombre IN (
        'Carlos Méndez','Daniela Vargas','Jorge Castro','Laura Jiménez','Pablo Herrera','Sofía Ramírez','Andrés Mora','Valeria Chaves','Diego Alvarado','Gabriela Brenes','Kevin Soto','Paola Núñez')
      THEN ARRAY['Fraccionado','Mozzarella','Empaque','Ahumado','Producción','Deshidratado']
      ELSE ARRAY['Laboratorio','Recepción'] END) AS area
) a ON TRUE
WHERE NOT EXISTS (SELECT 1 FROM operario_areas);

GRANT SELECT, INSERT, UPDATE, DELETE ON operario_areas TO traza_app;
GRANT INSERT, UPDATE ON operarios, proveedores, agentes TO traza_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO traza_app;
