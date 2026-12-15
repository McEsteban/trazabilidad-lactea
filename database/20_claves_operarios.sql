-- ============================================================
-- Dairy Traceability · 20 · Operator authorization PINs
-- Each record is signed with the PIN of the operator who makes it (see backend/claves.py).
-- Only the scrypt hash of the PIN is stored, never the PIN itself.
-- Repeatable. Run after 19 (the installer runs the 12 security script at the end).
-- ============================================================
ALTER TABLE operarios ADD COLUMN IF NOT EXISTS clave_hash TEXT;
ALTER TABLE operarios ADD COLUMN IF NOT EXISTS clave_cambiada_en TIMESTAMP;

-- A valid hash has the format scrypt$N$r$p$salt$hash (or is empty: the operator has no PIN yet).
ALTER TABLE operarios DROP CONSTRAINT IF EXISTS operarios_clave_hash_formato;
ALTER TABLE operarios ADD CONSTRAINT operarios_clave_hash_formato
  CHECK (clave_hash IS NULL OR clave_hash ~ '^scrypt\$[0-9]+\$[0-9]+\$[0-9]+\$[0-9a-f]{32}\$[0-9a-f]{64}$');
