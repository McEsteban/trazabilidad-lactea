import { useState, useEffect, useMemo } from "react";
import { Check, Loader2, AlertTriangle } from "lucide-react";
import { Barra, Cel, Entrada, EntradaDigitos, SelectorNombre, Total, Tabla, hoyISO, fechaCorta, num, kg, pesoTexto } from "./Hoja.jsx";
import { FileDown } from "lucide-react";
import { API_BASE, comoLista, pedir, enviarJSON, mensajeError, Aviso, Opciones, btnPrimario, aNumero, ClaveOperario } from "./ui.jsx";

// Digital versions of the plant's paper sheets, with the same layout:
//   F-FRA  Portioning (landscape sheet)
//   F-EMP  Cheese packaging and processing (portrait sheet; used by Packaging and Mozzarella)
// Anything that can be chosen (product, brand, pack size, names) is picked with buttons or lists.
const CFG = {
  "F-FRA": {
    titulo: "Portioning",
    equipo: ["Scale", "Vacuum sealer"],
    responsables: ["Portioning lead", "Packaging lead", "Packaging 2 and records"],
  },
  "F-EMP": {
    titulo: "Cheese packaging and processing",
    equipo: ["Mill", "Scale", "Other", "Hand sealer", "Vacuum sealer", "Plate sealer"],
    responsables: ["Team member 1", "Team member 2", "Team member 3"],
  },
};

// Today's date in Costa Rica time (same as the server), regardless of the device time zone
const VACIO = () => ({
  tanda: "", fecha: hoyISO(), producto: "", marca: "", catalogoId: "", operarioId: "", revisadoPor: "", clave: "",
  mp: [{ tipo: "", lote: "", cantidad: "" }],
  recortes: [{ cantidad: "" }], pt: [{ cantidad: "" }], unidadesTotal: "",
  aditivos: [{ tipo: "Fiber / cellulose anti-caking agent", lote: "", cantidad: "" }, { tipo: "Starch anti-caking agent", lote: "", cantidad: "" }],
  empaque: [
    { tipo: "Cling film", dimensiones: "", lote: "", utilizadas: "", desechadas: "" },
    { tipo: "Label", dimensiones: "", lote: "", utilizadas: "", desechadas: "" },
    { tipo: "Bag", dimensiones: "", lote: "", utilizadas: "", desechadas: "" },
  ],
  bolsas: [{ tipo: "Bag", dimensiones: "", lote: "", utilizadas: "", desechadas: "" }],
  etiquetas: [{ tipo: "Label", lote: "", utilizadas: "" }],
  equipo: {}, responsables: {}, horaInicio: "", horaFinal: "", observaciones: "",
});

// Same calculation the server does (the server has the final word when saving)
function calcular(formulario, d, kgU) {
  const mp = d.mp.reduce((a, f) => a + num(f.cantidad), 0);
  const rec = d.recortes.reduce((a, f) => a + num(f.cantidad), 0);
  if (formulario === "F-FRA") {
    const pt = d.pt.reduce((a, f) => a + num(f.cantidad), 0);
    const unidades = d.unidadesTotal !== "" ? parseInt(d.unidadesTotal) : kgU ? Math.round(pt / kgU) : null;
    const merma = mp - pt - rec;
    return { mp, rec, pt, unidades, sobrante: rec, merma, pct: mp ? (100 * merma) / mp : null };
  }
  const unidades = d.unidadesTotal !== "" ? parseInt(d.unidadesTotal) : null;
  const pt = unidades !== null && kgU ? unidades * kgU : 0;
  const sobrante = mp - pt;
  return { mp, rec: 0, pt, unidades, sobrante, merma: null, pct: mp ? (100 * sobrante) / mp : null };
}

