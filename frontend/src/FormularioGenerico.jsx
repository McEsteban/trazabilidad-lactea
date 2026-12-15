import { useState, useEffect, useMemo } from "react";
import { Check, Plus, Trash2, Loader2, AlertTriangle } from "lucide-react";
import { Barra, Cel, Entrada, EntradaDigitos, SelectorNombre, Total, Tabla, hoyISO, fechaCorta, num, kg } from "./Hoja.jsx";
import { FileDown } from "lucide-react";
import { API_BASE, comoLista, pedir, enviarJSON, mensajeError, Aviso, Opciones, btnPrimario, aNumero, soloNumero, ClaveOperario } from "./ui.jsx";

// Production sheets filled in with ingredient rows and process data:
//   F-ANA Analog production · F-PAN Bakery cheese production · F-AHU Smoked cheese production
//   F-DES-E Product into dehydration · F-DES-S Dehydrated product out
// Each sheet is described in HOJAS; the screen follows the order of the paper sheet.
const fijas = (...items) => items.flatMap(([nombre, n = 1, extra = {}]) => Array.from({ length: n }, () => ({ nombre, lote: "", cantidad: "", ...extra })));

const HOJAS = {
  "F-ANA": {
    titulo: "Analog production", producto: true, nombreProducto: "Product",
    libres: 0,
    fijas: () => fijas(["Dairy protein base"], ["Vegetable fat", 2], ["Cheese", 4], ["Salt"], ["Lactic acid"], ["Sodium citrate"],
      ["Flavoring"], ["Coloring"], ["Other", 2, { libre: true }], ["Water", 1, { sinLote: true }]),
    proceso: ["Kettle", "Scale", "Conditioning time (min)", "Cooking time (min)", "Molding time (min)", "Cooking temperature (°C)", "Number of molds"],
    producida: "Quantity produced (kg)",
  },
  "F-PAN": {
    titulo: "Bakery cheese production", producto: true,
    libres: 4,
    fijas: () => fijas(["Sodium citrate"], ["Starch", 2], ["Salt", 2], ["Water", 1, { sinLote: true }]),
    proceso: ["Kettle", "Scale", "Conditioning time (min)", "Cooking time (min)", "Cooking temperature (°C)", "Number of molds"],
    producida: "Quantity produced (kg)",
  },
  "F-AHU": {
    titulo: "Smoked cheese production", producto: true,
    libres: 4, fijas: () => [], proceso: [], producida: "Quantity produced (kg)",
  },
  "F-PAS": { titulo: "Pasteurization", pasteur: true, libres: 0, fijas: () => [], proceso: [], producida: "Total out (kg)" },
  "F-DES-E": { titulo: "Product into dehydration", producto: true, entrada: true },
  "F-DES-S": { titulo: "Dehydrated product out", salida: true },
};

const nuevoEstado = (hoja) => ({
  tanda: "", fecha: hoyISO(), operarioId: "", revisadoPor: "", producto: "", marca: "", catalogoId: "", clave: "",
  libres: Array.from({ length: hoja.libres || 0 }, () => ({ nombre: "", lote: "", cantidad: "" })),
  fijas: hoja.fijas ? hoja.fijas() : [],
  proceso: {}, horaInicio: "", horaFinal: "", producida: "", observaciones: "",
  entradas: [{ lote: "", cantidad: "" }],
  quesos: [{ lote: "", producto: "", proveedor: "", cantidad: "" }], sales: [{ lote: "", cantidad: "" }], cajon: "",
  loteOrigen: "", pesos: [{ cantidad: "" }], loteManual: "",
});

