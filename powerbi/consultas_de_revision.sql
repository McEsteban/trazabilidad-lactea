-- ============================================================
-- Dairy Traceability · Queries to review what is recorded and to connect Power BI
--
-- This is not an install script. In pgAdmin: right-click the "trazabilidad" database -> Query Tool,
-- paste ONE query at a time, select it and press F5 (if you run everything together you only see the last one).
-- Power BI connects to the VIEWS (vista_*), which already gather the data into a single table.
-- ============================================================

-- ---------- LABORATORIO ----------
-- 1) Latest analyses
SELECT a.id, a.fecha_registro, a.lote, p.nombre AS producto, a.tipo_muestra, a.resultado,
       prov.nombre AS proveedor, o.nombre AS analista
FROM analisis_laboratorio a
JOIN productos p ON p.id = a.producto_id
JOIN operarios o ON o.id = a.operario_id
LEFT JOIN proveedores prov ON prov.id = a.proveedor_id
ORDER BY a.fecha_registro DESC
LIMIT 20;

-- 2) Statistical summary per product and test (basis of the control charts)
SELECT producto, prueba, COUNT(*) AS n,
       ROUND(AVG(valor), 3)         AS promedio,
       ROUND(STDDEV_SAMP(valor), 3) AS desviacion,
       MIN(valor) AS minimo, MAX(valor) AS maximo,
       ROUND(100.0 * SUM(CASE WHEN dentro_rango = FALSE THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_fuera_de_rango
FROM vista_laboratorio_detalle
WHERE tipo = 'numerica' AND valor IS NOT NULL
GROUP BY producto, prueba
ORDER BY producto, prueba;

-- 3) Quality per supplier: analyses done and how many were non-conforming
SELECT proveedor, producto, COUNT(DISTINCT analisis_id) AS analisis,
       COUNT(DISTINCT analisis_id) FILTER (WHERE resultado = 'no_conforme') AS no_conformes
FROM vista_laboratorio_detalle
WHERE proveedor IS NOT NULL
GROUP BY proveedor, producto
ORDER BY proveedor, producto;

-- ---------- PRODUCTION ----------
-- 4) Mass balance per lot (raw material, product, trimmings, loss and leftover)
SELECT codigo_lote, formulario, fecha_elaboracion, producto, presentacion,
       mp_total_kg, pt_total_kg, recortes_total_kg, merma_kg, merma_pct, sobrante_kg
FROM vista_produccion_balance
ORDER BY fecha_elaboracion DESC, codigo_lote
LIMIT 30;

-- 5) Average loss per product and sheet
SELECT formulario, producto, COUNT(*) AS lotes,
       ROUND(AVG(merma_pct), 2) AS merma_promedio_pct, ROUND(SUM(merma_kg), 2) AS merma_total_kg
FROM vista_produccion_balance
WHERE merma_pct IS NOT NULL
GROUP BY formulario, producto
ORDER BY formulario, producto;

-- ---------- RECEIVING AND DISPATCH ----------
-- 6) Raw material lots with a balance
SELECT r.lote_mp, r.producto, r.cantidad AS recibido,
       r.cantidad - COALESCE((SELECT SUM(d.cantidad) FROM despachos_materia_prima d WHERE d.lote_mp = r.lote_mp), 0) AS saldo
FROM recepcion_materia_prima r
ORDER BY r.fecha_recepcion DESC;

-- 7) Sales per agent (dispatched minus what came back, only settled dispatches)
SELECT agente, COUNT(DISTINCT despacho_id) AS despachos,
       SUM(despachado) AS despachado, SUM(devuelto) AS devuelto, SUM(despachado) - SUM(devuelto) AS vendido
FROM vista_agentes_resumen v
WHERE EXISTS (SELECT 1 FROM movimientos r WHERE r.tipo = 'recepcion_agente' AND r.despacho_ref_id = v.despacho_id)
GROUP BY agente
ORDER BY agente;

-- 8) Inbound and outbound documents with driver and truck temperature
SELECT m.id, m.tipo, m.fecha_registro, COALESCE(p.nombre, a.nombre, m.destino) AS contraparte,
       m.chofer, m.hora_llegada, m.hora_salida, m.temperatura_camion
FROM movimientos m
LEFT JOIN proveedores p ON p.id = m.proveedor_id
LEFT JOIN agentes a ON a.id = m.agente_id
ORDER BY m.fecha_registro DESC
LIMIT 30;