export default function FormularioProduccion({ tipo, formulario }) {
  const cfg = CFG[formulario];
  const esFracc = formulario === "F-FRA";
  const [d, setD] = useState(VACIO);
  const [catalogo, setCatalogo] = useState([]);
  const [operarios, setOperarios] = useState([]);
  const [lotesMP, setLotesMP] = useState([]);
  const [sugerido, setSugerido] = useState(null);
  const [loading, setLoading] = useState(true);
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState(null);
  const [guardado, setGuardado] = useState(null);

  // Only the products of this type that can be produced (there is no portioned yogurt)
  useEffect(() => {
    setLoading(true);
    Promise.all([pedir(`/prod/catalogo?tipo=${encodeURIComponent(tipo)}`), pedir(`/operarios?tipo=${encodeURIComponent(tipo)}`), pedir("/materia-prima")])
      .then(([c, o, m]) => { setCatalogo(comoLista(c)); setOperarios(comoLista(o)); setLotesMP(comoLista(m)); })
      .catch((e) => setError(mensajeError(e)))
      .finally(() => setLoading(false));
  }, [tipo]);

  const set = (k, v) => setD((x) => ({ ...x, [k]: v }));
  const productos = useMemo(() => [...new Set(catalogo.map((c) => c.producto))], [catalogo]);
  const marcas = useMemo(() => [...new Set(catalogo.filter((c) => c.producto === d.producto).map((c) => c.marca))], [catalogo, d.producto]);
  const presentaciones = catalogo.filter((c) => c.producto === d.producto && c.marca === d.marca);
  const elegido = catalogo.find((c) => String(c.id) === String(d.catalogoId));
  const kgU = elegido?.kg_por_unidad ?? null;

  useEffect(() => { if (marcas.length === 1 && d.marca !== marcas[0]) setD((x) => ({ ...x, marca: marcas[0] })); }, [marcas]);
  useEffect(() => { if (presentaciones.length === 1 && String(d.catalogoId) !== String(presentaciones[0].id)) set("catalogoId", String(presentaciones[0].id)); }, [d.producto, d.marca, catalogo]);

  useEffect(() => {
    setSugerido(null);
    if (!d.catalogoId || !d.fecha) return;
    let vigente = true;
    pedir(`/prod/lote-sugerido?catalogo_id=${d.catalogoId}&fecha=${d.fecha}&tanda=${d.tanda || 1}`).then((r) => vigente && setSugerido(r)).catch(() => {});
    return () => { vigente = false; };
  }, [d.catalogoId, d.fecha, d.tanda]);

  // Packaging according to the coding catalog: bag type and dimensions (width x length)
  const dimCatalogo = elegido?.empaque_ancho && elegido?.empaque_largo ? `${elegido.empaque_ancho}x${elegido.empaque_largo}` : "";
  const tipoEmpaque = (elegido?.empaque || "").trim();
  const materialPlastico = /autoadherible|cling/i.test(tipoEmpaque) ? "Cling film" : "Bag";
  useEffect(() => {
    if (!elegido) return;
    setD((x) => ({
      ...x,
      bolsas: x.bolsas.map((b, i) => (i === 0 ? { ...b, dimensiones: dimCatalogo } : b)),
      empaque: x.empaque.map((m) => (m.tipo === materialPlastico ? { ...m, dimensiones: dimCatalogo } : m)),
    }));
  }, [d.catalogoId]);

  const loteRecortes = sugerido ? sugerido.codigo_lote.slice(0, 2) + "99" + sugerido.codigo_lote.slice(4) : null;
  const t = calcular(formulario, d, kgU);
  const cuadra = esFracc ? t.merma >= -0.05 : t.sobrante >= -0.05;

  const faltan = [
    !d.fecha || d.fecha > hoyISO() ? "the production date" : null,
    !d.catalogoId ? "the product, brand and pack size" : null,
    d.catalogoId && !d.tanda ? "the batch (1 to 5)" : null,
    d.tanda && sugerido?.ya_existe ? "another batch (that one is already recorded)" : null,
    !d.mp.some((f) => num(f.cantidad) > 0) ? "the raw material quantity" : null,
    esFracc && !d.pt.some((f) => num(f.cantidad) > 0) ? "the finished product quantities" : null,
    !esFracc && !(parseInt(d.unidadesTotal) > 0) ? "the units produced" : null,
    !d.operarioId ? "who is recording" : null,
    d.operarioId && d.clave.length < 4 ? "the PIN of who is recording" : null,
  ].filter(Boolean);

  const lineasEmpaque = () => (esFracc ? [...d.bolsas, ...d.etiquetas] : d.empaque);

  async function enviar() {
    setEnviando(true); setError(null);
    try {
      const linea = (f) => ({ tipo: f.tipo || null, lote: f.lote || null, dimensiones: f.dimensiones || null,
        cantidad_kg: aNumero(f.cantidad), unidades: f.utilizadas !== undefined ? parseInt(f.utilizadas) || null : null,
        unidades_desechadas: f.desechadas !== undefined ? parseInt(f.desechadas) || null : null });
      const r = await enviarJSON("/prod/registros", {
        tipo, tanda: parseInt(d.tanda), catalogo_id: parseInt(d.catalogoId), operario_id: parseInt(d.operarioId), clave: d.clave, fecha_elaboracion: d.fecha,
        revisado_por: d.revisadoPor,
        materias_primas: d.mp.map(linea), recortes: esFracc ? d.recortes.map(linea) : [], aditivos: esFracc ? [] : d.aditivos.map(linea),
        producto_terminado: esFracc ? d.pt.map((f) => ({ cantidad_kg: aNumero(f.cantidad) })) : [],
        materiales: lineasEmpaque().map(linea),
        equipo: Object.fromEntries(Object.entries(d.equipo).filter(([, v]) => v)),
        responsables: Object.fromEntries(Object.entries(d.responsables).filter(([, v]) => v)),
        hora_inicio: d.horaInicio || null, hora_final: d.horaFinal || null, observaciones: d.observaciones,
        unidades_total: d.unidadesTotal !== "" ? parseInt(d.unidadesTotal) : null,
      });
      setGuardado(r);
    } catch (e) { setError(mensajeError(e)); } finally { setEnviando(false); set("clave", ""); }
  }

  function reiniciar() { setD(VACIO()); setGuardado(null); setError(null); pedir("/materia-prima").then((m) => setLotesMP(comoLista(m))).catch(() => {}); window.scrollTo?.({ top: 0 }); }

  if (loading) return <div className="flex justify-center py-16"><Loader2 className="animate-spin text-teal-700" size={32} /></div>;

  if (guardado) {
    return (
      <div className="bg-white border border-stone-200 rounded-2xl p-5 shadow-sm text-center">
        <div className="w-16 h-16 rounded-full bg-emerald-50 text-emerald-600 flex items-center justify-center mx-auto mb-4"><Check size={30} strokeWidth={3} /></div>
        <h2 className="text-xl font-bold text-stone-900 mb-2">Record saved</h2>
        <span className="inline-block bg-teal-50 text-teal-800 font-bold text-xl px-4 py-2 rounded-full">Lot {guardado.codigo_lote}</span>
        <p className="text-sm text-stone-500 mt-2">Expires: {fechaCorta(guardado.fecha_vencimiento)}{esFracc && ` · Trimmings: ${guardado.lote_recortes}`}</p>
        <div className="mt-4 text-left space-y-1.5">
          <Total etiqueta="Raw material" valor={kg(guardado.mp_total_kg)} />
          <Total etiqueta="Finished product" valor={`${kg(guardado.pt_total_kg)} · ${guardado.unidades_total ?? "—"} units`} />
          {esFracc && <Total etiqueta="Trimmings (leftover)" valor={kg(guardado.recortes_total_kg)} />}
          {esFracc
            ? <Total etiqueta="Loss" valor={`${kg(guardado.merma_kg)}${guardado.merma_pct !== null ? ` (${Number(guardado.merma_pct).toFixed(1)} %)` : ""}`} />
            : <Total etiqueta="Leftover" valor={`${kg(guardado.sobrante_kg)}${guardado.merma_pct !== null ? ` (${Number(guardado.merma_pct).toFixed(1)} %)` : ""}`} />}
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

  return (
    <div className="space-y-4">
      {error && <Aviso>{error}</Aviso>}
      <datalist id="lotes-mp">{lotesMP.map((m) => <option key={m.lote_mp} value={m.lote_mp} />)}</datalist>
      <datalist id="nombres">{operarios.map((o) => <option key={o.id} value={o.nombre} />)}</datalist>

      {/* ---------- Sheet header ---------- */}
      <div>
        <div className="border border-stone-400 bg-white px-3 py-2 text-center">
          <div className="text-[11px] font-bold text-stone-500">{formulario} · {tipo}</div>
          <div className="text-[13px] font-extrabold uppercase text-stone-900">{cfg.titulo}</div>
        </div>
        <div className="grid grid-cols-2 gap-0">
          <Cel etiqueta="Production date"><Entrada type="date" value={d.fecha} max={hoyISO()} onChange={(e) => set("fecha", e.target.value)} /></Cel>
          <Cel etiqueta="Recorded by">
            <select value={d.operarioId} onChange={(e) => setD((x) => ({ ...x, operarioId: e.target.value, clave: "" }))} className="w-full text-base px-2 py-2 border border-stone-300 rounded-md bg-white">
              <option value="">Choose…</option>
              {operarios.map((o) => <option key={o.id} value={o.id}>{o.nombre}</option>)}
            </select>
          </Cel>
        </div>
        <Cel etiqueta={esFracc ? "Product" : "Product name"}>
          <select value={d.producto} onChange={(e) => setD((x) => ({ ...x, producto: e.target.value, marca: "", catalogoId: "" }))}
            className="w-full text-base px-2 py-2 border border-stone-300 rounded-md bg-white">
            <option value="">Choose the product…</option>
            {productos.map((p) => <option key={p} value={p}>{p}</option>)}
          </select>
        </Cel>
        {d.producto && (
          <Cel etiqueta="Brand">
            <Opciones valor={d.marca} onChange={(v) => setD((x) => ({ ...x, marca: v, catalogoId: "" }))} opciones={marcas.map((m) => ({ valor: m, etiqueta: m }))} />
          </Cel>
        )}
        {d.marca && (
          <Cel etiqueta="Pack size">
            <Opciones valor={d.catalogoId} onChange={(v) => set("catalogoId", v)} opciones={presentaciones.map((c) => ({ valor: String(c.id), etiqueta: c.presentacion }))} />
          </Cel>
        )}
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
        {/* The lot label, like the sticker stuck on the sheet */}
        <div className="border-2 border-dashed border-teal-600 bg-white px-3 py-2 text-center mt-0">
          <div className="text-[10px] font-bold uppercase tracking-wide text-stone-500">Lot · compare with the physical label</div>
          <div className="text-2xl font-extrabold tracking-wider text-teal-900">{d.tanda && sugerido?.codigo_lote ? sugerido.codigo_lote : "Choose the batch"}</div>
          <div className="text-xs text-stone-700">Expires: {sugerido ? fechaCorta(sugerido.fecha_vencimiento) : "—"} · Net weight: {pesoTexto(kgU)}</div>
        </div>
        {elegido && (
          <div className="border border-stone-300 bg-stone-50 px-3 py-1.5 text-xs text-stone-600">
            Packaging per catalog: <b>{tipoEmpaque && tipoEmpaque !== "NA" ? tipoEmpaque : "no data"}</b>
            {dimCatalogo && <> · bag of <b>{elegido.empaque_ancho} × {elegido.empaque_largo}</b></>}
          </div>
        )}
      </div>

      {/* ---------- Raw material ---------- */}
      <div>
        <Barra>Raw material</Barra>
        <Tabla filas={d.mp} onChange={(v) => set("mp", v)} nueva={() => ({ tipo: "", lote: "", cantidad: "" })} listaLotes="lotes-mp"
          columnas={esFracc
            ? [{ k: "lote", label: "Lot", fr: 1.2 }, { k: "cantidad", label: "Quantity (kg)", fr: 1, tipo: "num", ph: "0.0" }]
            : [{ k: "tipo", label: "Raw material", fr: 1.1, ph: "E.g. Semi-hard" }, { k: "lote", label: "Lot", fr: 1.1 }, { k: "cantidad", label: "Qty (kg)", fr: 0.9, tipo: "num", ph: "0.0" }]} />
        <Total etiqueta="Total raw material" valor={kg(t.mp)} />
      </div>

      {/* ---------- Trimmings (portioning) / Additives (packaging) ---------- */}
      {esFracc ? (
        <div>
          <Barra>Trimmings</Barra>
          <div className="border border-stone-300 bg-white px-3 py-1.5 text-xs text-stone-600">Trimmings lot: <b>{loteRecortes || "—"}</b></div>
          <Tabla filas={d.recortes} onChange={(v) => set("recortes", v)} nueva={() => ({ cantidad: "" })}
            columnas={[{ k: "cantidad", label: "Quantity (kg)", tipo: "num", ph: "0.0" }]} />
          <Total etiqueta="Total trimmings" valor={kg(t.rec)} />
        </div>
      ) : (
        <div>
          <Barra>Additives</Barra>
          <Tabla fija filas={d.aditivos} onChange={(v) => set("aditivos", v)}
            columnas={[{ k: "tipo", label: "Additive", fr: 1.3, fijo: true }, { k: "lote", label: "Lot", fr: 1 }, { k: "cantidad", label: "Qty", fr: 0.8, tipo: "num" }]} />
        </div>
      )}

      {/* ---------- Finished product ---------- */}
      <div>
        <Barra>Finished product</Barra>
        {esFracc ? (
          <>
            <Tabla filas={d.pt} onChange={(v) => set("pt", v)} nueva={() => ({ cantidad: "" })}
              columnas={[{ k: "cantidad", label: "Quantity (kg)", fr: 1, tipo: "num", ph: "0.0" }, { k: "u", label: "Units", fr: 0.8, fijo: true }]}
              calculados={{ u: (f) => (kgU && num(f.cantidad) > 0 ? `${Math.round(num(f.cantidad) / kgU)} units` : "—") }}
            />
            <Total etiqueta="Total quantity" valor={kg(t.pt)} />
            <Cel etiqueta={kgU ? `Total units · computed with ${pesoTexto(kgU)} per unit` : "Total units"}>
              <Entrada type="text" inputMode="numeric" value={d.unidadesTotal} placeholder={t.unidades !== null ? String(t.unidades) : "0"}
                onChange={(e) => set("unidadesTotal", e.target.value.replace(/\D/g, ""))} />
            </Cel>
          </>
        ) : (
          <>
            <Cel etiqueta="Units produced">
              <Entrada type="text" inputMode="numeric" value={d.unidadesTotal} onChange={(e) => set("unidadesTotal", e.target.value.replace(/\D/g, ""))} />
              {kgU && parseInt(d.unidadesTotal) > 0 && <p className="text-xs text-stone-500 mt-1">{d.unidadesTotal} × {pesoTexto(kgU)} = {kg(t.pt)}</p>}
            </Cel>
            <Total etiqueta="Quantities (raw material)" valor={kg(t.mp)} />
          </>
        )}
      </div>

      {/* ---------- Packaging ---------- */}
      {esFracc ? (
        <>
          <div>
            <Barra>Bag</Barra>
            <Tabla filas={d.bolsas} onChange={(v) => set("bolsas", v)} nueva={() => ({ tipo: "Bag", dimensiones: "", lote: "", utilizadas: "", desechadas: "" })}
              columnas={[{ k: "lote", label: "Lot", fr: 1.1 }, { k: "dimensiones", label: "Size", fr: 0.9, ph: "14x20" }, { k: "utilizadas", label: "Used", fr: 0.8, tipo: "int" }, { k: "desechadas", label: "Wasted", fr: 0.8, tipo: "int" }]} />
          </div>
          <div>
            <Barra>Label</Barra>
            <Tabla filas={d.etiquetas} onChange={(v) => set("etiquetas", v)} nueva={() => ({ tipo: "Label", lote: "", utilizadas: "" })}
              columnas={[{ k: "lote", label: "Lot", fr: 1.2 }, { k: "utilizadas", label: "Units", fr: 0.8, tipo: "int" }]} />
          </div>
        </>
      ) : (
        <div>
          <Barra>Packaging material</Barra>
          <Tabla fija filas={d.empaque} onChange={(v) => set("empaque", v)}
            columnas={[{ k: "tipo", label: "Material", fr: 1.25, fijo: true }, { k: "dimensiones", label: "Size", fr: 0.9, ph: "2x18" }, { k: "lote", label: "Lot", fr: 1 }, { k: "utilizadas", label: "Used", fr: 0.65, tipo: "int" }, { k: "desechadas", label: "Wasted", fr: 0.65, tipo: "int" }]} />
        </div>
      )}

      {/* ---------- Equipment used ---------- */}
      <div>
        <Barra>Equipment used</Barra>
        <div className="grid grid-cols-2 gap-0">
          {cfg.equipo.map((e) => (
            <Cel key={e} etiqueta={e}>
              <EntradaDigitos value={d.equipo[e] || ""} placeholder="#" onChange={(v) => setD((x) => ({ ...x, equipo: { ...x.equipo, [e]: v } }))} />
            </Cel>
          ))}
        </div>
      </div>

      {/* ---------- People and schedule ---------- */}
      <div>
        <Barra>{esFracc ? "Responsible" : "Team members"}</Barra>
        <div className="grid grid-cols-1 gap-0">
          {cfg.responsables.map((r) => (
            <Cel key={r} etiqueta={r}>
              <SelectorNombre value={d.responsables[r] || ""} onChange={(v) => setD((x) => ({ ...x, responsables: { ...x.responsables, [r]: v } }))} operarios={operarios} />
            </Cel>
          ))}
        </div>
        <div className="grid grid-cols-2 gap-0">
          <Cel etiqueta="Start time"><Entrada type="time" value={d.horaInicio} onChange={(e) => set("horaInicio", e.target.value)} /></Cel>
          <Cel etiqueta="End time"><Entrada type="time" value={d.horaFinal} onChange={(e) => set("horaFinal", e.target.value)} /></Cel>
        </div>
        <Cel etiqueta="Notes"><textarea rows={2} value={d.observaciones} onChange={(e) => set("observaciones", e.target.value)} className="w-full text-base px-2 py-2 border border-stone-300 rounded-md" /></Cel>
        <Cel etiqueta="Reviewed by"><SelectorNombre value={d.revisadoPor} onChange={(v) => set("revisadoPor", v)} operarios={operarios} /></Cel>
      </div>

      {/* ---------- Balance (what the system calculates) ---------- */}
      <div className={`rounded-xl border px-4 py-3 text-sm ${cuadra ? "bg-teal-50 border-teal-100 text-teal-900" : "bg-red-50 border-red-100 text-red-800"}`}>
        <b className="block text-[15px] mb-1.5">Calculated balance</b>
        <div className="flex justify-between"><span>Raw material</span><b>{kg(t.mp)}</b></div>
        <div className="flex justify-between"><span>Finished product</span><b>{kg(t.pt)}{t.unidades !== null && ` · ${t.unidades} units`}</b></div>
        {esFracc && <div className="flex justify-between"><span>Trimmings (leftover)</span><b>{kg(t.rec)}</b></div>}
        {esFracc
          ? <div className="flex justify-between mt-1 pt-1 border-t border-black/10"><span>Loss</span><b>{kg(t.merma)}{t.pct !== null && ` (${t.pct.toFixed(1)} %)`}</b></div>
          : <div className="flex justify-between mt-1 pt-1 border-t border-black/10"><span>Leftover</span><b>{kg(t.sobrante)}{t.pct !== null && ` (${t.pct.toFixed(1)} %)`}</b></div>}
        {!cuadra && <p className="mt-2 flex gap-1.5"><AlertTriangle size={16} className="flex-shrink-0 mt-0.5" /> More came out than the raw material. Check the quantities.</p>}
      </div>

      {d.operarioId && <ClaveOperario value={d.clave} onChange={(v) => set("clave", v)} nombre={operarios.find((o) => String(o.id) === String(d.operarioId))?.nombre} />}
      {faltan.length > 0 && <p className="text-sm text-stone-500">Still missing: {faltan.join(", ")}.</p>}
      <button onClick={enviar} disabled={faltan.length > 0 || enviando} className={btnPrimario}>{enviando ? "Sending…" : "Sign and send"}</button>
    </div>
  );
}
