-- 19 · Control charts with a fixed subgroup size. Repeatable: only replaces the view, does not touch data. Run after 09.
--
-- Before (09) the A2, D3 and D4 constants came from each day's n, and the limits went up and down from day to day.
-- Now each product and test uses a single n: the most frequent among its subgroups of 2 or more samples
-- (on a tie, the smaller one, which gives wider limits), capped at 10 like the constantes_spc table.
-- So lsc_x, lic_x, lsc_r and lic_r are straight lines, also on days with a single sample.
-- R-bar (r_promedio) is computed only with the days that have exactly that n, so it matches the
-- A2, D3 and D4 constants used (a day with more samples tends to give a larger range).
-- The columns are the same and in the same order (Power BI uses them by name); n_carta is added at the end.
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
           COUNT(*) FILTER (WHERE n >= 2)::int AS subgrupos,
           MODE() WITHIN GROUP (ORDER BY n) FILTER (WHERE n >= 2) AS n_frecuente
    FROM sub GROUP BY producto, prueba
), gen_n AS (
    SELECT g.*, CASE WHEN g.n_frecuente IS NOT NULL THEN LEAST(g.n_frecuente, 10) END AS n_carta,
           (SELECT AVG(x.r) FROM sub x
             WHERE x.producto = g.producto AND x.prueba = g.prueba AND x.n = g.n_frecuente) AS r_barra
    FROM gen g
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
       g.subgrupos, (g.subgrupos >= 20) AS datos_suficientes,
       g.n_carta
FROM sub s
JOIN gen_n g ON g.producto = s.producto AND g.prueba = s.prueba
LEFT JOIN constantes_spc c ON c.n = g.n_carta;

GRANT SELECT ON vista_carta_control TO traza_app;
