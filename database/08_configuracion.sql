-- ============================================================
-- Dairy Traceability · 08 Settings: operators per area and admin panel
-- Repeatable. Run after 07, in pgAdmin connected to the trazabilidad database.
-- ============================================================

-- Which operator works in which area. Areas: Laboratory, Receiving and the six Production ones
-- (Portioning, Mozzarella, Packaging, Smoked, Production, Dehydrated).
CREATE TABLE IF NOT EXISTS operario_areas (
    operario_id INTEGER NOT NULL REFERENCES operarios(id) ON DELETE CASCADE,
    area        VARCHAR(50) NOT NULL,
    PRIMARY KEY (operario_id, area)
);

-- Sample production staff (fictitious names).
INSERT INTO operarios (nombre, puesto)
SELECT v.nombre, 'Plant operator'
FROM (VALUES
    ('Carlos Méndez'), ('Daniela Vargas'), ('Jorge Castro'), ('Laura Jiménez'), ('Pablo Herrera'), ('Sofía Ramírez'), ('Andrés Mora'), ('Valeria Chaves'), ('Diego Alvarado'), ('Gabriela Brenes'), ('Kevin Soto'), ('Paola Núñez')
) AS v(nombre)
WHERE NOT EXISTS (SELECT 1 FROM operarios o WHERE o.nombre = v.nombre);

-- Initial assignment (first time only, so changes made from the panel are not undone):
-- production staff go to the six Production areas; everyone else to Laboratory and Receiving.
INSERT INTO operario_areas (operario_id, area)
SELECT o.id, a.area
FROM operarios o
JOIN LATERAL (
    SELECT unnest(CASE WHEN o.nombre IN (
        'Carlos Méndez','Daniela Vargas','Jorge Castro','Laura Jiménez','Pablo Herrera','Sofía Ramírez','Andrés Mora','Valeria Chaves','Diego Alvarado','Gabriela Brenes','Kevin Soto','Paola Núñez')
      THEN ARRAY['Portioning','Mozzarella','Packaging','Smoked','Production','Dehydrated']
      ELSE ARRAY['Laboratory','Receiving'] END) AS area
) a ON TRUE
WHERE NOT EXISTS (SELECT 1 FROM operario_areas);

GRANT SELECT, INSERT, UPDATE, DELETE ON operario_areas TO traza_app;
GRANT INSERT, UPDATE ON operarios, proveedores, agentes TO traza_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO traza_app;
