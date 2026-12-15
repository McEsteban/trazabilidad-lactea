-- ============================================================
-- Trazabilidad Láctea · Script 07 · LIMPIEZA de lo que ya no se usa
--
-- Se puede correr varias veces. Conectado a la base "trazabilidad" como postgres, DESPUÉS del 06.
-- Solo borra lo que está vacío o sin uso; si algo tiene datos, lo deja y lo avisa.
-- ============================================================

-- 1) La antigua "recepción de producto" (con clasificación automática) la reemplazó el módulo de
--    Laboratorio (analisis_laboratorio). Se eliminan sus tablas y su vista si no tienen registros.
DO $$
DECLARE n1 bigint := 0; n2 bigint := 0;
BEGIN
  IF to_regclass('public.recepciones_producto') IS NOT NULL THEN
    EXECUTE 'SELECT count(*) FROM public.recepciones_producto' INTO n1;
    EXECUTE 'SELECT count(*) FROM public.mediciones_recepcion' INTO n2;
    IF n1 = 0 AND n2 = 0 THEN
      DROP VIEW IF EXISTS public.vista_recepciones_detalle;
      DROP TABLE IF EXISTS public.mediciones_recepcion;
      DROP TABLE IF EXISTS public.recepciones_producto;
      RAISE NOTICE 'Se eliminaron las tablas de la recepción de producto anterior (estaban vacías).';
    ELSE
      RAISE NOTICE 'La recepción de producto anterior tiene datos (% y %); no se eliminó.', n1, n2;
    END IF;
  END IF;
END $$;

-- 2) Producto de arranque que no existe en la guía de muestreos y que nadie usa
DELETE FROM productos p
 WHERE p.nombre = 'Base proteica'
   AND NOT EXISTS (SELECT 1 FROM parametros_producto x WHERE x.producto_id = p.id)
   AND NOT EXISTS (SELECT 1 FROM analisis_laboratorio a WHERE a.producto_id = p.id)
   AND NOT EXISTS (SELECT 1 FROM proveedor_productos pp WHERE pp.producto_id = p.id);

-- 3) Lotes de materia prima de ejemplo del arranque del proyecto (solo si nadie los usó)
DELETE FROM recepcion_materia_prima r
 WHERE r.lote_mp IN ('AN-0912', 'AN-0913', 'AN-0914')
   AND NOT EXISTS (SELECT 1 FROM lotes_produccion l WHERE l.lote_materia_prima = r.lote_mp)
   AND NOT EXISTS (SELECT 1 FROM despachos_materia_prima d WHERE d.lote_mp = r.lote_mp);
