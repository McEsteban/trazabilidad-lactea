-- ============================================================
-- Trazabilidad Láctea · Usuario de base de datos para el backend
-- Ejecutar UNA sola vez, conectado como superusuario (postgres)
-- ============================================================

-- Crear la base de datos (si no existe)
-- CREATE DATABASE trazabilidad;

-- Crear el usuario de la aplicación
DO $$
BEGIN
   IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'traza_app') THEN
      CREATE ROLE traza_app WITH LOGIN PASSWORD 'traza_dev';
   END IF;
END
$$;

-- Darle permisos sobre todas las tablas y secuencias
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO traza_app;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO traza_app;

-- Para que también tenga permisos sobre tablas que se creen en el futuro
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL PRIVILEGES ON TABLES TO traza_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL PRIVILEGES ON SEQUENCES TO traza_app;
