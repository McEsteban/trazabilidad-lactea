-- 19 · Cartas de control con tamaño de subgrupo fijo. Repetible: solo reemplaza la vista, no toca datos. Correr después del 09.
--
-- Antes (09) las constantes A2, D3 y D4 salían del n de cada día, y los límites subían y bajaban de un día a otro.
-- Ahora cada producto y prueba usa un solo n: el más frecuente entre sus subgrupos de 2 o más muestras
-- (si hay empate, el menor, que da límites más anchos), con tope de 10 como la tabla constantes_spc.
-- Así lsc_x, lic_x, lsc_r y lic_r son líneas rectas, también en los días con una sola muestra.
-- R-barra (r_promedio) se calcula solo con los días que tienen exactamente ese n, para que coincida con las
-- constantes A2, D3 y D4 que se usan (un día con más muestras tiende a dar un rango mayor).
-- Las columnas son las mismas y en el mismo orden (Power BI las usa por nombre); se agrega n_carta al final.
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