function Renglones({ filas, onChange, nueva, ph = "0.0" }) {  // simple list of weights
  return (
    <div className="border border-stone-300">
      {filas.map((f, i) => (
        <div key={i} className="grid gap-1.5 items-center px-1.5 py-1.5 border-t first:border-t-0 border-stone-200 bg-white" style={{ gridTemplateColumns: "1fr 28px" }}>
          <Entrada type="text" inputMode="decimal" value={f.cantidad} placeholder={ph}
            onChange={(e) => onChange(filas.map((x, j) => (j === i ? { ...x, cantidad: soloNumero(e.target.value) } : x)))} className="!px-1.5 !py-1.5" />
          <button type="button" onClick={() => filas.length > 1 && onChange(filas.filter((_, j) => j !== i))} className={`p-1 ${filas.length > 1 ? "text-red-600" : "text-stone-300"}`} aria-label="Remove"><Trash2 size={16} /></button>
        </div>
      ))}
      <button type="button" onClick={() => onChange([...filas, nueva()])} className="flex items-center gap-1 w-full justify-center border-t border-stone-200 bg-stone-50 text-teal-800 font-bold text-sm py-2">
        <Plus size={16} /> Add row
      </button>
    </div>
  );
}

export default function FormularioGenerico({ tipo, formulario, loteManual = false }) {
  const hoja = HOJAS[formulario];
  const [d, setD] = useState(() => nuevoEstado(hoja));
  const [catalogo, setCatalogo] = useState([]);
  const [operarios, setOperarios] = useState([]);
  const [lotesMP, setLotesMP] = useState([]);
  const [abiertos, setAbiertos] = useState([]);       // dehydration output: lots that went in
  const [sugerido, setSugerido] = useState(null);
  const [loading, setLoading] = useState(true);
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState(null);
  const [guardado, setGuardado] = useState(null);
  const set = (k, v) => setD((x) => ({ ...x, [k]: v }));

  useEffect(() => {
    setLoading(true);
    const pedidos = [pedir(`/operarios?tipo=${encodeURIComponent(tipo)}`), pedir("/materia-prima")];
    if (hoja.producto && !loteManual) pedidos.push(pedir(`/prod/catalogo?tipo=${encodeURIComponent(tipo)}`));
    if (hoja.salida) pedidos.push(pedir("/prod/deshidratado/lotes-abiertos"));
    Promise.all(pedidos)
      .then(([o, m, extra]) => {
        setOperarios(comoLista(o)); setLotesMP(comoLista(m));
        if (hoja.producto && !loteManual) setCatalogo(comoLista(extra)); if (hoja.salida) setAbiertos(comoLista(extra));
      })
      .catch((e) => setError(mensajeError(e)))
      .finally(() => setLoading(false));
  }, [tipo]);

  const productos = useMemo(() => [...new Set(catalogo.map((c) => c.producto))], [catalogo]);
  const marcas = useMemo(() => [...new Set(catalogo.filter((c) => c.producto === d.producto).map((c) => c.marca))], [catalogo, d.producto]);
  const presentaciones = catalogo.filter((c) => c.producto === d.producto && c.marca === d.marca);
  useEffect(() => { if (productos.length === 1 && d.producto !== productos[0]) setD((x) => ({ ...x, producto: productos[0], marca: "", catalogoId: "" })); }, [productos]);
  useEffect(() => { if (marcas.length === 1 && d.marca !== marcas[0]) setD((x) => ({ ...x, marca: marcas[0] })); }, [marcas, d.marca]);
  useEffect(() => { if (presentaciones.length === 1 && String(d.catalogoId) !== String(presentaciones[0].id)) set("catalogoId", String(presentaciones[0].id)); }, [d.producto, d.marca, d.catalogoId, catalogo]);

  useEffect(() => {
    setSugerido(null);
    if (!hoja.producto || !d.catalogoId || !d.fecha) return;
    let vigente = true;
    pedir(`/prod/lote-sugerido?catalogo_id=${d.catalogoId}&fecha=${d.fecha}&tanda=${d.tanda || 1}`).then((r) => vigente && setSugerido(r)).catch(() => {});
    return () => { vigente = false; };
  }, [d.catalogoId, d.fecha, d.tanda]);

  const lote = abiertos.find((a) => a.lote === d.loteOrigen);
  // ---- totals (the server repeats the calculation when saving)
  const ingredientes = [...d.libres, ...d.fijas];
  const mp = hoja.pasteur
    ? d.entradas.reduce((a, f) => a + num(f.cantidad), 0)
    : hoja.entrada
    ? d.quesos.reduce((a, f) => a + num(f.cantidad), 0) + d.sales.reduce((a, f) => a + num(f.cantidad), 0)
    : hoja.salida ? Number(lote?.entrada_kg || 0) : ingredientes.reduce((a, f) => a + num(f.cantidad), 0);
  const salidaKg = hoja.salida ? d.pesos.reduce((a, f) => a + num(f.cantidad), 0) : num(d.producida);
  const hayBalance = !hoja.entrada;
  const merma = mp - salidaKg;
  const pct = mp ? (100 * merma) / mp : null;
  const cuadra = !hayBalance || merma >= -0.05;

  const faltan = [
    !d.fecha || d.fecha > hoyISO() ? "the date" : null,
    hoja.producto && !loteManual && !d.catalogoId ? "the product, brand and pack size" : null,
    hoja.producto && !loteManual && d.catalogoId && !d.tanda ? "the batch (1 to 5)" : null,
    hoja.producto && !loteManual && d.tanda && sugerido?.ya_existe ? "another batch (that one is already recorded)" : null,
    loteManual && d.loteManual.length !== 10 ? "the lot (10 digits)" : null,
    hoja.salida && !d.loteOrigen ? "the outgoing lot" : null,
    hoja.pasteur && mp <= 0 ? "the incoming lots with their weight" : null,
    !hoja.salida && !hoja.entrada && !hoja.pasteur && mp <= 0 ? "the raw material quantities" : null,
    hoja.entrada && mp <= 0 ? "the cheese quantities" : null,
    (hoja.producida && num(d.producida) <= 0) ? "the quantity produced" : null,
    hoja.salida && salidaKg <= 0 ? "the outgoing net weights" : null,
    !d.operarioId ? "who is recording" : null,
    d.operarioId && d.clave.length < 4 ? "the PIN of who is recording" : null,
  ].filter(Boolean);

  async function enviar() {
    setEnviando(true); setError(null);
    try {
      const ingr = (f) => ({ tipo: f.nombre || null, lote: f.lote || null, cantidad_kg: aNumero(f.cantidad) });
      const proceso = { ...Object.fromEntries(Object.entries(d.proceso).filter(([, v]) => v)), ...(d.cajon ? { "Bin #": d.cajon } : {}) };
      const cuerpo = {
        tipo, tanda: d.tanda ? parseInt(d.tanda) : null, operario_id: parseInt(d.operarioId), clave: d.clave, fecha_elaboracion: d.fecha, revisado_por: d.revisadoPor,
        observaciones: d.observaciones, proceso, hora_inicio: d.horaInicio || null, hora_final: d.horaFinal || null,
        catalogo_id: hoja.producto && !loteManual ? parseInt(d.catalogoId) : null,
        lote_manual: loteManual ? d.loteManual : null,
      };
      if (hoja.entrada) {
        cuerpo.materias_primas = d.quesos.map((f) => ({ tipo: f.producto || null, lote: f.lote || null, detalle: f.proveedor || null, cantidad_kg: aNumero(f.cantidad) }));
        cuerpo.aditivos = d.sales.map((f) => ({ tipo: "Salt", lote: f.lote || null, cantidad_kg: aNumero(f.cantidad) }));
      } else if (hoja.pasteur) {
        cuerpo.materias_primas = d.entradas.filter((f) => num(f.cantidad) > 0 || f.lote).map((f) => ({ lote: f.lote || null, cantidad_kg: aNumero(f.cantidad) }));
        cuerpo.producto_terminado = [{ cantidad_kg: aNumero(d.producida) }];
      } else if (hoja.salida) {
        cuerpo.lote_origen = d.loteOrigen;
        cuerpo.producto_terminado = d.pesos.map((f) => ({ cantidad_kg: aNumero(f.cantidad) }));
      } else {
        cuerpo.materias_primas = ingredientes.filter((f) => num(f.cantidad) > 0 || f.lote).map(ingr);
        cuerpo.producto_terminado = [{ cantidad_kg: aNumero(d.producida) }];
      }
      setGuardado(await enviarJSON("/prod/registros", cuerpo));
    } catch (e) { setError(mensajeError(e)); } finally { setEnviando(false); set("clave", ""); }
  }

  function reiniciar() {
    setD(nuevoEstado(hoja)); setGuardado(null); setError(null);
    pedir("/materia-prima").then((m) => setLotesMP(comoLista(m))).catch(() => {});
    if (hoja.salida) pedir("/prod/deshidratado/lotes-abiertos").then((a) => setAbiertos(comoLista(a))).catch(() => {});
    window.scrollTo?.({ top: 0 });
  }

  if (loading) return <div className="flex justify-center py-16"><Loader2 className="animate-spin text-teal-700" size={32} /></div>;

  if (guardado) {
    return (
      <div className="bg-white border border-stone-200 rounded-2xl p-5 shadow-sm text-center">
        <div className="w-16 h-16 rounded-full bg-emerald-50 text-emerald-600 flex items-center justify-center mx-auto mb-4"><Check size={30} strokeWidth={3} /></div>
        <h2 className="text-xl font-bold text-stone-900 mb-2">Record saved</h2>
        <span className="inline-block bg-teal-50 text-teal-800 font-bold text-xl px-4 py-2 rounded-full">Lot {guardado.codigo_lote}</span>
        {guardado.fecha_vencimiento && <p className="text-sm text-stone-500 mt-2">Expires: {fechaCorta(guardado.fecha_vencimiento)}</p>}
        <div className="mt-4 text-left space-y-1.5">
          <Total etiqueta={hoja.salida || hoja.pasteur ? "In" : "Raw material"} valor={kg(guardado.mp_total_kg)} />
          {!hoja.entrada && <Total etiqueta={hoja.salida || hoja.pasteur ? "Out" : "Produced"} valor={kg(guardado.pt_total_kg)} />}
          {guardado.merma_kg !== null && <Total etiqueta="Loss" valor={`${kg(guardado.merma_kg)}${guardado.merma_pct !== null ? ` (${Number(guardado.merma_pct).toFixed(1)} %)` : ""}`} />}
        </div>
        {guardado.advertencias?.map((a, i) => <div key={i} className="mt-3 text-left"><Aviso tipo="aviso">{a}</Aviso></div>)}
        <a href={`${API_BASE}/reportes/produccion/${guardado.registro_id}.pdf`} target="_blank" rel="noreferrer"
          className="flex items-center justify-center gap-2 w-full mt-4 py-4 rounded-xl border-2 border-teal-700 text-teal-800 font-bold text-[17px]">
          <FileDown size={20} /> Download PDF
        </a>
        <button onClick={reiniciar} className={`${btnPrimario} mt-6`}>Record another</button>
      </div>
    );
  }

  const setIngr = (lista, i, k, v) => set(lista, d[lista].map((f, j) => (j === i ? { ...f, [k]: v } : f)));
  const filaIngrediente = (f, lista, i, quitar) => (
    <div key={`${lista}${i}`} className="grid gap-1.5 items-center px-1.5 py-1.5 border-t border-stone-200 bg-white" style={{ gridTemplateColumns: "1.2fr 1fr 0.8fr" + (quitar ? " 28px" : "") }}>
      {f.libre || lista === "libres"
        ? <Entrada type="text" value={f.nombre} placeholder="Raw material" onChange={(e) => setIngr(lista, i, "nombre", e.target.value)} className="!px-1.5 !py-1.5" />
        : <div className="text-[13px] font-semibold text-stone-800 leading-tight">{f.nombre}</div>}
      {f.sinLote
        ? <div className="text-[11px] text-stone-500">N/A</div>
        : <EntradaDigitos value={f.lote} onChange={(v) => setIngr(lista, i, "lote", v)} className="!px-1.5 !py-1.5" />}
      <Entrada type="text" inputMode="decimal" value={f.cantidad} placeholder="0.0" onChange={(e) => setIngr(lista, i, "cantidad", soloNumero(e.target.value))} className="!px-1.5 !py-1.5" />
      {quitar && <button type="button" onClick={() => d.libres.length > 1 && set("libres", d.libres.filter((_, j) => j !== i))} className={`p-1 ${d.libres.length > 1 ? "text-red-600" : "text-stone-300"}`} aria-label="Remove"><Trash2 size={16} /></button>}
    </div>
  );

  return (
    <div className="space-y-4">
      {error && <Aviso>{error}</Aviso>}
      <datalist id="lotes-mp">{lotesMP.map((m) => <option key={m.lote_mp} value={m.lote_mp} />)}</datalist>
      <datalist id="nombres">{operarios.map((o) => <option key={o.id} value={o.nombre} />)}</datalist>

      {/* ---------- Header ---------- */}
      <div>
        <div className="border border-stone-400 bg-white px-3 py-2 text-center">
          <div className="text-[11px] font-bold text-stone-500">{formulario} · {tipo}</div>
          <div className="text-[13px] font-extrabold uppercase text-stone-900">{hoja.titulo}</div>
        </div>
        <div className="grid grid-cols-2 gap-0">
          <Cel etiqueta={hoja.salida ? "Output date" : hoja.entrada ? "Input date" : hoja.pasteur ? "Pasteurization date" : "Production date"}>
            <Entrada type="date" value={d.fecha} max={hoyISO()} onChange={(e) => set("fecha", e.target.value)} />
          </Cel>
          <Cel etiqueta="Responsible">
            <select value={d.operarioId} onChange={(e) => setD((x) => ({ ...x, operarioId: e.target.value, clave: "" }))} className="w-full text-base px-2 py-2 border border-stone-300 rounded-md bg-white">
              <option value="">Choose…</option>
              {operarios.map((o) => <option key={o.id} value={o.id}>{o.nombre}</option>)}
            </select>
          </Cel>
        </div>
        {hoja.producto && loteManual && (
          <div className="border-2 border-dashed border-teal-600 bg-white px-3 py-3">
            <div className="text-[10px] font-bold uppercase tracking-wide text-stone-500 mb-1">Lot number · {tipo}</div>
            <EntradaDigitos value={d.loteManual} maxLength={10} onChange={(v) => set("loteManual", v)} placeholder="All 10 digits" className="text-center !text-2xl font-extrabold tracking-wider" />
            <div className="text-xs text-stone-600 mt-1.5 text-center">{d.loteManual.length}/10 digits · typed exactly as on the sheet</div>
          </div>
        )}
        {hoja.producto && !loteManual && (<>
          <Cel etiqueta="Product">
            <select value={d.producto} onChange={(e) => setD((x) => ({ ...x, producto: e.target.value, marca: "", catalogoId: "" }))} className="w-full text-base px-2 py-2 border border-stone-300 rounded-md bg-white">
              <option value="">Choose the product…</option>
              {productos.map((p) => <option key={p} value={p}>{p}</option>)}
            </select>
            {productos.length === 0 && <p className="text-xs text-amber-700 mt-1.5">This type has no product in the catalog yet.</p>}
          </Cel>
          {d.producto && marcas.length > 1 && <Cel etiqueta="Brand"><Opciones valor={d.marca} onChange={(v) => setD((x) => ({ ...x, marca: v, catalogoId: "" }))} opciones={marcas.map((m) => ({ valor: m, etiqueta: m }))} /></Cel>}
          {d.marca && <Cel etiqueta="Pack size"><Opciones valor={d.catalogoId} onChange={(v) => set("catalogoId", v)} opciones={presentaciones.map((c) => ({ valor: String(c.id), etiqueta: c.presentacion }))} /></Cel>}
          {d.catalogoId && <Cel etiqueta="Batch (1 to 5)">
          <div className="flex gap-2">
            {[1, 2, 3, 4, 5].map((n) => (
              <button key={n} type="button" data-tanda={n} onClick={() => set("tanda", String(n))}
                className={`flex-1 py-3 rounded-xl font-extrabold text-xl border-2 ${String(d.tanda) === String(n) ? "bg-teal-700 text-white border-teal-700" : "bg-white text-stone-700 border-stone-300 active:bg-stone-100"}`}>{n}</button>
            ))}
          </div>
          {sugerido?.tandas_usadas?.length > 0 && <p className="text-xs text-stone-500 mt-1.5">Batches already recorded that day for this product: {sugerido.tandas_usadas.join(", ")}</p>}
          {d.tanda && sugerido?.ya_existe && <p className="text-xs text-red-700 font-semibold mt-1.5">That batch is already recorded. Choose another one.</p>}
        </Cel>}
          <div className="border-2 border-dashed border-teal-600 bg-white px-3 py-2 text-center">
            <div className="text-[10px] font-bold uppercase tracking-wide text-stone-500">Lot · compare with the physical label</div>
            <div className="text-2xl font-extrabold tracking-wider text-teal-900">{d.tanda && sugerido?.codigo_lote ? sugerido.codigo_lote : "Choose the batch"}</div>
            <div className="text-xs text-stone-700">Expires: {sugerido ? fechaCorta(sugerido.fecha_vencimiento) : "—"}</div>
          </div>
        </>)}
        {hoja.salida && (
          <Cel etiqueta="Outgoing lot">
            {abiertos.length === 0 && <Aviso tipo="aviso">There are no lots waiting for output. Record the dehydration input first.</Aviso>}
            <div className="space-y-2">
              {abiertos.map((a) => (
                <button key={a.lote} type="button" onClick={() => set("loteOrigen", a.lote)}
                  className={`w-full text-left px-3 py-2.5 rounded-xl border-2 ${d.loteOrigen === a.lote ? "bg-teal-700 text-white border-teal-700" : "bg-white text-stone-800 border-stone-300"}`}>
                  <div className="font-bold">{a.lote} · {a.producto} {a.presentacion}</div>
                  <div className="text-[13px] opacity-80">In on {fechaCorta(a.fecha_entrada)} · bin {a.cajon || "—"} · {kg(Number(a.entrada_kg))}</div>
                </button>
              ))}
            </div>
          </Cel>
        )}
        {(hoja.entrada || hoja.salida) && <Cel etiqueta="Bin #"><EntradaDigitos value={d.cajon} onChange={(v) => set("cajon", v)} /></Cel>}
      </div>

      {/* ---------- Ingredients (analog, baker's cheese, smoked) ---------- */}
      {hoja.pasteur && (
        <div>
          <Barra>Lots going into pasteurization</Barra>
          <Tabla filas={d.entradas} onChange={(v) => set("entradas", v)} nueva={() => ({ lote: "", cantidad: "" })} listaLotes="lotes-mp"
            columnas={[{ k: "lote", label: "Lot", fr: 1.2 }, { k: "cantidad", label: "Weight (kg)", fr: 1, tipo: "num", ph: "0.0" }]} />
          <Total etiqueta="Total in" valor={kg(mp)} />
        </div>
      )}
      {!hoja.entrada && !hoja.salida && !hoja.pasteur && (
        <div>
          <Barra>Raw materials</Barra>
          <div className="border border-stone-300">
            <div className="grid gap-1.5 bg-stone-200 px-1.5 py-1 text-[10px] font-bold uppercase text-stone-600" style={{ gridTemplateColumns: "1.2fr 1fr 0.8fr" + (d.libres.length ? " 28px" : "") }}>
              <div>Raw material</div><div>Lot</div><div>Qty (kg)</div>{d.libres.length > 0 && <div />}
            </div>
            {d.libres.map((f, i) => filaIngrediente(f, "libres", i, true))}
            {hoja.libres > 0 && (
              <button type="button" onClick={() => set("libres", [...d.libres, { nombre: "", lote: "", cantidad: "" }])}
                className="flex items-center gap-1 w-full justify-center border-t border-stone-200 bg-stone-50 text-teal-800 font-bold text-sm py-2"><Plus size={16} /> Add row</button>
            )}
            {d.fijas.map((f, i) => filaIngrediente(f, "fijas", i, false))}
          </div>
          <Total etiqueta="Total" valor={kg(mp)} />
        </div>
      )}

      {/* ---------- Dehydration input: cheese and salt ---------- */}
      {hoja.entrada && (<>
        <div>
          <Barra>Cheese</Barra>
          <Tabla filas={d.quesos} onChange={(v) => set("quesos", v)} nueva={() => ({ lote: "", producto: "", proveedor: "", cantidad: "" })} listaLotes="lotes-mp"
            columnas={[{ k: "lote", label: "Lot", fr: 1 }, { k: "producto", label: "Product", fr: 1.1 }, { k: "proveedor", label: "Supplier", fr: 1 }, { k: "cantidad", label: "Net qty", fr: 0.8, tipo: "num", ph: "0.0" }]} />
        </div>
        <div>
          <Barra>Salt</Barra>
          <Tabla filas={d.sales} onChange={(v) => set("sales", v)} nueva={() => ({ lote: "", cantidad: "" })}
            columnas={[{ k: "lote", label: "Lot", fr: 1.2 }, { k: "cantidad", label: "Quantity (kg)", fr: 1, tipo: "num", ph: "0.0" }]} />
          <Total etiqueta="Total in" valor={kg(mp)} />
        </div>
      </>)}

      {/* ---------- Dehydration output: net weights ---------- */}
      {hoja.salida && (
        <div>
          <Barra>Net quantity (kg)</Barra>
          <Renglones filas={d.pesos} onChange={(v) => set("pesos", v)} nueva={() => ({ cantidad: "" })} />
          <Total etiqueta="Total out" valor={kg(salidaKg)} />
        </div>
      )}

      {/* ---------- Process ---------- */}
      {hoja.proceso?.length > 0 && (
        <div>
          <Barra>Process</Barra>
          <div className="grid grid-cols-2 gap-0">
            {hoja.proceso.map((p) => (
              <Cel key={p} etiqueta={p}>
                <Entrada type="text" inputMode="decimal" value={d.proceso[p] || ""} onChange={(e) => setD((x) => ({ ...x, proceso: { ...x.proceso, [p]: soloNumero(e.target.value) } }))} />
              </Cel>
            ))}
          </div>
        </div>
      )}
      {!hoja.entrada && !hoja.salida && (
        <div className="grid grid-cols-2 gap-0">
          <Cel etiqueta="Start time"><Entrada type="time" value={d.horaInicio} onChange={(e) => set("horaInicio", e.target.value)} /></Cel>
          <Cel etiqueta="End time"><Entrada type="time" value={d.horaFinal} onChange={(e) => set("horaFinal", e.target.value)} /></Cel>
        </div>
      )}
      {hoja.producida && (
        <Cel etiqueta={hoja.producida}><Entrada type="text" inputMode="decimal" value={d.producida} placeholder="0.0" onChange={(e) => set("producida", soloNumero(e.target.value))} /></Cel>
      )}

      <div>
        <Cel etiqueta="Notes"><textarea rows={2} value={d.observaciones} onChange={(e) => set("observaciones", e.target.value)} className="w-full text-base px-2 py-2 border border-stone-300 rounded-md" /></Cel>
        <Cel etiqueta="Reviewed by"><SelectorNombre value={d.revisadoPor} onChange={(v) => set("revisadoPor", v)} operarios={operarios} /></Cel>
      </div>

      {/* ---------- Mass balance ---------- */}
      {hayBalance && (
        <div className={`rounded-xl border px-4 py-3 text-sm ${cuadra ? "bg-teal-50 border-teal-100 text-teal-900" : "bg-red-50 border-red-100 text-red-800"}`}>
          <b className="block text-[15px] mb-1.5">Calculated balance</b>
          <div className="flex justify-between"><span>{hoja.salida ? "Into dehydration" : hoja.pasteur ? "Into pasteurization" : "Raw material"}</span><b>{kg(mp)}</b></div>
          <div className="flex justify-between"><span>{hoja.salida || hoja.pasteur ? "Out" : "Produced"}</span><b>{kg(salidaKg)}</b></div>
          <div className="flex justify-between mt-1 pt-1 border-t border-black/10"><span>{hoja.salida ? "Drying loss" : "Loss"}</span><b>{kg(merma)}{pct !== null && ` (${pct.toFixed(1)} %)`}</b></div>
          {!cuadra && <p className="mt-2 flex gap-1.5"><AlertTriangle size={16} className="flex-shrink-0 mt-0.5" /> More came out than went in. Check the quantities.</p>}
        </div>
      )}

      {d.operarioId && <ClaveOperario value={d.clave} onChange={(v) => set("clave", v)} nombre={operarios.find((o) => String(o.id) === String(d.operarioId))?.nombre} />}
      {faltan.length > 0 && <p className="text-sm text-stone-500">Still missing: {faltan.join(", ")}.</p>}
      <button onClick={enviar} disabled={faltan.length > 0 || enviando} className={btnPrimario}>{enviando ? "Sending…" : "Sign and send"}</button>
    </div>
  );
}
