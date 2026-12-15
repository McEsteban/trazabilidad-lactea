-- ============================================================
-- Dairy Traceability · Products that are only received (no laboratory analysis)
-- The catalog includes supplier products that are not analyzed (yogurt, dulce de leche, candied fruit, butter).
-- They are added so they can be chosen per supplier on receipt, WITHOUT appearing in Laboratory.
-- Repeatable. Run after 15.
-- ============================================================
ALTER TABLE productos ADD COLUMN IF NOT EXISTS solo_recepcion BOOLEAN NOT NULL DEFAULT FALSE;

INSERT INTO productos (nombre, activo, solo_recepcion) VALUES
  ('Butter', TRUE, TRUE),
  ('Strawberry yogurt 1 L', TRUE, TRUE),
  ('Blackberry yogurt 1 L', TRUE, TRUE),
  ('Dulce de leche 200 g', TRUE, TRUE),
  ('Dulce de leche 5 kg', TRUE, TRUE),
  ('Candied fruit 1 kg', TRUE, TRUE)
ON CONFLICT (nombre) DO UPDATE SET activo = TRUE, solo_recepcion = TRUE;

INSERT INTO proveedor_productos (proveedor_id, producto_id)
SELECT pv.id, pr.id
FROM (VALUES
  ('West Supplier',    'Butter'),
  ('Central Supplier',   'Strawberry yogurt 1 L'),
  ('Central Supplier',   'Blackberry yogurt 1 L'),
  ('Demo Distributor', 'Dulce de leche 200 g'),
  ('Demo Distributor', 'Dulce de leche 5 kg'),
  ('Demo Distributor', 'Candied fruit 1 kg')
) AS v(prov, prod)
JOIN proveedores pv ON lower(btrim(pv.nombre)) = lower(v.prov) AND pv.activo
JOIN productos pr ON pr.nombre = v.prod
ON CONFLICT DO NOTHING;
