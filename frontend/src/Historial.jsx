import { useState, useEffect } from "react";
import { FileDown, RefreshCw } from "lucide-react";
import { API_BASE, comoLista, pedir } from "./ui.jsx";

// Lista plegable de los últimos registros, con botón para abrir el PDF de cada uno.
// `url`: endpoint que devuelve la lista · `fila(r)`: { titulo, detalle } · `pdf(r)`: ruta del PDF (o null)
export default function Historial({ titulo, url, fila, pdf, recargar }) {
  const [abierto, setAbierto] = useState(false);
  const [filas, setFilas] = useState([]);
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState(false);
  const [limite, setLimite] = useState(15);
  const [desde, setDesde] = useState("");
  const [hasta, setHasta] = useState("");

  // El historial completo queda guardado; aquí se ve por tandas y se puede filtrar por fechas para llegar a registros anteriores.
  const ruta = () => {
    const p = new URLSearchParams({ limit: String(limite) });
    if (desde) p.set("desde", desde);
    if (hasta) p.set("hasta", hasta);
    return `${url.split("?")[0]}?${p.toString()}`;
  };
  const cargar = () => {
    setCargando(true); setError(false);
    pedir(ruta()).then((r) => setFilas(comoLista(r))).catch(() => setError(true)).finally(() => setCargando(false));
  };
  useEffect(() => { if (abierto) cargar(); }, [abierto, url, recargar, limite, desde, hasta]);
  const hayMas = filas.length >= limite && limite < 200;

  return (
    <div className="mt-6">
      <button type="button" onClick={() => setAbierto((a) => !a)}
        className="w-full flex justify-between items-center px-4 py-3.5 rounded-xl border-2 border-stone-300 bg-white font-bold text-stone-800 active:bg-stone-100">
        <span>{titulo}</span><span className="text-teal-800">{abierto ? "Ocultar" : "Ver"}</span>
      </button>
      {abierto && (
        <div className="mt-2 bg-white border border-stone-200 rounded-2xl divide-y divide-stone-200">
          <div className="px-4 py-3 text-sm">
            <div className="grid grid-cols-2 gap-2">
              <label className="block"><span className="text-xs font-bold text-stone-500 uppercase">Desde</span>
                <input type="date" value={desde} max={hasta || undefined} onChange={(e) => { setDesde(e.target.value); setLimite(15); }}
                  className="w-full text-base px-2 py-2 border border-stone-300 rounded-lg" /></label>
              <label className="block"><span className="text-xs font-bold text-stone-500 uppercase">Hasta</span>
                <input type="date" value={hasta} min={desde || undefined} onChange={(e) => { setHasta(e.target.value); setLimite(15); }}
                  className="w-full text-base px-2 py-2 border border-stone-300 rounded-lg" /></label>
            </div>
            <div className="mt-2 flex justify-between items-center text-stone-500">
              <span>{desde || hasta ? "Registros del rango elegido" : `Últimos ${Math.min(filas.length, limite)} registros`}</span>
              {(desde || hasta) && <button type="button" onClick={() => { setDesde(""); setHasta(""); setLimite(15); }} className="font-semibold text-teal-800">Quitar fechas</button>}
            </div>
          </div>
          {error && <div className="px-4 py-3 text-sm text-red-700">No se pudo cargar la lista. Intente de nuevo.</div>}
          {!error && !cargando && filas.length === 0 && <div className="px-4 py-3 text-sm text-stone-500">Todavía no hay registros.</div>}
          {filas.map((r) => {
            const f = fila(r); const ruta = pdf(r);
            return (
              <div key={`${r.id}`} className="px-4 py-3 flex items-center justify-between gap-3">
                <div className="text-sm min-w-0">
                  <div className="font-bold text-stone-900">{f.titulo}</div>
                  <div className="text-stone-500">{f.detalle}</div>
                </div>
                {ruta && (
                  <a href={`${API_BASE}${ruta}`} target="_blank" rel="noreferrer" aria-label="Abrir PDF"
                    className="flex-shrink-0 flex items-center gap-1.5 px-3 py-2.5 rounded-xl border-2 border-teal-700 text-teal-800 font-bold text-sm">
                    <FileDown size={18} /> PDF
                  </a>
                )}
              </div>
            );
          })}
          {hayMas && <button type="button" onClick={() => setLimite((l) => Math.min(l + 30, 200))} className="w-full px-4 py-3 text-sm font-semibold text-teal-800">Ver más registros</button>}
          {!hayMas && filas.length >= 200 && <div className="px-4 py-3 text-xs text-stone-500">Se muestran 200 como máximo; use las fechas para ver otros.</div>}
          <button type="button" onClick={cargar} className="w-full px-4 py-3 text-sm font-semibold text-teal-800 flex items-center justify-center gap-2">
            <RefreshCw size={15} className={cargando ? "animate-spin" : ""} /> Actualizar
          </button>
        </div>
      )}
    </div>
  );
}
