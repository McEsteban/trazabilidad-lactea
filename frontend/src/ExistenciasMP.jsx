import { useState, useEffect } from "react";
import { Loader2, ChevronDown, ChevronUp } from "lucide-react";
import { hoyISO, fechaCorta } from "./Hoja.jsx";
import { pedir, mensajeError, Aviso } from "./ui.jsx";

// Existencias de materia prima: lo que entra (recepción) suma y lo que sale (despacho) resta.
// El saldo inicial de cada día es el saldo final del día anterior. Los lotes van del más viejo al más nuevo.
const n = (x) => Number(x || 0).toLocaleString("es-CR", { maximumFractionDigits: 2 });

function Celda({ t, v, signo, color }) {
  return (
    <div className="text-center">
      <div className="text-[10px] uppercase font-bold text-stone-500">{t}</div>
      <div className={`text-[15px] font-bold ${v ? color : "text-stone-400"}`}>{v ? `${signo}${n(v)}` : "0"}</div>
    </div>
  );
}

export default function ExistenciasMP({ recargar }) {
  const [fecha, setFecha] = useState(hoyISO());
  const [soloSaldo, setSoloSaldo] = useState(true);
  const [datos, setDatos] = useState(null);
  const [error, setError] = useState(null);
  const [cargando, setCargando] = useState(false);
  const [abierto, setAbierto] = useState({});

  useEffect(() => {
    setCargando(true); setError(null);
    pedir(`/mp/existencias?fecha=${fecha}&solo_con_saldo=${soloSaldo}`)
      .then(setDatos).catch((e) => setError(mensajeError(e))).finally(() => setCargando(false));
  }, [fecha, soloSaldo, recargar]);

  const prods = datos?.productos || [];
  return (
    <div className="space-y-3">
      <div className="bg-white border border-stone-200 rounded-2xl p-4 shadow-sm">
        <label className="block text-xs font-bold text-stone-500 uppercase mb-1">Existencias al día</label>
        <input type="date" value={fecha} max={hoyISO()} onChange={(e) => e.target.value && setFecha(e.target.value)}
          className="w-full text-base px-3 py-3 border border-stone-300 rounded-xl" />
        <label className="flex items-center gap-2 mt-3 text-[15px] text-stone-700">
          <input type="checkbox" checked={soloSaldo} onChange={(e) => setSoloSaldo(e.target.checked)} className="w-5 h-5" />
          Ocultar lotes que ya no tienen saldo
        </label>
        <p className="text-[13px] text-stone-500 mt-2">Entra (+) lo que se recibe; sale (−) lo que se despacha. El saldo de inicio de un día es el saldo final del día anterior.</p>
      </div>
      {error && <Aviso>{error}</Aviso>}
      {cargando && <Loader2 className="animate-spin text-teal-700 mx-auto" size={24} />}
      {!cargando && !error && prods.length === 0 && <div className="text-center text-stone-500 py-6">No hay materia prima con saldo en esa fecha.</div>}
      {prods.map((g) => {
        const k = `${g.producto}|${g.unidad}`; const ab = abierto[k];
        return (
          <div key={k} className="bg-white border border-stone-200 rounded-2xl p-4 shadow-sm">
            <button type="button" className="w-full text-left" onClick={() => setAbierto((a) => ({ ...a, [k]: !a[k] }))}>
              <div className="flex justify-between items-center gap-2">
                <div className="font-bold text-stone-900 break-words min-w-0">{g.producto}</div>
                {ab ? <ChevronUp size={18} /> : <ChevronDown size={18} />}
              </div>
              <div className="grid grid-cols-4 gap-1 mt-2">
                <Celda t="Inicio" v={g.inicio} signo="" color="text-stone-800" />
                <Celda t="Entró" v={g.entro} signo="+" color="text-emerald-700" />
                <Celda t="Salió" v={g.salio} signo="−" color="text-red-700" />
                <Celda t="Final" v={g.final} signo="" color="text-teal-800" />
              </div>
              <div className="text-xs text-stone-500 mt-1">{g.unidad} · {g.lotes.length} lote{g.lotes.length === 1 ? "" : "s"}</div>
            </button>
            {ab && (
              <div className="mt-3 pt-2 border-t border-stone-200 space-y-3">
                {g.lotes.map((l, i) => (
                  <div key={l.lote_mp} className="text-sm">
                    <div className="flex justify-between gap-2">
                      <b className="break-all">{l.lote_mp}</b>
                      {i === 0 && l.final > 0 && <span className="text-[11px] font-bold px-2 py-0.5 rounded-full bg-amber-100 text-amber-800 self-start">Sale primero</span>}
                    </div>
                    <div className="text-stone-500">{l.proveedor} · recibido el {fechaCorta(String(l.fecha_recepcion).slice(0, 10))} · {l.dias} día{l.dias === 1 ? "" : "s"}</div>
                    <div className="grid grid-cols-4 gap-1 mt-1">
                      <Celda t="Inicio" v={l.inicio} signo="" color="text-stone-800" />
                      <Celda t="Entró" v={l.entro} signo="+" color="text-emerald-700" />
                      <Celda t="Salió" v={l.salio} signo="−" color="text-red-700" />
                      <Celda t="Final" v={l.final} signo="" color="text-teal-800" />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
