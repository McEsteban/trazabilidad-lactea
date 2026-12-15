--
-- Trazabilidad Láctea · Datos semilla (todos ficticios)
-- Versión corregida para correr desde pgAdmin (Query Tool), no desde psql.
-- Cambios respecto al dump original:
--   1. Se quitó la línea \restrict / \unrestrict (son comandos de psql, no SQL válido).
--   2. Se cambió COPY ... FROM stdin por INSERT INTO (COPY FROM stdin solo funciona en psql).
--   3. Se agregó TRUNCATE antes de cada INSERT para evitar choques con las llaves primarias.
--   4. Se agregó una protección: si la base ya tiene registros, el script se detiene sin borrar nada.
--

-- ============================================================
-- PROTECCIÓN: este script usa TRUNCATE ... CASCADE y BORRARÍA los datos ya registrados.
-- Solo sirve para una base NUEVA. Si alguna de estas tablas ya tiene registros, se detiene sin tocar nada.
-- ============================================================
DO $$
DECLARE t text; n bigint;
BEGIN
  FOREACH t IN ARRAY ARRAY['lotes_produccion', 'mediciones', 'alertas', 'analisis_laboratorio',
                           'registros_produccion', 'movimientos', 'despachos_materia_prima', 'recepcion_materia_prima'] LOOP
    IF to_regclass('public.' || t) IS NOT NULL THEN
      EXECUTE format('SELECT count(*) FROM public.%I', t) INTO n;
      IF n > 0 THEN
        RAISE EXCEPTION 'No se ejecutó nada: la tabla % ya tiene % registros y este script los borraría.', t, n;
      END IF;
    END IF;
  END LOOP;
END $$;

-- ============================================================
-- Operarios
-- ============================================================
TRUNCATE TABLE public.operarios RESTART IDENTITY CASCADE;

INSERT INTO public.operarios (id, nombre, puesto, activo, creado_en) VALUES
(1, 'Ana Rojas', 'Analista de laboratorio', true, '2026-09-11 08:53:52.065225'),
(34, 'Luis Pérez', 'Encargado de recepción', true, '2026-09-14 18:30:49.535632'),
(35, 'María Solano', 'Analista de laboratorio', true, '2026-09-14 18:30:49.535632');

-- ============================================================
-- Procesos
-- ============================================================
TRUNCATE TABLE public.procesos RESTART IDENTITY CASCADE;

INSERT INTO public.procesos (id, codigo, nombre, descripcion, version_formulario, activo) VALUES
(1, 'F-EMP', 'Empaque y Transformación de quesos', NULL, 'V1', true),
(2, 'F-PAN', 'Producción de queso panadero', NULL, 'V1', true),
(3, 'F-ANA', 'Elaboración de Análogo', NULL, 'V1', true),
(4, 'F-DES', 'Elaboración queso deshidratado', NULL, 'V1', true),
(5, 'F-DES-E', 'Entrada de producto a Deshidratado', NULL, 'V1', true),
(6, 'F-DES-S', 'Salida de producto Deshidratado', NULL, 'V1', true),
(7, 'F-AHU', 'Elaboración de Ahumado', NULL, 'V1', true),
(8, 'F-FRA', 'Elaboración de fraccionados', NULL, 'V1', true),
(9, 'F-REP', 'Producto para reproceso', NULL, 'V1', true),
(10, 'F-MOV', 'Movimiento de producto', NULL, 'V1', true);

-- ============================================================
-- Proveedores
-- ============================================================
TRUNCATE TABLE public.proveedores RESTART IDENTITY CASCADE;

INSERT INTO public.proveedores (id, nombre, tipo_materia_prima, activo, creado_en) VALUES
(1, 'Proveedor de prueba 1', 'Base Proteica', true, '2026-09-11 08:53:52.063756'),
(34, 'Proveedor de prueba 2', 'Base Proteica', true, '2026-09-14 18:30:13.714944'),
(35, 'Proveedor de prueba 3', 'Base Proteica', true, '2026-09-14 18:30:13.713944');

-- ============================================================
-- Recepción de materia prima
-- ============================================================
TRUNCATE TABLE public.recepcion_materia_prima RESTART IDENTITY CASCADE;

-- (Sin lotes de materia prima de ejemplo: los lotes reales se registran desde la pestaña Recepción.)

