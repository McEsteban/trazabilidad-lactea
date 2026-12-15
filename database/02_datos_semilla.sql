--
-- Dairy Traceability · Seed data (all fictitious)
-- Version adjusted to run from pgAdmin (Query Tool), not from psql.
-- Changes from the original dump:
--   1. The \restrict / \unrestrict line was removed (they are psql commands, not valid SQL).
--   2. COPY ... FROM stdin was replaced by INSERT INTO (COPY FROM stdin only works in psql).
--   3. A TRUNCATE was added before each INSERT to avoid primary key clashes.
--   4. A safeguard was added: if the database already has records, the script stops without deleting anything.
--

-- ============================================================
-- SAFEGUARD: this script uses TRUNCATE ... CASCADE and WOULD DELETE data already recorded.
-- It is only meant for a NEW database. If any of these tables already has records, it stops without touching anything.
-- ============================================================
DO $$
DECLARE t text; n bigint;
BEGIN
  FOREACH t IN ARRAY ARRAY['lotes_produccion', 'mediciones', 'alertas', 'analisis_laboratorio',
                           'registros_produccion', 'movimientos', 'despachos_materia_prima', 'recepcion_materia_prima'] LOOP
    IF to_regclass('public.' || t) IS NOT NULL THEN
      EXECUTE format('SELECT count(*) FROM public.%I', t) INTO n;
      IF n > 0 THEN
        RAISE EXCEPTION 'Nothing was run: table % already has % records and this script would delete them.', t, n;
      END IF;
    END IF;
  END LOOP;
END $$;

-- ============================================================
-- Operarios
-- ============================================================
TRUNCATE TABLE public.operarios RESTART IDENTITY CASCADE;

INSERT INTO public.operarios (id, nombre, puesto, activo, creado_en) VALUES
(1, 'Ana Rojas', 'Laboratory analyst', true, '2026-09-11 08:53:52.065225'),
(34, 'Luis Pérez', 'Receiving supervisor', true, '2026-09-14 18:30:49.535632'),
(35, 'María Solano', 'Laboratory analyst', true, '2026-09-14 18:30:49.535632');

-- ============================================================
-- Procesos
-- ============================================================
TRUNCATE TABLE public.procesos RESTART IDENTITY CASCADE;

INSERT INTO public.procesos (id, codigo, nombre, descripcion, version_formulario, activo) VALUES
(1, 'F-EMP', 'Cheese packaging and processing', NULL, 'V1', true),
(2, 'F-PAN', 'Bakery cheese production', NULL, 'V1', true),
(3, 'F-ANA', 'Analog production', NULL, 'V1', true),
(4, 'F-DES', 'Dehydrated cheese production', NULL, 'V1', true),
(5, 'F-DES-E', 'Product into dehydration', NULL, 'V1', true),
(6, 'F-DES-S', 'Dehydrated product out', NULL, 'V1', true),
(7, 'F-AHU', 'Smoked cheese production', NULL, 'V1', true),
(8, 'F-FRA', 'Portioning', NULL, 'V1', true),
(9, 'F-REP', 'Product for rework', NULL, 'V1', true),
(10, 'F-MOV', 'Product movement', NULL, 'V1', true);

-- ============================================================
-- Proveedores
-- ============================================================
TRUNCATE TABLE public.proveedores RESTART IDENTITY CASCADE;

INSERT INTO public.proveedores (id, nombre, tipo_materia_prima, activo, creado_en) VALUES
(1, 'Test supplier 1', 'Protein base', true, '2026-09-11 08:53:52.063756'),
(34, 'Test supplier 2', 'Protein base', true, '2026-09-14 18:30:13.714944'),
(35, 'Test supplier 3', 'Protein base', true, '2026-09-14 18:30:13.713944');

-- ============================================================
-- Raw material receiving
-- ============================================================
TRUNCATE TABLE public.recepcion_materia_prima RESTART IDENTITY CASCADE;

-- (No sample raw material lots: real lots are recorded from the Receiving tab.)

-- ============================================================
-- Control variables
-- ============================================================
TRUNCATE TABLE public.variables_control RESTART IDENTITY CASCADE;

