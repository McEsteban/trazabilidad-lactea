-- 14 · SAMPLE suppliers (fictitious) and which products each one brings. Can be run more than once.
-- Deletes nothing: the test suppliers from script 02 are deactivated (so the history is kept).
BEGIN;

INSERT INTO proveedores (nombre, tipo_materia_prima, activo)
SELECT v.n, v.t, TRUE FROM (VALUES
  ('North Supplier', 'Cheeses (semi-hard, mozzarella, creamy, fresh soft cheese, pizza cheese)'),
  ('South Supplier', 'Cheeses (semi-hard, turrialba, fresh soft cheese)'),
  ('East Supplier', 'Cheeses (mozzarella, palmito, sour cream, cream cheese)'),
  ('West Supplier', 'Fresh soft cheese, butter'),
  ('Central Supplier', 'Pizza cheese, yogurt'),
  ('Demo Distributor', 'Candied fruit, dulce de leche')
) AS v(n, t)
WHERE NOT EXISTS (SELECT 1 FROM proveedores p WHERE lower(btrim(p.nombre)) = lower(v.n));

UPDATE proveedores SET activo = FALSE WHERE nombre LIKE 'Test supplier %';

INSERT INTO proveedor_productos (proveedor_id, producto_id)
SELECT pv.id, pr.id FROM (VALUES
  ('north supplier', 'creamy'), ('north supplier', 'fresh soft cheese'), ('north supplier', 'fresh soft melting cheese'),
  ('north supplier', 'mozzarella'), ('north supplier', 'pizza cheese'), ('north supplier', 'semi-hard'),
  ('south supplier', 'fresh soft cheese'), ('south supplier', 'semi-hard'), ('south supplier', 'turrialba'),
  ('east supplier', 'mozzarella'), ('east supplier', 'sour cream'), ('east supplier', 'palmito'), ('east supplier', 'cream cheese'),
  ('west supplier', 'fresh soft cheese'),
  ('central supplier', 'pizza cheese')
) AS v(prov, prod)
JOIN proveedores pv ON lower(btrim(pv.nombre)) = v.prov
JOIN productos pr ON lower(btrim(pr.nombre)) = v.prod
ON CONFLICT DO NOTHING;

COMMIT;
