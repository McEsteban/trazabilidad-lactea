-- ============================================================
-- Trazabilidad Láctea · Datos para Power BI
-- Repetible: se puede correr varias veces sin perder datos. Correr después del 08.
--  1) Constantes de las cartas de control (X-barra y R)
--  2) vista_carta_control: un renglón por producto, prueba y día, con promedio, rango y límites
--  3) Usuario de solo lectura para Power BI (traza_bi)
-- ============================================================

-- 1) Constantes estadísticas para subgrupos de tamaño n = 2 a 10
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

-- 2) Cartas de control. Subgrupo = todas las mediciones de un producto y una prueba en el mismo día.
--    Línea central = promedio de los promedios diarios; límites = X-barra ± A2·R-barra; carta R con D3 y D4.
--    Los subgrupos de una sola muestra no tienen rango: salen con los límites vacíos.
--    "datos_suficientes" es TRUE cuando hay al menos 20 subgrupos de 2 o más muestras (criterio usual para fijar límites).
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

-- 3) Usuario de solo lectura para Power BI. CAMBIE la clave antes de usarlo (ALTER ROLE traza_bi PASSWORD '...').
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'traza_bi') THEN
        CREATE ROLE traza_bi LOGIN PASSWORD 'cambiar_esta_clave';
    END IF;
END $$;
-- Permiso de conexión sobre la base actual, sea cual sea su nombre (trazabilidad, trazabilidad_prueba, ...)
DO $$ BEGIN EXECUTE format('GRANT CONNECT ON DATABASE %I TO traza_bi', current_database()); END $$;
GRANT USAGE ON SCHEMA public TO traza_bi;
GRANT SELECT ON vista_laboratorio_detalle, vista_produccion_balance, vista_mediciones_detalle,
                vista_agentes_resumen, vista_carta_control TO traza_bi;
GRANT SELECT ON vista_carta_control TO traza_app;
