-- ============================================================
-- Trazabilidad Láctea · Ocultar Análogo Clásico y Análogo Mozzarella de Producción
-- Los análogos son materia prima: no se producen en estas hojas.
-- Se ocultan (no se borran): los registros ya guardados y sus PDF siguen funcionando.
-- Repetible. Correr después del 14. No toca los productos del catálogo.
-- ============================================================
ALTER TABLE tipos_produccion ADD COLUMN IF NOT EXISTS activo BOOLEAN NOT NULL DEFAULT TRUE;
UPDATE tipos_produccion SET activo = FALSE WHERE etiqueta IN ('Análogo Clásico','Análogo Mozzarella');
SELECT etiqueta, area, activo FROM tipos_produccion ORDER BY orden;
