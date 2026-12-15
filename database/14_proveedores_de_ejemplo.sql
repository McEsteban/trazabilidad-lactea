-- 14 · Proveedores de EJEMPLO (ficticios) y qué productos trae cada uno. Se puede correr más de una vez.
-- No borra nada: los proveedores de prueba del script 02 se desactivan (así se conserva el historial).
BEGIN;

INSERT INTO proveedores (nombre, tipo_materia_prima, activo)
SELECT v.n, v.t, TRUE FROM (VALUES
  ('Proveedor Norte', 'Quesos (semiduro, mozzarella, cremoso, fresco y blando, pizzero)'),
  ('Proveedor Sur', 'Quesos (semiduro, turrialba, fresco y blando)'),
  ('Proveedor Este', 'Quesos (mozzarella, palmito, natilla, queso crema)'),
  ('Proveedor Oeste', 'Queso fresco y blando, mantequilla'),
  ('Proveedor Centro', 'Queso pizzero, yogurt'),
  ('Distribuidora Demo', 'Fruta confitada, dulce de leche')
) AS v(n, t)
WHERE NOT EXISTS (SELECT 1 FROM proveedores p WHERE lower(btrim(p.nombre)) = lower(v.n));

UPDATE proveedores SET activo = FALSE WHERE nombre LIKE 'Proveedor de prueba %';

INSERT INTO proveedor_productos (proveedor_id, producto_id)
SELECT pv.id, pr.id FROM (VALUES
  ('proveedor norte', 'cremoso'), ('proveedor norte', 'fresco y blando'), ('proveedor norte', 'fresco y blando para fundir'),
  ('proveedor norte', 'mozzarella'), ('proveedor norte', 'pizzero'), ('proveedor norte', 'semiduro'),
  ('proveedor sur', 'fresco y blando'), ('proveedor sur', 'semiduro'), ('proveedor sur', 'turrialba'),
  ('proveedor este', 'mozzarella'), ('proveedor este', 'natilla'), ('proveedor este', 'palmito'), ('proveedor este', 'queso crema'),
  ('proveedor oeste', 'fresco y blando'),
  ('proveedor centro', 'pizzero')
) AS v(prov, prod)
JOIN proveedores pv ON lower(btrim(pv.nombre)) = v.prov
JOIN productos pr ON lower(btrim(pr.nombre)) = v.prod
ON CONFLICT DO NOTHING;

COMMIT;
