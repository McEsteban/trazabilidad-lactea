-- ============================================================
-- Trazabilidad Láctea · Índices para que la app siga rápida cuando haya meses de registros
-- Repetible (IF NOT EXISTS). Correr después del 09.
-- ============================================================
CREATE INDEX IF NOT EXISTS idx_lotes_codigo      ON lotes_produccion (codigo_lote text_pattern_ops);
CREATE INDEX IF NOT EXISTS idx_registros_lote    ON registros_produccion (formulario, lote_id);
CREATE INDEX IF NOT EXISTS idx_analisis_fecha    ON analisis_laboratorio (fecha_registro DESC);
CREATE INDEX IF NOT EXISTS idx_recepcion_fecha   ON recepcion_materia_prima (fecha_recepcion DESC);
CREATE INDEX IF NOT EXISTS idx_mov_fecha         ON movimientos (fecha_registro DESC);
CREATE INDEX IF NOT EXISTS idx_mov_ref           ON movimientos (despacho_ref_id) WHERE despacho_ref_id IS NOT NULL;
ANALYZE;
