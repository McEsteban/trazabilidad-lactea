import { useState, useEffect } from "react";
import { Loader2, Send, ChevronDown, ChevronUp } from "lucide-react";
import { hoyISO, fechaCorta } from "./Hoja.jsx";
import { pedir, enviarJSON, mensajeError, Aviso } from "./ui.jsx";

// Inventario y trazabilidad de producto terminado.
// Saldo de un lote = producido − despachado + devuelto. El saldo de cada día arranca con el saldo final del día anterior.
// Los lotes van del más viejo al más nuevo: el primero de la lista es el que debe salir primero (FIFO).
const n = (x) => Number(x || 0).toLocaleString("es-CR", { maximumFractionDigits: 1 });

function Celda({ t, v, signo, color }) {
  return (
    <div className="text-center">
      <div className="text-[10px] uppercase font-bold text-stone-500">{t}</div>
      <div className={`text-[15px] font-bold ${v ? color : "text-stone-400"}`}>{v ? `${signo}${n(v)}` : "0"}</div>
    </div>
  );
}

function Trazabilidad({ lote }) {
  const [r, setR] = useState(null);
  const [error, setError] = useState(null);
  useEffect(() => { pedir(`/inventario/trazabilidad/${lote}`).then(setR).catch((e) => setError(mensajeError(e))); }, [lote]);
  if (error) return <Aviso>{error}</Aviso>;
  if (!r) return <Loader2 className="animate-spin text-stone-400 mx-auto my-2" size={18} />;
  const s = r.resumen;
  return (
    <div className="mt-2 pt-2 border-t border-stone-200 text-sm text-stone-700 space-y-1">
      <div>Producido el {fechaCorta(r.lote.fecha_elaboracion)} por {r.lote.operario || "—"} · {r.lote.proceso || ""}</div>
      {r.lote.lote_materia_prima && <div>Materia prima: {r.lote.lote_materia_prima}</div>}
      {r.movimientos.length === 0 && <div className="text-stone-500">Todavía no se ha despachado.</div>}
      {r.movimientos.map((m, i) => (
        <div key={i} className="flex justify-between">
          <span>{fechaCorta(String(m.fecha_registro).slice(0, 10))} · {m.tipo === "despacho_agente" ? "Despacho" : "Devolución"} · {m.agente || "—"}</span>
          <b className={m.tipo === "despacho_agente" ? "text-red-700" : "text-emerald-700"}>{m.tipo === "despacho_agente" ? "−" : "+"}{n(m.cantidad)}</b>
        </div>
      ))}
      <div className="font-bold">Vendido: {n(s.vendido)} · Saldo: {n(s.saldo)}</div>
    </div>
  );
}

function Asistente() {
  const [texto, setTexto] = useState("");
  const [chat, setChat] = useState([]);
  const [espera, setEspera] = useState(false);
  const ejemplos = ["¿Cuántas unidades hay?", "¿Cuáles son los lotes más viejos?", "¿Qué se despachó hoy?", "¿Qué se devolvió ayer?"];
  async function enviar(q) {
    const t = (q ?? texto).trim();
    if (!t || espera) return;
    setTexto(""); setEspera(true);
    setChat((c) => [...c, { quien: "yo", t }]);
    try {
      const r = await enviarJSON("/chatbot", { texto: t });
      setChat((c) => [...c, { quien: "bot", t: r.respuesta, filas: r.filas }]);
    } catch (e) {
      setChat((c) => [...c, { quien: "bot", t: mensajeError(e) }]);
    }
    setEspera(false);
  }
  return (
    <div className="bg-white border border-stone-200 rounded-2xl p-4 shadow-sm">
      <h3 className="font-bold text-stone-900 mb-2">Pregunte al asistente</h3>
      <div className="flex flex-wrap gap-2 mb-3">
        {ejemplos.map((e) => <button key={e} type="button" onClick={() => enviar(e)} className="text-[13px] px-3 py-2 rounded-full border border-stone-300 bg-stone-50 active:bg-stone-100">{e}</button>)}
      </div>
      <div className="space-y-2 mb-3">
        {chat.map((m, i) => (
          <div key={i} className={m.quien === "yo" ? "text-right" : ""}>
            <div className={`inline-block text-left max-w-[92%] px-3 py-2 rounded-2xl text-[15px] ${m.quien === "yo" ? "bg-teal-700 text-white" : "bg-stone-100 text-stone-900"}`}>
              {m.t}
              {m.filas?.length > 0 && (
                <div className="mt-2 text-[13px] space-y-0.5">
                  {m.filas.slice(0, 12).map((f, j) => (
                    <div key={j}>{f.lote ? `${f.lote} · ${f.producto || ""} · ${n(f.saldo_final ?? f.cantidad ?? f.despachado)}` : `${f.agente || ""} ${f.movimiento || ""} ${n(f.cantidad ?? f.despachado)}`}</div>
                  ))}
                  {m.filas.length > 12 && <div>… y {m.filas.length - 12} más</div>}
                </div>
              )}
            </div>
          </div>
        ))}
        {espera && <Loader2 className="animate-spin text-stone-400" size={18} />}
      </div>
      <form onSubmit={(e) => { e.preventDefault(); enviar(); }} className="flex gap-2">
        <input value={texto} onChange={(e) => setTexto(e.target.value)} maxLength={300} placeholder="Ej: cuánto queda de mozzarella"
          className="flex-1 text-base px-3 py-3 border border-stone-300 rounded-xl" />
        <button type="submit" aria-label="Enviar" className="w-12 rounded-xl bg-teal-700 text-white flex items-center justify-center"><Send size={20} /></button>
      </form>
    </div>
  );
}

