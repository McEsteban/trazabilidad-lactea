-- ============================================================
-- Trazabilidad Láctea · 12_seguridad.sql  (repetible)
-- Capas de protección de los datos. Ejecutar como postgres (pgAdmin → Query Tool sobre la base trazabilidad).
--   Capa 1: la app (traza_app) solo puede LEER e INSERTAR. No puede borrar ni modificar registros,
--           ni vaciar tablas, ni crear o eliminar tablas.
--   Capa 2: los registros de calidad y producción no se pueden modificar ni borrar ni vaciar con SQL,
--           aunque alguien entre con otro usuario por accidente (trigger de protección).
--   Capa 3: Power BI (traza_bi) solo lee la vista del tablero.
-- Para corregir un dato a propósito (solo el administrador de la base de datos), en la misma sesión:
--     SET traza.permitir_correccion = 'on';   -- ...hacer la corrección...   RESET traza.permitir_correccion;
-- ============================================================

-- ---------- Capa 1: permisos mínimos para la app ----------
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM traza_app;
REVOKE CREATE ON SCHEMA public FROM traza_app;
GRANT USAGE ON SCHEMA public TO traza_app;
GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA public TO traza_app;
-- Lo único que la app modifica: activar/desactivar operarios, proveedores y agentes
GRANT UPDATE ON operarios, proveedores, agentes TO traza_app;
-- Lo único que la app borra: listas de configuración (áreas de un operario, productos de un proveedor, catálogo de una hoja)
GRANT DELETE ON operario_areas, proveedor_productos, tipo_produccion_catalogo TO traza_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO traza_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON TABLES FROM traza_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT ON TABLES TO traza_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO traza_app;
-- Límite de tiempo por consulta (una consulta atascada no bloquea a los demás)
ALTER ROLE traza_app SET statement_timeout = '30s';
ALTER ROLE traza_app SET idle_in_transaction_session_timeout = '30s';

-- ---------- Capa 2: registros inmutables ----------
CREATE OR REPLACE FUNCTION proteger_registro() RETURNS trigger AS $$
BEGIN
    IF current_setting('traza.permitir_correccion', true) = 'on' THEN
        IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
        RETURN NEW;
    END IF;
    RAISE EXCEPTION 'Los registros de calidad y producción no se pueden % (tabla %). Si necesita corregir un dato, avise al administrador.',
        CASE TG_OP WHEN 'DELETE' THEN 'borrar' WHEN 'UPDATE' THEN 'modificar' ELSE 'vaciar' END, TG_TABLE_NAME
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

-- ---------- Capa 3: Power BI solo lee las vistas ----------
-- (Solo si el usuario traza_bi existe; lo crea 09_powerbi.sql. Si lo crea después, vuelva a correr este script.)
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
        RAISE NOTICE 'El usuario traza_bi no existe todavía: se omite la capa de Power BI.';
    END IF;
END $$;
