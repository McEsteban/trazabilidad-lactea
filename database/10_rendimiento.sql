-- ============================================================
-- Dairy Traceability · Indexes so the app stays fast once there are months of records
-- Repeatable (IF NOT EXISTS). Run after 09.
-- ============================================================
CREATE INDEX IF NOT EXISTS idx_lotes_codigo      ON lotes_produccion (codigo_lote text_pattern_ops);
CREATE INDEX IF NOT EXISTS idx_registros_lote    ON registros_produccion (formulario, lote_id);
CREATE INDEX IF NOT EXISTS idx_analisis_fecha    ON analisis_laboratorio (fecha_registro DESC);
CREATE INDEX IF NOT EXISTS idx_recepcion_fecha   ON recepcion_materia_prima (fecha_recepcion DESC);
CREATE INDEX IF NOT EXISTS idx_mov_fecha         ON movimientos (fecha_registro DESC);
CREATE INDEX IF NOT EXISTS idx_mov_ref           ON movimientos (despacho_ref_id) WHERE despacho_ref_id IS NOT NULL;
ANALYZE;
