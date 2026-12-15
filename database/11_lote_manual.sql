-- ============================================================
-- Dairy Traceability · Lot typed by hand (Classic Analog)
-- Classic Analog does not have a code in the coding catalog yet, so the operator types the lot (10 digits) on the numeric keypad.
-- Repeatable. Run after 10. When the company provides the Classic Analog code, it is added to the catalog and this flag is turned off:
--   UPDATE tipos_produccion SET lote_manual = FALSE WHERE etiqueta = 'Classic Analog';
-- ============================================================
ALTER TABLE tipos_produccion ADD COLUMN IF NOT EXISTS lote_manual BOOLEAN NOT NULL DEFAULT FALSE;
UPDATE tipos_produccion SET lote_manual = TRUE WHERE etiqueta = 'Classic Analog'
  AND NOT EXISTS (SELECT 1 FROM tipo_produccion_catalogo WHERE tipo_etiqueta = 'Classic Analog');
