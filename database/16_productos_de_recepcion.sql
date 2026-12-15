-- ============================================================
-- Trazabilidad Láctea · Productos que solo se reciben (sin análisis de laboratorio)
-- El catálogo trae productos de proveedores que no se analizan (yogurt, dulce de leche, fruta confitada, mantequilla).
-- Se agregan para poder elegirlos por proveedor al recibir, SIN que aparezcan en Laboratorio.
-- Repetible. Correr después del 15.
-- ============================================================
ALTER TABLE productos ADD COLUMN IF NOT EXISTS solo_recepcion BOOLEAN NOT NULL DEFAULT FALSE;

INSERT INTO productos (nombre, activo, solo_recepcion) VALUES
  ('Mantequilla', TRUE, TRUE),
  ('Yogurt fresa 1 L', TRUE, TRUE),
  ('Yogurt mora 1 L', TRUE, TRUE),
  ('Dulce de leche 200 g', TRUE, TRUE),
  ('Dulce de leche 5 kg', TRUE, TRUE),
  ('Fruta confitada 1 kg', TRUE, TRUE)
ON CONFLICT (nombre) DO UPDATE SET activo = TRUE, solo_recepcion = TRUE;

INSERT INTO proveedor_productos (proveedor_id, producto_id)
SELECT pv.id, pr.id
FROM (VALUES
  ('Proveedor Oeste',    'Mantequilla'),
  ('Proveedor Centro',   'Yogurt fresa 1 L'),
  ('Proveedor Centro',   'Yogurt mora 1 L'),
  ('Distribuidora Demo', 'Dulce de leche 200 g'),
  ('Distribuidora Demo', 'Dulce de leche 5 kg'),
  ('Distribuidora Demo', 'Fruta confitada 1 kg')
) AS v(prov, prod)
JOIN proveedores pv ON lower(btrim(pv.nombre)) = lower(v.prov) AND pv.activo
JOIN productos pr ON pr.nombre = v.prod
ON CONFLICT DO NOTHING;
