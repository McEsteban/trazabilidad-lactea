import { useState, useEffect } from "react";
import { Loader2 } from "lucide-react";
import FormularioProduccion from "./FormularioProduccion.jsx";
import FormularioGenerico from "./FormularioGenerico.jsx";
import Historial from "./Historial.jsx";

// Las hojas de fraccionado y de empaque (F-FRA y F-EMP) tienen pantalla propia; las demás usan la genérica.
const HOJAS_PROPIAS = ["F-FRA", "F-EMP"];
import { comoLista, pedir, mensajeError, Cabecera, Etiqueta, Aviso, Opciones } from "./ui.jsx";

// Producción solo CAPTURA los datos de las hojas en papel de la planta.
// Las mediciones de calidad (humedad, pH, sal, sensorial...) se hacen en la pestaña Laboratorio.
// Áreas (tabla tipos_produccion): Fraccionado, Mozzarella, Deshidratado, Empaque, Producción
// (con Pasteurización, Análogo Clásico, Análogo Mozzarella y Panadero) y Ahumado.
export default function Produccion() {
  const [tipos, setTipos] = useState([]);
  const [area, setArea] = useState("");
  const [sub, setSub] = useState("");
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    pedir("/prod/tipos").then((t) => setTipos(comoLista(t))).catch((e) => setError(mensajeError(e))).finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="min-h-screen flex items-center justify-center"><Loader2 className="animate-spin text-teal-700" size={32} /></div>;

  const principales = tipos.filter((t) => !t.area);
  const hijos = tipos.filter((t) => t.area === area);
  const elegido = hijos.length > 0 ? tipos.find((t) => t.etiqueta === sub) : tipos.find((t) => t.etiqueta === area);

  return (
    <div className="min-h-screen bg-stone-50 flex justify-center px-3 py-6">
      <div className="w-full max-w-md">
        <Cabecera letra="P" titulo="Producción" subtitulo="Captura de formularios · Planta demo" />
        {error && <Aviso>{error}</Aviso>}
        <Etiqueta>¿Qué área va a registrar?</Etiqueta>
        <div className="mb-3">
          <Opciones valor={area} onChange={(v) => { setArea(v); setSub(""); }} opciones={principales.map((t) => ({ valor: t.etiqueta, etiqueta: t.etiqueta }))} />
        </div>
        {hijos.length > 0 && (
          <div className="mb-5">
            <Opciones valor={sub} onChange={setSub} opciones={hijos.map((t) => ({ valor: t.etiqueta, etiqueta: t.etiqueta }))} />
          </div>
        )}
        {!area && <p className="text-sm text-stone-500">Elija el área para empezar. Solo aparecerán los productos que corresponden.</p>}
        {area && hijos.length > 0 && !sub && <p className="text-sm text-stone-500">Elija el proceso de {area}.</p>}
        {elegido?.formulario && (HOJAS_PROPIAS.includes(elegido.formulario)
          ? <FormularioProduccion key={elegido.etiqueta} tipo={elegido.etiqueta} formulario={elegido.formulario} />
          : <FormularioGenerico key={elegido.etiqueta} tipo={elegido.etiqueta} formulario={elegido.formulario} loteManual={!!elegido.lote_manual} />)}
        {elegido && !elegido.formulario && (
          <Aviso tipo="aviso"><b>{elegido.etiqueta}</b> todavía no está digitalizado: falta incorporar su hoja en papel.</Aviso>
        )}
        <Historial titulo="Últimos registros de producción" url="/prod/registros?limit=15"
          fila={(r) => ({ titulo: `${r.tipo_produccion || r.formulario} · lote ${r.codigo_lote}`, detalle: `${[r.producto, r.marca, r.presentacion].filter(Boolean).join(" · ")} · ${new Date(r.fecha_elaboracion).toLocaleDateString("es-CR")}` })}
          pdf={(r) => `/reportes/produccion/${r.id}.pdf`} />
      </div>
    </div>
  );
}