INSERT INTO public.variables_control (id, proceso_id, nombre, categoria, tipo_dato, unidad, valor_min, valor_max, objetivo_cep, fuente, confirmado, activo) VALUES
(1, 1, 'Packaging room temperature', 'inocuidad', 'numerico', '°C', 2.000, 8.000, 'Room temperature logged periodically (cold chain)', 'Example', false, true),
(2, 1, 'Packed sample weight', 'calidad', 'numerico', 'g', 490.000, 515.000, 'X-bar charts of weights from random sampling (example: 500 g)', 'Example', false, true),
(3, 1, 'Packaging loss percentage', 'productividad', 'numerico', '%', NULL, NULL, 'Daily control of kg of wasted plastic and % of trimmings (scrap)', 'Example', false, true),
(4, 2, 'Pasteurization heat curve', 'inocuidad', 'numerico', '°C', NULL, NULL, 'Continuous time/temperature log of the heat treatment', 'Example', false, true),
(5, 2, 'End-of-line pH', 'calidad', 'numerico', '', NULL, NULL, 'Exact pH at end of line; chart lot-to-lot consistency', 'Example', false, true),
(6, 2, 'Final moisture (moisture analyzer)', 'calidad', 'numerico', '%', NULL, NULL, 'Moisture percentage by moisture analyzer at end of line', 'Example', false, true),
(7, 2, 'Mass yield (kg curd / 100 L milk)', 'productividad', 'numerico', 'kg/100L', NULL, NULL, 'Kg of curd obtained per 100 liters of milk processed', 'Example', false, true),
(8, 3, 'pH — finished product', 'calidad', 'numerico', '', 5.200, 5.900, 'Illustrative range for the finished product', 'Example', false, true),
(9, 3, 'pH — during cooking', 'calidad', 'numerico', '', 5.000, 5.600, 'Intermediate control point (example)', 'Example', false, true),
(10, 3, 'Moisture', 'calidad', 'numerico', '%', 44.000, 55.000, NULL, 'Example', false, true),
(11, 3, 'Melt (oven test)', 'calidad', 'numerico', 'level', 3.000, 5.000, NULL, 'Example', false, true),
(12, 3, 'Stretch', 'calidad', 'numerico', 'cm', 8.000, 30.000, NULL, 'Example', false, true),
(13, 3, 'Browning', 'calidad', 'numerico', 'level', 1.000, 3.000, NULL, 'Example', false, true),
(14, 3, 'Kettle cooking temperature', 'inocuidad', 'numerico', '°C', NULL, NULL, 'Thermal lethality validation', 'Example', false, true),
(15, 4, 'Water activity (aw)', 'inocuidad', 'numerico', 'aw', NULL, NULL, 'Keep aw low to inhibit molds and pathogens (indirect calculation via moisture)', 'Example', false, true),
(16, 4, 'Initial and final moisture', 'calidad', 'numerico', '%', NULL, NULL, 'Record initial and final moisture to assess uniformity and avoid oxidative rancidity', 'Example', false, true),
(17, 4, 'Drying time per lot', 'productividad', 'numerico', 'hours', NULL, NULL, 'Exact drying time and associated energy use', 'Example', false, true),
(18, 5, 'Dock temperature (receiving)', 'inocuidad', 'numerico', '°C', NULL, NULL, 'Block temperature at receiving', 'Example', false, true),
(19, 5, 'Incoming raw material pH', 'calidad', 'numerico', '', NULL, NULL, 'Numeric pH of incoming raw material or rework', 'Example', false, true),
(20, 5, 'Incoming raw material moisture', 'calidad', 'numerico', '%', NULL, NULL, 'Numeric moisture of incoming raw material or rework', 'Example', false, true),
(21, 5, 'Incoming gross weight and tare', 'productividad', 'numerico', 'kg', NULL, NULL, 'Incoming mass balance', 'Example', false, true),
(22, 6, 'Salmonella spp. (release)', 'inocuidad', 'booleano', 'Absence/25g', NULL, NULL, NULL, 'RTCA 67.04.50:17', false, true),
(23, 6, 'Listeria monocytogenes (release)', 'inocuidad', 'booleano', 'Absence/25g', NULL, NULL, NULL, 'RTCA 67.04.50:17', false, true),
(24, 6, 'Final moisture (output)', 'calidad', 'numerico', '%', NULL, NULL, 'Chart residual moisture for trends and long-term stability', 'Example', false, true),
(25, 6, 'Net weight recovered', 'productividad', 'numerico', 'kg', NULL, NULL, '% moisture reduction = net weight out / net weight in', 'Example', false, true),
(26, 7, 'Chamber relative humidity', 'inocuidad', 'numerico', '%', NULL, NULL, 'Monitor to avoid condensation/dripping onto the product', 'Example', false, true),
(27, 7, 'Browning level (color scale)', 'calidad', 'numerico', 'level', NULL, NULL, 'Numbered scale to standardize rind browning', 'Example', false, true),
(28, 7, 'Smoking weight loss', 'productividad', 'numerico', '%', NULL, NULL, 'Weight before/after smoking to chart thermal loss', 'Example', false, true),
(29, 8, 'Cutting room temperature', 'inocuidad', 'numerico', '°C', NULL, NULL, 'Numeric traceability to avoid product sweating', 'Example', false, true),
(30, 8, 'Cut portion weight', 'calidad', 'numerico', 'g', NULL, NULL, 'X-bar and R charts of exact cut portion weights', 'Example', false, true),
(31, 8, 'Portioning speed and scrap', 'productividad', 'numerico', 'portions/min', NULL, NULL, 'Portions per minute and weight of leftover trimmings', 'Example', false, true),
(32, 9, 'Quarantine storage temperature', 'inocuidad', 'numerico', '°C', NULL, NULL, 'Temperature log of held product', 'Example', false, true),
(33, 9, 'Source defect value (pH/moisture)', 'calidad', 'numerico', '', NULL, NULL, 'Defect traceability: exact numeric value (e.g. an out-of-range pH) that caused the rework', 'Example', false, true),
(34, 9, 'Rework rate', 'productividad', 'numerico', '%', NULL, NULL, '% of rework volume versus total daily production', 'Example', false, true),
(35, 10, 'Cold chain temperature', 'inocuidad', 'numerico', '°C', 0.000, 4.000, 'Continuous datalogger monitoring in warehouses and trucks', 'Example', false, true),
(36, 10, 'Days in inventory (FIFO rotation)', 'calidad', 'numerico', 'days', NULL, NULL, 'Rotation index: time a lot stays in inventory', 'Example', false, true),
(37, 10, 'Dispatch operating time', 'productividad', 'numerico', 'min', NULL, NULL, '% of discrepancies between physical and system inventory', 'Example', false, true);

-- ============================================================
-- Update the sequences (so the next auto-increment id
-- continues after the last id inserted manually above)
-- ============================================================
SELECT pg_catalog.setval('public.operarios_id_seq', 35, true);
SELECT pg_catalog.setval('public.procesos_id_seq', 33, true);
SELECT pg_catalog.setval('public.proveedores_id_seq', 35, true);
SELECT pg_catalog.setval('public.recepcion_materia_prima_id_seq', 3, true);
SELECT pg_catalog.setval('public.variables_control_id_seq', 66, true);
