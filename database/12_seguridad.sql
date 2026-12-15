-- ============================================================
-- Dairy Traceability · 12_seguridad.sql  (repeatable)
-- Data protection layers. Run as postgres (pgAdmin → Query Tool on the trazabilidad database).
--   Layer 1: the app (traza_app) can only READ and INSERT. It cannot delete or modify records,
--           empty tables, or create or drop tables.
--   Layer 2: quality and production records cannot be modified, deleted or emptied with SQL,
--           even if someone logs in with another user by mistake (protection trigger).
--   Layer 3: Power BI (traza_bi) only reads the dashboard view.
-- To correct a value on purpose (database administrator only), in the same session:
--     SET traza.permitir_correccion = 'on';   -- ...make the correction...   RESET traza.permitir_correccion;
-- ============================================================

-- ---------- Layer 1: minimum permissions for the app ----------
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM traza_app;
REVOKE CREATE ON SCHEMA public FROM traza_app;
GRANT USAGE ON SCHEMA public TO traza_app;
GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA public TO traza_app;
-- The only things the app modifies: activating/deactivating operators, suppliers and agents
GRANT UPDATE ON operarios, proveedores, agentes TO traza_app;
-- The only things the app deletes: settings lists (an operator's areas, a supplier's products, a sheet's catalog)
GRANT DELETE ON operario_areas, proveedor_productos, tipo_produccion_catalogo TO traza_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO traza_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON TABLES FROM traza_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT ON TABLES TO traza_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO traza_app;
-- Time limit per query (a stuck query does not block everyone else)
ALTER ROLE traza_app SET statement_timeout = '30s';
ALTER ROLE traza_app SET idle_in_transaction_session_timeout = '30s';

-- ---------- Layer 2: immutable records ----------
CREATE OR REPLACE FUNCTION proteger_registro() RETURNS trigger AS $$
BEGIN
    IF current_setting('traza.permitir_correccion', true) = 'on' THEN
        IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
        RETURN NEW;
    END IF;
    RAISE EXCEPTION 'Quality and production records cannot be % (table %). If a value needs correcting, tell the administrator.',
        CASE TG_OP WHEN 'DELETE' THEN 'deleted' WHEN 'UPDATE' THEN 'modified' ELSE 'emptied' END, TG_TABLE_NAME
        USING ERRCODE = 'insufficient_privilege';
END;
$$ LANGUAGE plpgsql;

DO $$
DECLARE t text;
BEGIN
    FOREACH t IN ARRAY ARRAY['movimientos','movimiento_lineas','analisis_laboratorio','analisis_lab_detalle','lotes_produccion',
                              'registros_produccion','registro_prod_lineas','recepcion_materia_prima','recepcion_mp_caracteristicas',
                              'despachos_materia_prima','mediciones']
    LOOP
        EXECUTE format('DROP TRIGGER IF EXISTS tg_proteger_fila ON %I', t);
        EXECUTE format('CREATE TRIGGER tg_proteger_fila BEFORE UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION proteger_registro()', t);
        EXECUTE format('DROP TRIGGER IF EXISTS tg_proteger_vaciado ON %I', t);
        EXECUTE format('CREATE TRIGGER tg_proteger_vaciado BEFORE TRUNCATE ON %I FOR EACH STATEMENT EXECUTE FUNCTION proteger_registro()', t);
    END LOOP;
END $$;

-- ---------- Layer 3: Power BI only reads the views ----------
-- (Only if the traza_bi user exists; 09_powerbi.sql creates it. If it is created later, run this script again.)
DO $$
DECLARE v text;
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'traza_bi') THEN
        EXECUTE 'REVOKE ALL ON ALL TABLES IN SCHEMA public FROM traza_bi';
        FOREACH v IN ARRAY ARRAY['vista_laboratorio_detalle','vista_produccion_balance','vista_mediciones_detalle','vista_agentes_resumen','vista_carta_control']
        LOOP
            IF to_regclass('public.' || v) IS NOT NULL THEN EXECUTE format('GRANT SELECT ON %I TO traza_bi', v); END IF;
        END LOOP;
    ELSE
        RAISE NOTICE 'The traza_bi user does not exist yet: the Power BI layer is skipped.';
    END IF;
END $$;
