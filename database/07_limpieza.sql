-- ============================================================
-- Dairy Traceability · Script 07 · CLEANUP of what is no longer used
--
-- Can be run several times. Connected to the "trazabilidad" database as postgres, AFTER 06.
-- It only deletes what is empty or unused; if something has data, it keeps it and reports it.
-- ============================================================

-- 1) The old "product receiving" (with automatic classification) was replaced by the
--    Laboratory module (analisis_laboratorio). Its tables and view are dropped if they have no records.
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
      RAISE NOTICE 'The old product receiving tables were removed (they were empty).';
    ELSE
      RAISE NOTICE 'The old product receiving has data (% and %); it was not removed.', n1, n2;
    END IF;
  END IF;
END $$;

-- 2) Startup product that does not exist in the sampling guide and that nobody uses
DELETE FROM productos p
 WHERE p.nombre = 'Protein base'
   AND NOT EXISTS (SELECT 1 FROM parametros_producto x WHERE x.producto_id = p.id)
   AND NOT EXISTS (SELECT 1 FROM analisis_laboratorio a WHERE a.producto_id = p.id)
   AND NOT EXISTS (SELECT 1 FROM proveedor_productos pp WHERE pp.producto_id = p.id);

-- 3) Sample raw material lots from the project's startup (only if nobody used them)
DELETE FROM recepcion_materia_prima r
 WHERE r.lote_mp IN ('AN-0912', 'AN-0913', 'AN-0914')
   AND NOT EXISTS (SELECT 1 FROM lotes_produccion l WHERE l.lote_materia_prima = r.lote_mp)
   AND NOT EXISTS (SELECT 1 FROM despachos_materia_prima d WHERE d.lote_mp = r.lote_mp);
