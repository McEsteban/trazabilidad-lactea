-- ============================================================
-- Dairy Traceability · Hide Classic Analog and Mozzarella Analog from Production
-- Analogs are raw material: they are not produced on these sheets.
-- They are hidden (not deleted): records already saved and their PDFs keep working.
-- Repeatable. Run after 14. Does not touch the catalog products.
-- ============================================================
ALTER TABLE tipos_produccion ADD COLUMN IF NOT EXISTS activo BOOLEAN NOT NULL DEFAULT TRUE;
UPDATE tipos_produccion SET activo = FALSE WHERE etiqueta IN ('Classic Analog','Mozzarella Analog');
SELECT etiqueta, area, activo FROM tipos_produccion ORDER BY orden;
