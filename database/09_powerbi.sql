-- ============================================================
-- Dairy Traceability · Data for Power BI
-- Repeatable: can be run several times without losing data. Run after 08.
--  1) Control chart constants (X-bar and R)
--  2) vista_carta_control: one row per product, test and day, with mean, range and limits
--  3) Read-only user for Power BI (traza_bi)
-- ============================================================

-- 1) Statistical constants for subgroups of size n = 2 to 10
CREATE TABLE IF NOT EXISTS constantes_spc (
    n  INT PRIMARY KEY,
    a2 NUMERIC(6,3) NOT NULL,
    d3 NUMERIC(6,3) NOT NULL,
    d4 NUMERIC(6,3) NOT NULL
);
INSERT INTO constantes_spc (n, a2, d3, d4) VALUES
    (2, 1.880, 0.000, 3.267), (3, 1.023, 0.000, 2.574), (4, 0.729, 0.000, 2.282),
    (5, 0.577, 0.000, 2.114), (6, 0.483, 0.000, 2.004), (7, 0.419, 0.076, 1.924),
    (8, 0.373, 0.136, 1.864), (9, 0.337, 0.184, 1.816), (10, 0.308, 0.223, 1.777)
ON CONFLICT (n) DO NOTHING;

-- 2) Control charts. Subgroup = every measurement of one product and one test on the same day.
--    Center line = mean of the daily means; limits = X-bar ± A2·R-bar; R chart with D3 and D4.
--    Single-sample subgroups have no range: they come out with empty limits.
--    "datos_suficientes" is TRUE when there are at least 20 subgroups of 2 or more samples (the usual rule for setting limits).
CREATE OR REPLACE VIEW vista_carta_control AS
WITH sub AS (
    SELECT producto, prueba, MAX(unidad) AS unidad, fecha_registro::date AS fecha,
           COUNT(valor)::int AS n, AVG(valor) AS xbar,
           MAX(valor) - MIN(valor) AS r,
           MAX(valor_min) AS especificacion_min, MAX(valor_max) AS especificacion_max
    FROM vista_laboratorio_detalle
    WHERE tipo = 'numerica' AND valor IS NOT NULL
    GROUP BY producto, prueba, fecha_registro::date
), gen AS (
    SELECT producto, prueba, AVG(xbar) AS x_doble_barra,
           AVG(r) FILTER (WHERE n >= 2) AS r_barra,
           COUNT(*) FILTER (WHERE n >= 2)::int AS subgrupos
    FROM sub GROUP BY producto, prueba
)
SELECT s.producto, s.prueba, s.unidad, s.fecha, s.n,
       ROUND(s.xbar, 3) AS x_barra, ROUND(s.r, 3) AS rango,
       ROUND(g.x_doble_barra, 3) AS linea_central,
       ROUND(g.x_doble_barra + c.a2 * g.r_barra, 3) AS lsc_x,
       ROUND(g.x_doble_barra - c.a2 * g.r_barra, 3) AS lic_x,
       ROUND(g.r_barra, 3) AS r_promedio,
       ROUND(c.d4 * g.r_barra, 3) AS lsc_r,
       ROUND(c.d3 * g.r_barra, 3) AS lic_r,
       s.especificacion_min, s.especificacion_max,
       (s.n >= 2 AND (s.xbar > g.x_doble_barra + c.a2 * g.r_barra
                      OR s.xbar < g.x_doble_barra - c.a2 * g.r_barra)) AS x_fuera_de_control,
       (s.n >= 2 AND (s.r > c.d4 * g.r_barra OR s.r < c.d3 * g.r_barra)) AS r_fuera_de_control,
       g.subgrupos, (g.subgrupos >= 20) AS datos_suficientes
FROM sub s
JOIN gen g ON g.producto = s.producto AND g.prueba = s.prueba
LEFT JOIN constantes_spc c ON c.n = LEAST(s.n, 10) AND s.n >= 2;

-- 3) Read-only user for Power BI. CHANGE the password before using it (ALTER ROLE traza_bi PASSWORD '...').
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'traza_bi') THEN
        CREATE ROLE traza_bi LOGIN PASSWORD 'cambiar_esta_clave';
    END IF;
END $$;
-- Connect permission on the current database, whatever its name (trazabilidad, trazabilidad_prueba, ...)
DO $$ BEGIN EXECUTE format('GRANT CONNECT ON DATABASE %I TO traza_bi', current_database()); END $$;
GRANT USAGE ON SCHEMA public TO traza_bi;
GRANT SELECT ON vista_laboratorio_detalle, vista_produccion_balance, vista_mediciones_detalle,
                vista_agentes_resumen, vista_carta_control TO traza_bi;
GRANT SELECT ON vista_carta_control TO traza_app;