-- ============================================================
-- Variables de control
-- ============================================================
TRUNCATE TABLE public.variables_control RESTART IDENTITY CASCADE;

INSERT INTO public.variables_control (id, proceso_id, nombre, categoria, tipo_dato, unidad, valor_min, valor_max, objetivo_cep, fuente, confirmado, activo) VALUES
(1, 1, 'Temperatura de sala de empaque', 'inocuidad', 'numerico', '°C', 2.000, 8.000, 'Temperatura ambiente registrada periódicamente (cadena de frío)', 'Ejemplo', false, true),
(2, 1, 'Peso de muestra empacada', 'calidad', 'numerico', 'g', 490.000, 515.000, 'Cartas X-barra de pesos por muestreo aleatorio (ejemplo: 500 g)', 'Ejemplo', false, true),
(3, 1, 'Porcentaje de mermas de empaque', 'productividad', 'numerico', '%', NULL, NULL, 'Control de kg de plástico desperdiciado y % de recortes (scrap) diario', 'Ejemplo', false, true),
(4, 2, 'Curva térmica de pasteurización', 'inocuidad', 'numerico', '°C', NULL, NULL, 'Registro continuo de tiempo/temperatura del tratamiento térmico', 'Ejemplo', false, true),
(5, 2, 'pH final de línea', 'calidad', 'numerico', '', NULL, NULL, 'Valor exacto de pH al final de línea, graficar consistencia lote a lote', 'Ejemplo', false, true),
(6, 2, 'Humedad final (termobalanza)', 'calidad', 'numerico', '%', NULL, NULL, 'Porcentaje de humedad por termobalanza al final de línea', 'Ejemplo', false, true),
(7, 2, 'Rendimiento másico (kg cuajada / 100L leche)', 'productividad', 'numerico', 'kg/100L', NULL, NULL, 'Relación de kg de cuajada obtenidos por cada 100 litros de leche procesada', 'Ejemplo', false, true),
(8, 3, 'pH — producto terminado', 'calidad', 'numerico', '', 5.200, 5.900, 'Rango ilustrativo del producto terminado', 'Ejemplo', false, true),
(9, 3, 'pH — durante la cocción', 'calidad', 'numerico', '', 5.000, 5.600, 'Punto de control intermedio (ejemplo)', 'Ejemplo', false, true),
(10, 3, 'Humedad', 'calidad', 'numerico', '%', 44.000, 55.000, NULL, 'Ejemplo', false, true),
(11, 3, 'Fundido (prueba de horno)', 'calidad', 'numerico', 'nivel', 3.000, 5.000, NULL, 'Ejemplo', false, true),
(12, 3, 'Hilado', 'calidad', 'numerico', 'cm', 8.000, 30.000, NULL, 'Ejemplo', false, true),
(13, 3, 'Quemado', 'calidad', 'numerico', 'nivel', 1.000, 3.000, NULL, 'Ejemplo', false, true),
(14, 3, 'Temperatura de cocción en marmita', 'inocuidad', 'numerico', '°C', NULL, NULL, 'Validación de letalidad térmica', 'Ejemplo', false, true),
(15, 4, 'Actividad de agua (aw)', 'inocuidad', 'numerico', 'aw', NULL, NULL, 'Mantener la aw baja para inhibir mohos y patógenos (cálculo indirecto vía humedad)', 'Ejemplo', false, true),
(16, 4, 'Humedad inicial y final', 'calidad', 'numerico', '%', NULL, NULL, 'Registrar humedad inicial y final para evaluar homogeneidad, evitar rancidez oxidativa', 'Ejemplo', false, true),
(17, 4, 'Tiempo de secado por lote', 'productividad', 'numerico', 'horas', NULL, NULL, 'Tiempo exacto de secado y consumo energético asociado', 'Ejemplo', false, true),
(18, 5, 'Temperatura de plataforma (recepción)', 'inocuidad', 'numerico', '°C', NULL, NULL, 'Temperatura de los bloques al momento de recepción', 'Ejemplo', false, true),
(19, 5, 'pH de materia prima entrante', 'calidad', 'numerico', '', NULL, NULL, 'pH numérico de la materia prima o reproceso que ingresa', 'Ejemplo', false, true),
(20, 5, 'Humedad de materia prima entrante', 'calidad', 'numerico', '%', NULL, NULL, 'Humedad numérica de la materia prima o reproceso que ingresa', 'Ejemplo', false, true),
(21, 5, 'Peso bruto y tara de entrada', 'productividad', 'numerico', 'kg', NULL, NULL, 'Balance de masas de entrada', 'Ejemplo', false, true),
(22, 6, 'Salmonella spp. (liberación)', 'inocuidad', 'booleano', 'Ausencia/25g', NULL, NULL, NULL, 'RTCA 67.04.50:17', false, true),
(23, 6, 'Listeria monocytogenes (liberación)', 'inocuidad', 'booleano', 'Ausencia/25g', NULL, NULL, NULL, 'RTCA 67.04.50:17', false, true),
(24, 6, 'Humedad final (salida)', 'calidad', 'numerico', '%', NULL, NULL, 'Graficar humedad residual para tendencias y estabilidad a largo plazo', 'Ejemplo', false, true),
(25, 6, 'Peso neto recuperado', 'productividad', 'numerico', 'kg', NULL, NULL, '% de reducción de humedad = Peso neto salida / Peso neto entrada', 'Ejemplo', false, true),
(26, 7, 'Humedad relativa de cámara', 'inocuidad', 'numerico', '%', NULL, NULL, 'Monitorear para evitar condensados/goteo sobre el producto', 'Ejemplo', false, true),
(27, 7, 'Nivel de browning (escala colorimétrica)', 'calidad', 'numerico', 'nivel', NULL, NULL, 'Escala numerada para estandarizar el dorado de la corteza', 'Ejemplo', false, true),
(28, 7, 'Merma de peso por ahumado', 'productividad', 'numerico', '%', NULL, NULL, 'Peso antes/después del ahumado para graficar pérdida térmica', 'Ejemplo', false, true),
(29, 8, 'Temperatura de sala de corte', 'inocuidad', 'numerico', '°C', NULL, NULL, 'Trazabilidad numérica para evitar sudoración del producto', 'Ejemplo', false, true),
(30, 8, 'Peso de porción cortada', 'calidad', 'numerico', 'g', NULL, NULL, 'Cartas X-barra y R de pesos exactos de porciones cortadas', 'Ejemplo', false, true),
(31, 8, 'Velocidad de fraccionamiento y scrap', 'productividad', 'numerico', 'porciones/min', NULL, NULL, 'Porciones por minuto y peso de recorte sobrante', 'Ejemplo', false, true),
(32, 9, 'Temperatura de almacenamiento en cuarentena', 'inocuidad', 'numerico', '°C', NULL, NULL, 'Registro de temperatura del producto retenido', 'Ejemplo', false, true),
(33, 9, 'Valor de defecto de origen (pH/humedad)', 'calidad', 'numerico', '', NULL, NULL, 'Trazabilidad del defecto: valor numérico exacto (ej. un pH fuera de rango) que causó el reproceso', 'Ejemplo', false, true),
(34, 9, 'Índice de reproceso', 'productividad', 'numerico', '%', NULL, NULL, '% del volumen de reproceso frente a la producción total del día', 'Ejemplo', false, true),
(35, 10, 'Temperatura de cadena de frío', 'inocuidad', 'numerico', '°C', 0.000, 4.000, 'Monitoreo datalogger continuo en bodegas y camiones', 'Ejemplo', false, true),
(36, 10, 'Días en inventario (rotación FIFO)', 'calidad', 'numerico', 'días', NULL, NULL, 'Índice de rotación: tiempo que un lote permanece en inventario', 'Ejemplo', false, true),
(37, 10, 'Tiempo operativo de despacho', 'productividad', 'numerico', 'min', NULL, NULL, '% de discrepancias en inventario físico vs. sistema', 'Ejemplo', false, true);

-- ============================================================
-- Actualizar las secuencias (para que el próximo id autoincremental
-- continúe después del último id insertado manualmente arriba)
-- ============================================================
SELECT pg_catalog.setval('public.operarios_id_seq', 35, true);
SELECT pg_catalog.setval('public.procesos_id_seq', 33, true);
SELECT pg_catalog.setval('public.proveedores_id_seq', 35, true);
SELECT pg_catalog.setval('public.recepcion_materia_prima_id_seq', 3, true);
SELECT pg_catalog.setval('public.variables_control_id_seq', 66, true);
