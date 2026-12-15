-- ============================================================
-- Trazabilidad Láctea · 20 · Claves de autorización (PIN) de los operarios
-- Cada registro se firma con la clave del operario que lo hace (ver backend/claves.py).
-- Solo se guarda la huella scrypt de la clave, nunca la clave.
-- Repetible. Correr después del 19 (el instalador corre el 12 de seguridad al final).
-- ============================================================
ALTER TABLE operarios ADD COLUMN IF NOT EXISTS clave_hash TEXT;
ALTER TABLE operarios ADD COLUMN IF NOT EXISTS clave_cambiada_en TIMESTAMP;

-- Una huella válida tiene el formato scrypt$N$r$p$sal$hash (o está vacía: el operario todavía no tiene clave).
ALTER TABLE operarios DROP CONSTRAINT IF EXISTS operarios_clave_hash_formato;
ALTER TABLE operarios ADD CONSTRAINT operarios_clave_hash_formato
  CHECK (clave_hash IS NULL OR clave_hash ~ '^scrypt\$[0-9]+\$[0-9]+\$[0-9]+\$[0-9a-f]{32}\$[0-9a-f]{64}$');
