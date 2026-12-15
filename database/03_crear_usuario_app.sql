-- ============================================================
-- Dairy Traceability · Database user for the backend
-- Run ONCE only, connected as a superuser (postgres)
-- ============================================================

-- Create the database (if it does not exist)
-- CREATE DATABASE trazabilidad;

-- Create the application user
DO $$
BEGIN
   IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'traza_app') THEN
      CREATE ROLE traza_app WITH LOGIN PASSWORD 'traza_dev';
   END IF;
END
$$;

-- Grant it permissions on all tables and sequences
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO traza_app;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO traza_app;

-- So it also has permissions on tables created in the future
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL PRIVILEGES ON TABLES TO traza_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL PRIVILEGES ON SEQUENCES TO traza_app;
