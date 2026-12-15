-- ============================================================
-- Trazabilidad Láctea · Lote digitado a mano (Análogo Clásico)
-- Análogo Clásico todavía no tiene código en catálogo de codificación, así que el operario digita el lote (10 números) con el teclado numérico.
-- Repetible. Correr después del 10. Cuando la empresa dé el código del Análogo Clásico, se agrega al catálogo y se apaga esta marca:
--   UPDATE tipos_produccion SET lote_manual = FALSE WHERE etiqueta = 'Análogo Clásico';
-- ============================================================
ALTER TABLE tipos_produccion ADD COLUMN IF NOT EXISTS lote_manual BOOLEAN NOT NULL DEFAULT FALSE;
UPDATE tipos_produccion SET lote_manual = TRUE WHERE etiqueta = 'Análogo Clásico'
  AND NOT EXISTS (SELECT 1 FROM tipo_produccion_catalogo WHERE tipo_etiqueta = 'Análogo Clásico');