export default function Inventario() {
  const [fecha, setFecha] = useState(hoyISO());
  const [d, setD] = useState(null);
  const [error, setError] = useState(null);
  const [soloSaldo, setSoloSaldo] = useState(true);
  const [abierto, setAbierto] = useState(null);

  useEffect(() => {
    let vigente = true;
    setD(null); setError(null);
    pedir(`/inventario/diario?fecha=${fecha}`).then((r) => vigente && setD(r)).catch((e) => vigente && setError(mensajeError(e)));
    return () => { vigente = false; };
  }, [fecha]);

  const filas = (d?.filas || []).filter((f) => !soloSaldo || f.saldo_final > 0 || f.producido || f.despachado || f.devuelto);
  const primero = filas.find((f) => f.saldo_final > 0)?.lote;

  return (
    <div className="max-w-md mx-auto px-4 py-4 space-y-4">
      <div className="bg-white border border-stone-200 rounded-2xl p-4 shadow-sm">
        <h2 className="text-lg font-bold text-stone-900">Inventario y trazabilidad</h2>
        <p className="text-sm text-stone-500 mb-3">Producto terminado, del lote más viejo al más nuevo. Cada día empieza con lo que quedó el día anterior.</p>
        <label className="text-[11px] font-bold uppercase text-stone-500">Día</label>
        <input type="date" value={fecha} max={hoyISO()} onChange={(e) => e.target.value && setFecha(e.target.value)}
          className="w-full text-base px-3 py-3 border border-stone-300 rounded-xl mb-2" />
        <label className="flex items-center gap-2 text-sm text-stone-700">
          <input type="checkbox" checked={soloSaldo} onChange={(e) => setSoloSaldo(e.target.checked)} className="w-5 h-5" />
          Ocultar lotes sin saldo y sin movimiento
        </label>
      </div>

      {error && <Aviso>{error}</Aviso>}
      {!d && !error && <Loader2 className="animate-spin text-stone-400 mx-auto" />}
      {d && (
        <>
          <div className="grid grid-cols-5 gap-0.5 bg-stone-900 text-white rounded-2xl px-1 py-3">
            {[["Inicio", d.totales.saldo_inicial], ["Prod.", d.totales.producido], ["Devol.", d.totales.devuelto], ["Desp.", d.totales.despachado], ["Final", d.totales.saldo_final]].map(([t, v]) => (
              <div key={t} className="text-center"><div className="text-[10px] uppercase opacity-70">{t}</div><div className="font-bold text-[13px] break-all">{n(v)}</div></div>
            ))}
          </div>
          {filas.length === 0 && <p className="text-sm text-stone-500 text-center">No hay inventario ni movimientos ese día.</p>}
          {filas.map((f) => (
            <div key={f.lote} className={`bg-white rounded-2xl p-3 shadow-sm border-2 ${f.lote === primero ? "border-amber-400" : "border-stone-200"}`}>
              <button type="button" onClick={() => setAbierto(abierto === f.lote ? null : f.lote)} className="w-full text-left">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="font-extrabold text-stone-900 tracking-wide">{f.lote}</div>
                    <div className="text-sm text-stone-600">{f.producto || "—"}</div>
                    <div className="text-xs text-stone-500">Producido {fechaCorta(f.fecha_produccion)} · {f.dias} día(s){f.vence ? ` · vence ${fechaCorta(f.vence)}` : ""}</div>
                  </div>
                  {f.lote === primero && <span className="text-[11px] font-bold bg-amber-100 text-amber-800 px-2 py-1 rounded-full whitespace-nowrap">Sale primero</span>}
                  {abierto === f.lote ? <ChevronUp size={18} /> : <ChevronDown size={18} />}
                </div>
                <div className="grid grid-cols-5 gap-1 mt-2 pt-2 border-t border-stone-100">
                  <Celda t="Inicio" v={f.saldo_inicial} signo="" color="text-stone-800" />
                  <Celda t="Prod." v={f.producido} signo="+" color="text-emerald-700" />
                  <Celda t="Devol." v={f.devuelto} signo="+" color="text-emerald-700" />
                  <Celda t="Desp." v={f.despachado} signo="−" color="text-red-700" />
                  <Celda t="Final" v={f.saldo_final} signo="" color="text-teal-900" />
                </div>
              </button>
              {abierto === f.lote && <Trazabilidad lote={f.lote} />}
            </div>
          ))}
        </>
      )}
      <Asistente />
    </div>
  );
}
