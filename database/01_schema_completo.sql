--
-- PostgreSQL database dump
--

\restrict Ha5z4SFN4Cl3aRGWzbJXHpWo6db55sD12jMNtuu0bCF09SCKNhYhc1woJhLrdWV

-- Dumped from database version 16.15 (Ubuntu 16.15-0ubuntu0.24.04.1)
-- Dumped by pg_dump version 16.15 (Ubuntu 16.15-0ubuntu0.24.04.1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: categoria_variable; Type: TYPE; Schema: public; Owner: -
--

CREATE TYPE public.categoria_variable AS ENUM (
    'inocuidad',
    'calidad',
    'productividad'
);


--
-- Name: estado_lote; Type: TYPE; Schema: public; Owner: -
--

CREATE TYPE public.estado_lote AS ENUM (
    'pendiente',
    'liberado',
    'retenido'
);


--
-- Name: tipo_dato_variable; Type: TYPE; Schema: public; Owner: -
--

CREATE TYPE public.tipo_dato_variable AS ENUM (
    'numerico',
    'texto',
    'booleano'
);


--
-- Name: actualizar_semaforo_lote(); Type: FUNCTION; Schema: public; Owner: -
--

CREATE FUNCTION public.actualizar_semaforo_lote() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
DECLARE
    v_lote_id INTEGER;
    v_proceso_id INTEGER;
    v_tiene_fuera_rango BOOLEAN;
    v_total_variables INTEGER;
    v_medidas_ok INTEGER;
BEGIN
    v_lote_id := NEW.lote_id;

    SELECT proceso_id INTO v_proceso_id FROM lotes_produccion WHERE id = v_lote_id;

    -- ¿Alguna medición de este lote está fuera de rango?
    SELECT EXISTS (
        SELECT 1 FROM mediciones WHERE lote_id = v_lote_id AND dentro_rango = FALSE
    ) INTO v_tiene_fuera_rango;

    IF v_tiene_fuera_rango THEN
        UPDATE lotes_produccion SET estado = 'retenido' WHERE id = v_lote_id;
        RETURN NEW;
    END IF;

    -- ¿Ya se completaron todas las variables numéricas confirmadas del proceso?
    SELECT COUNT(*) INTO v_total_variables
    FROM variables_control
    WHERE proceso_id = v_proceso_id AND tipo_dato = 'numerico' AND confirmado = TRUE AND activo;

    SELECT COUNT(DISTINCT m.variable_id) INTO v_medidas_ok
    FROM mediciones m
    JOIN variables_control v ON v.id = m.variable_id
    WHERE m.lote_id = v_lote_id AND v.confirmado = TRUE AND m.dentro_rango = TRUE;

    IF v_total_variables > 0 AND v_medidas_ok >= v_total_variables THEN
        UPDATE lotes_produccion SET estado = 'liberado' WHERE id = v_lote_id;
    END IF;

    RETURN NEW;
END;
$$;


--
-- Name: evaluar_medicion(); Type: FUNCTION; Schema: public; Owner: -
--

CREATE FUNCTION public.evaluar_medicion() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
DECLARE
    v_min NUMERIC(10,3);
    v_max NUMERIC(10,3);
    v_nombre VARCHAR(150);
BEGIN
    SELECT valor_min, valor_max, nombre INTO v_min, v_max, v_nombre
    FROM variables_control WHERE id = NEW.variable_id;

    IF v_min IS NOT NULL AND v_max IS NOT NULL AND NEW.valor_numerico IS NOT NULL THEN
        NEW.dentro_rango := (NEW.valor_numerico >= v_min AND NEW.valor_numerico <= v_max);
    ELSE
        NEW.dentro_rango := NULL; -- variable no numérica o sin rango definido
    END IF;

    RETURN NEW;
END;
$$;


--
-- Name: generar_alerta(); Type: FUNCTION; Schema: public; Owner: -
--

CREATE FUNCTION public.generar_alerta() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
DECLARE
    v_nombre VARCHAR(150);
BEGIN
    IF NEW.dentro_rango = FALSE THEN
        SELECT nombre INTO v_nombre FROM variables_control WHERE id = NEW.variable_id;
        INSERT INTO alertas (medicion_id, mensaje)
        VALUES (NEW.id, format('%s fuera de rango: valor %s', v_nombre, NEW.valor_numerico));
    END IF;
    RETURN NEW;
END;
$$;


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: alertas; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.alertas (
    id integer NOT NULL,
    medicion_id integer NOT NULL,
    mensaje text NOT NULL,
    resuelta boolean DEFAULT false NOT NULL,
    resuelta_por integer,
    fecha_creacion timestamp without time zone DEFAULT now() NOT NULL,
    fecha_resolucion timestamp without time zone
);


--
-- Name: alertas_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.alertas_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: alertas_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.alertas_id_seq OWNED BY public.alertas.id;


--
-- Name: lotes_produccion; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.lotes_produccion (
    id integer NOT NULL,
    proceso_id integer NOT NULL,
    codigo_lote character varying(50) NOT NULL,
    proveedor_id integer,
    operario_id integer NOT NULL,
    lote_materia_prima character varying(50),
    cantidad_materia_prima numeric(10,2),
    unidad_materia_prima character varying(20) DEFAULT 'kg'::character varying,
    cantidad_producto_terminado numeric(10,2),
    unidad_producto_terminado character varying(20) DEFAULT 'kg'::character varying,
    lote_sap character varying(50),
    estado public.estado_lote DEFAULT 'pendiente'::public.estado_lote NOT NULL,
    fecha_registro timestamp without time zone DEFAULT now() NOT NULL
);


--
-- Name: lotes_produccion_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.lotes_produccion_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: lotes_produccion_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.lotes_produccion_id_seq OWNED BY public.lotes_produccion.id;


--
-- Name: mediciones; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.mediciones (
    id integer NOT NULL,
    lote_id integer NOT NULL,
    variable_id integer NOT NULL,
    valor_numerico numeric(10,3),
    valor_texto text,
    valor_booleano boolean,
    dentro_rango boolean,
    fecha_medicion timestamp without time zone DEFAULT now() NOT NULL
);


--
-- Name: mediciones_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.mediciones_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: mediciones_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.mediciones_id_seq OWNED BY public.mediciones.id;


--
-- Name: operarios; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.operarios (
    id integer NOT NULL,
    nombre character varying(150) NOT NULL,
    puesto character varying(100),
    activo boolean DEFAULT true NOT NULL,
    creado_en timestamp without time zone DEFAULT now() NOT NULL
);


--
-- Name: operarios_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.operarios_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: operarios_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.operarios_id_seq OWNED BY public.operarios.id;


--
-- Name: procesos; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.procesos (
    id integer NOT NULL,
    codigo character varying(20) NOT NULL,
    nombre character varying(150) NOT NULL,
    descripcion text,
    version_formulario character varying(20),
    activo boolean DEFAULT true NOT NULL
);


--
-- Name: procesos_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.procesos_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: procesos_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.procesos_id_seq OWNED BY public.procesos.id;


--
-- Name: proveedores; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.proveedores (
    id integer NOT NULL,
    nombre character varying(150) NOT NULL,
    tipo_materia_prima character varying(100),
    activo boolean DEFAULT true NOT NULL,
    creado_en timestamp without time zone DEFAULT now() NOT NULL
);


--
-- Name: proveedores_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.proveedores_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: proveedores_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.proveedores_id_seq OWNED BY public.proveedores.id;


--
-- Name: recepcion_materia_prima; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.recepcion_materia_prima (
    id integer NOT NULL,
    lote_mp character varying(50) NOT NULL,
    proveedor_id integer,
    producto character varying(150),
    cantidad numeric(10,2),
    unidad character varying(20) DEFAULT 'kg'::character varying,
    fecha_recepcion timestamp without time zone DEFAULT now() NOT NULL
);


--
-- Name: recepcion_materia_prima_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.recepcion_materia_prima_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: recepcion_materia_prima_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.recepcion_materia_prima_id_seq OWNED BY public.recepcion_materia_prima.id;


--
-- Name: variables_control; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.variables_control (
    id integer NOT NULL,
    proceso_id integer NOT NULL,
    nombre character varying(150) NOT NULL,
    categoria public.categoria_variable NOT NULL,
    tipo_dato public.tipo_dato_variable DEFAULT 'numerico'::public.tipo_dato_variable NOT NULL,
    unidad character varying(30),
    valor_min numeric(10,3),
    valor_max numeric(10,3),
    objetivo_cep text,
    fuente character varying(200),
    confirmado boolean DEFAULT false NOT NULL,
    activo boolean DEFAULT true NOT NULL
);


--
-- Name: variables_control_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.variables_control_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: variables_control_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.variables_control_id_seq OWNED BY public.variables_control.id;


--
-- Name: alertas id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alertas ALTER COLUMN id SET DEFAULT nextval('public.alertas_id_seq'::regclass);


--
-- Name: lotes_produccion id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lotes_produccion ALTER COLUMN id SET DEFAULT nextval('public.lotes_produccion_id_seq'::regclass);


--
-- Name: mediciones id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.mediciones ALTER COLUMN id SET DEFAULT nextval('public.mediciones_id_seq'::regclass);


--
-- Name: operarios id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.operarios ALTER COLUMN id SET DEFAULT nextval('public.operarios_id_seq'::regclass);


--
-- Name: procesos id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.procesos ALTER COLUMN id SET DEFAULT nextval('public.procesos_id_seq'::regclass);


--
-- Name: proveedores id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.proveedores ALTER COLUMN id SET DEFAULT nextval('public.proveedores_id_seq'::regclass);


--
-- Name: recepcion_materia_prima id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.recepcion_materia_prima ALTER COLUMN id SET DEFAULT nextval('public.recepcion_materia_prima_id_seq'::regclass);


--
-- Name: variables_control id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.variables_control ALTER COLUMN id SET DEFAULT nextval('public.variables_control_id_seq'::regclass);


--
-- Name: alertas alertas_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alertas
    ADD CONSTRAINT alertas_pkey PRIMARY KEY (id);


--
-- Name: lotes_produccion lotes_produccion_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lotes_produccion
    ADD CONSTRAINT lotes_produccion_pkey PRIMARY KEY (id);


--
-- Name: lotes_produccion lotes_produccion_proceso_id_codigo_lote_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lotes_produccion
    ADD CONSTRAINT lotes_produccion_proceso_id_codigo_lote_key UNIQUE (proceso_id, codigo_lote);


--
-- Name: mediciones mediciones_lote_id_variable_id_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.mediciones
    ADD CONSTRAINT mediciones_lote_id_variable_id_key UNIQUE (lote_id, variable_id);


--
-- Name: mediciones mediciones_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.mediciones
    ADD CONSTRAINT mediciones_pkey PRIMARY KEY (id);


--
-- Name: operarios operarios_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.operarios
    ADD CONSTRAINT operarios_pkey PRIMARY KEY (id);


--
-- Name: procesos procesos_codigo_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.procesos
    ADD CONSTRAINT procesos_codigo_key UNIQUE (codigo);


--
-- Name: procesos procesos_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.procesos
    ADD CONSTRAINT procesos_pkey PRIMARY KEY (id);


--
-- Name: proveedores proveedores_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.proveedores
    ADD CONSTRAINT proveedores_pkey PRIMARY KEY (id);


--
-- Name: recepcion_materia_prima recepcion_materia_prima_lote_mp_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.recepcion_materia_prima
    ADD CONSTRAINT recepcion_materia_prima_lote_mp_key UNIQUE (lote_mp);


--
-- Name: recepcion_materia_prima recepcion_materia_prima_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.recepcion_materia_prima
    ADD CONSTRAINT recepcion_materia_prima_pkey PRIMARY KEY (id);


--
-- Name: variables_control variables_control_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.variables_control
    ADD CONSTRAINT variables_control_pkey PRIMARY KEY (id);


--
-- Name: idx_alertas_resuelta; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_alertas_resuelta ON public.alertas USING btree (resuelta);


--
-- Name: idx_lotes_proceso_fecha; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_lotes_proceso_fecha ON public.lotes_produccion USING btree (proceso_id, fecha_registro);


--
-- Name: idx_mediciones_lote; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_mediciones_lote ON public.mediciones USING btree (lote_id);


--
-- Name: idx_mediciones_variable; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_mediciones_variable ON public.mediciones USING btree (variable_id);


--
-- Name: mediciones trg_actualizar_semaforo; Type: TRIGGER; Schema: public; Owner: -
--

CREATE TRIGGER trg_actualizar_semaforo AFTER INSERT OR UPDATE ON public.mediciones FOR EACH ROW EXECUTE FUNCTION public.actualizar_semaforo_lote();


--
-- Name: mediciones trg_evaluar_medicion; Type: TRIGGER; Schema: public; Owner: -
--

CREATE TRIGGER trg_evaluar_medicion BEFORE INSERT OR UPDATE ON public.mediciones FOR EACH ROW EXECUTE FUNCTION public.evaluar_medicion();


--
-- Name: mediciones trg_generar_alerta; Type: TRIGGER; Schema: public; Owner: -
--

CREATE TRIGGER trg_generar_alerta AFTER INSERT ON public.mediciones FOR EACH ROW EXECUTE FUNCTION public.generar_alerta();


--
-- Name: alertas alertas_medicion_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alertas
    ADD CONSTRAINT alertas_medicion_id_fkey FOREIGN KEY (medicion_id) REFERENCES public.mediciones(id) ON DELETE CASCADE;


--
-- Name: alertas alertas_resuelta_por_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alertas
    ADD CONSTRAINT alertas_resuelta_por_fkey FOREIGN KEY (resuelta_por) REFERENCES public.operarios(id);


--
-- Name: lotes_produccion lotes_produccion_operario_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lotes_produccion
    ADD CONSTRAINT lotes_produccion_operario_id_fkey FOREIGN KEY (operario_id) REFERENCES public.operarios(id);


--
-- Name: lotes_produccion lotes_produccion_proceso_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lotes_produccion
    ADD CONSTRAINT lotes_produccion_proceso_id_fkey FOREIGN KEY (proceso_id) REFERENCES public.procesos(id);


--
-- Name: lotes_produccion lotes_produccion_proveedor_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lotes_produccion
    ADD CONSTRAINT lotes_produccion_proveedor_id_fkey FOREIGN KEY (proveedor_id) REFERENCES public.proveedores(id);


--
-- Name: mediciones mediciones_lote_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.mediciones
    ADD CONSTRAINT mediciones_lote_id_fkey FOREIGN KEY (lote_id) REFERENCES public.lotes_produccion(id) ON DELETE CASCADE;


--
-- Name: mediciones mediciones_variable_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.mediciones
    ADD CONSTRAINT mediciones_variable_id_fkey FOREIGN KEY (variable_id) REFERENCES public.variables_control(id);


--
-- Name: recepcion_materia_prima recepcion_materia_prima_proveedor_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.recepcion_materia_prima
    ADD CONSTRAINT recepcion_materia_prima_proveedor_id_fkey FOREIGN KEY (proveedor_id) REFERENCES public.proveedores(id);


--
-- Name: variables_control variables_control_proceso_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.variables_control
    ADD CONSTRAINT variables_control_proceso_id_fkey FOREIGN KEY (proceso_id) REFERENCES public.procesos(id);


--
-- PostgreSQL database dump complete
--

\unrestrict Ha5z4SFN4Cl3aRGWzbJXHpWo6db55sD12jMNtuu0bCF09SCKNhYhc1woJhLrdWV

