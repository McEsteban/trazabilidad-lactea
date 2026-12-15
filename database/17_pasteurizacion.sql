-- 17 · PASTEURIZATION sheet
-- Data the sheet asks for: date, incoming lots with the weight of each and the total going out.
-- The form code is provisional (F-PAS) (change it here if the plant uses another one).
-- Can be repeated without problems.
INSERT INTO procesos (codigo, nombre, version_formulario)
VALUES ('F-PAS', 'Pasteurization', 'V1 provisional')
ON CONFLICT (codigo) DO NOTHING;

ALTER TABLE registros_produccion DROP CONSTRAINT IF EXISTS registros_produccion_formulario_check;
ALTER TABLE registros_produccion ADD CONSTRAINT registros_produccion_formulario_check
  CHECK (formulario IN ('F-FRA','F-EMP','F-ANA','F-PAN','F-AHU','F-DES-E','F-DES-S','F-PAS'));

UPDATE tipos_produccion SET formulario = 'F-PAS', proceso_codigo = 'F-PAS' WHERE etiqueta = 'Pasteurization';
