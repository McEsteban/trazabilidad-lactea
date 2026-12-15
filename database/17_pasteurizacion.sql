-- 17 · Hoja de PASTEURIZACIÓN
-- Datos que pide la hoja: fecha, lotes que entran con el peso de cada uno y el total que sale.
-- El código del formulario es provisional (F-PAS) (se cambia aquí si la planta usa otro).
-- Se puede repetir sin problema.
INSERT INTO procesos (codigo, nombre, version_formulario)
VALUES ('F-PAS', 'Pasteurización', 'V1 provisional')
ON CONFLICT (codigo) DO NOTHING;

ALTER TABLE registros_produccion DROP CONSTRAINT IF EXISTS registros_produccion_formulario_check;
ALTER TABLE registros_produccion ADD CONSTRAINT registros_produccion_formulario_check
  CHECK (formulario IN ('F-FRA','F-EMP','F-ANA','F-PAN','F-AHU','F-DES-E','F-DES-S','F-PAS'));

UPDATE tipos_produccion SET formulario = 'F-PAS', proceso_codigo = 'F-PAS' WHERE etiqueta = 'Pasteurización';
