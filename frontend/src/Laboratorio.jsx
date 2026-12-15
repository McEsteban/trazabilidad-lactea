import { useState, useEffect } from "react";
import { Check, Loader2, FileDown } from "lucide-react";
import { Stepper, evalRange } from "./Medidor.jsx";
import Historial from "./Historial.jsx";
import {
  API_BASE, comoLista, pedir, enviarJSON, mensajeError, ProgressBar, Row, Cabecera, Etiqueta, Aviso,
  Opciones, selectClasses, inputClasses, btnPrimario, btnSecundario, aNumero, soloNumero, ClaveOperario,
} from "./ui.jsx";

const VACIO = {
  productoId: "", tipoMuestra: "producto_terminado", proveedorId: "", lote: "", responsable: "",
  medidas: {}, noAplica: {}, conformes: {}, temperatura: "", observaciones: "", clave: "",
};

const RESULTADO = {
  conforme: { titulo: "CONFORMING", detalle: "Every evaluated test is within the expected values.", clases: "bg-emerald-50 text-emerald-800 border-emerald-200" },
  no_conforme: { titulo: "NON-CONFORMING", detalle: "Some tests are out of range or non-conforming.", clases: "bg-red-50 text-red-800 border-red-200" },
  pendiente: { titulo: "PENDING", detalle: "There were no tests that could be evaluated.", clases: "bg-stone-100 text-stone-700 border-stone-300" },
};

export default function Laboratorio() {
  const [step, setStep] = useState(0);
  const [data, setData] = useState(VACIO);
  const [productos, setProductos] = useState([]);
  const [operarios, setOperarios] = useState([]);
  const [proveedores, setProveedores] = useState([]);
  const [delProducto, setDelProducto] = useState([]);   // suppliers that bring the chosen product
  const [verTodos, setVerTodos] = useState(false);
  const [pruebas, setPruebas] = useState({ numericas: [], sensoriales: [] });
  const [loading, setLoading] = useState(true);
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState(null);
  const [resultado, setResultado] = useState(null);

  useEffect(() => {
    Promise.all([pedir("/lab/productos"), pedir("/operarios?area=Laboratory"), pedir("/proveedores")])
      .then(([p, o, v]) => { setProductos(comoLista(p)); setOperarios(comoLista(o)); setProveedores(comoLista(v)); })
      .catch((e) => setError(mensajeError(e)))
      .finally(() => setLoading(false));
  }, []);

  // When the product is chosen: its tests and ranges, and the suppliers that bring it
  useEffect(() => {
    setPruebas({ numericas: [], sensoriales: [] });
    setDelProducto([]);
    setVerTodos(false);
    setData((d) => ({ ...d, medidas: {}, noAplica: {}, conformes: {}, proveedorId: "" }));
    if (!data.productoId) return;
    let vigente = true;
    pedir(`/lab/productos/${data.productoId}/pruebas`).then((r) => vigente && setPruebas(r)).catch(() => {});
    pedir(`/productos/${data.productoId}/proveedores`).then((r) => vigente && setDelProducto(comoLista(r))).catch(() => {});
    return () => { vigente = false; };
  }, [data.productoId]);

  const set = (k, v) => setData((d) => ({ ...d, [k]: v }));
  const numericas = pruebas.numericas.map((p) => ({ id: p.id, nombre: p.prueba, unidad: p.unidad || "", valor_min: p.valor_min, valor_max: p.valor_max }));
  const fundido = !!pruebas.producto?.aplica_fundido;
  const productoNombre = productos.find((p) => String(p.id) === String(data.productoId))?.nombre || "—";
  const listaProveedores = !verTodos && delProducto.length > 0 ? delProducto : proveedores;
  const proveedorNombre = proveedores.find((p) => String(p.id) === String(data.proveedorId))?.nombre;
  const operarioNombre = operarios.find((o) => String(o.id) === String(data.responsable))?.nombre;
  const fundidoPendiente = fundido && data.conformes["Melt"] === undefined;
  const paso0Listo = data.productoId && data.lote.trim() && data.responsable && (data.tipoMuestra === "producto_terminado" || data.proveedorId);

  function setMedida(id, v) { setData((d) => ({ ...d, medidas: { ...d.medidas, [id]: v } })); }
  function toggleNoAplica(id) {
    setData((d) => {
      const noAplica = { ...d.noAplica, [id]: !d.noAplica[id] };
      const medidas = { ...d.medidas };
      if (noAplica[id]) delete medidas[id];
      return { ...d, noAplica, medidas };
    });
  }
  function setConforme(prueba, v) { setData((d) => ({ ...d, conformes: { ...d.conformes, [prueba]: v } })); }

  async function enviar() {
    setEnviando(true); setError(null);
    try {
      const r = await enviarJSON("/lab/analisis", {
        producto_id: parseInt(data.productoId),
        lote: data.lote.trim(),
        tipo_muestra: data.tipoMuestra,
        proveedor_id: data.tipoMuestra === "materia_prima" ? parseInt(data.proveedorId) : null,
        operario_id: parseInt(data.responsable),
        clave: data.clave,
        temperatura_prueba: aNumero(data.temperatura),
        observaciones: data.observaciones,
        numericas: numericas
          .filter((p) => !data.noAplica[p.id] && aNumero(data.medidas[p.id]) !== null)
          .map((p) => ({ prueba: p.nombre, valor: aNumero(data.medidas[p.id]) })),
        conformes: Object.entries(data.conformes).map(([prueba, conforme]) => ({ prueba, conforme })),
      });
      setResultado(r); setStep(3); set("clave", "");
    } catch (e) { setError(mensajeError(e)); set("clave", ""); } finally { setEnviando(false); }
  }

  function reiniciar() { setData(VACIO); setResultado(null); setError(null); setStep(0); }

  if (loading) return <div className="min-h-screen flex items-center justify-center"><Loader2 className="animate-spin text-teal-700" size={32} /></div>;
  const res = resultado ? RESULTADO[resultado.resultado] || RESULTADO.pendiente : null;

  return (
    <div className="min-h-screen bg-stone-50 flex justify-center px-4 py-8">
      <div className="w-full max-w-md">
        <Cabecera letra="L" titulo="Laboratory" subtitulo="Sample analysis · Demo plant" />
        {error && <Aviso>{error}</Aviso>}
        {step < 3 && <ProgressBar step={step} />}

        <div className="bg-white border border-stone-200 rounded-2xl p-5 shadow-sm">
          {step === 0 && (
            <>
              <p className="text-sm font-bold text-teal-800 mb-1">Step 1 of 3</p>
              <h2 className="text-xl font-bold text-stone-900 mb-4">Which sample are you analyzing?</h2>

              <Etiqueta>Product</Etiqueta>
              <select value={data.productoId} onChange={(e) => set("productoId", e.target.value)} className={selectClasses}>
                <option value="">Select the product…</option>
                {productos.map((p) => <option key={p.id} value={p.id}>{p.nombre}</option>)}
              </select>

              <Etiqueta>Lot <span className="font-normal text-stone-500">· numbers only, exactly as on the label</span></Etiqueta>
              <input type="text" inputMode="numeric" pattern="[0-9]*" autoComplete="off" value={data.lote} placeholder="E.g. 3042262871"
                onChange={(e) => set("lote", e.target.value.replace(/\D/g, ""))} className={inputClasses} />

              <Etiqueta>Sample type</Etiqueta>
              <Opciones valor={data.tipoMuestra} onChange={(v) => set("tipoMuestra", v)}
                opciones={[{ valor: "producto_terminado", etiqueta: "Finished product" }, { valor: "materia_prima", etiqueta: "Raw material" }]} />

              {data.tipoMuestra === "materia_prima" && (
                <>
                  <Etiqueta>Supplier</Etiqueta>
                  <select value={data.proveedorId} onChange={(e) => set("proveedorId", e.target.value)} className={selectClasses}>
                    <option value="">Select the supplier…</option>
                    {listaProveedores.map((p) => <option key={p.id} value={p.id}>{p.nombre}</option>)}
                  </select>
                  {data.productoId && delProducto.length > 0 && (
                    <button type="button" onClick={() => setVerTodos((v) => !v)} className="mt-2 text-sm font-semibold text-teal-800 underline">
                      {verTodos ? "Show only those that bring this product" : "My supplier is not listed: show all"}
                    </button>
                  )}
                </>
              )}

              <Etiqueta>Your name</Etiqueta>
              <select value={data.responsable} onChange={(e) => set("responsable", e.target.value)} className={selectClasses}>
                <option value="">Select your name…</option>
                {operarios.map((o) => <option key={o.id} value={o.id}>{o.nombre}</option>)}
              </select>

              <button onClick={() => setStep(1)} disabled={!paso0Listo} className={`${btnPrimario} mt-6`}>Continue</button>
            </>
          )}

          {step === 1 && (
            <>
              <p className="text-sm font-bold text-teal-800 mb-1">Step 2 of 3</p>
              <h2 className="text-xl font-bold text-stone-900 mb-4">Laboratory tests</h2>

              {numericas.length === 0 ? (
                <Aviso tipo="aviso">This product has no physicochemical parameters defined yet.</Aviso>
              ) : (
                numericas.map((p) => (
                  <Stepper key={p.id} variable={p} value={data.medidas[p.id]} onChange={setMedida}
                    noAplica={!!data.noAplica[p.id]} onToggleNoAplica={toggleNoAplica} />
                ))
              )}

              <p className="text-xs font-bold uppercase tracking-wide text-stone-500 mt-6 mb-3">Sensory analysis</p>
              {pruebas.sensoriales.map((s) => (
                <div key={s.prueba} className="mb-4">
                  <div className="text-[15px] font-semibold text-stone-800">
                    {s.prueba}{s.obligatoria && <span className="text-red-600"> *</span>}
                  </div>
                  {s.descripcion && <div className="text-[13px] text-stone-500 mb-2">Expected: {s.descripcion}</div>}
                  <Opciones valor={data.conformes[s.prueba] === undefined ? null : data.conformes[s.prueba]}
                    onChange={(v) => setConforme(s.prueba, v)}
                    opciones={[{ valor: true, etiqueta: "Conforming" }, { valor: false, etiqueta: "Non-conforming", malo: true }]} />
                </div>
              ))}

              {fundido && (
                <>
                  <Etiqueta nota="· optional">Melt test temperature (°C)</Etiqueta>
                  <input type="text" inputMode="decimal" value={data.temperatura} placeholder="E.g. 400"
                    onChange={(e) => set("temperatura", soloNumero(e.target.value))} className={inputClasses} />
                </>
              )}

              <Etiqueta nota="· optional">Notes</Etiqueta>
              <textarea value={data.observaciones} onChange={(e) => set("observaciones", e.target.value)} rows={2}
                className={inputClasses} placeholder="E.g. high pH, low salt taste" />

              {fundidoPendiente && <p className="text-sm text-red-600 mt-3">The melt test is required for this product.</p>}
              <div className="flex gap-3 mt-6">
                <button onClick={() => setStep(0)} className={`${btnSecundario} w-1/3`}>Back</button>
                <button onClick={() => setStep(2)} disabled={fundidoPendiente} className={`${btnPrimario} flex-1`}>Review</button>
              </div>
            </>
          )}

          {step === 2 && (
            <>
              <p className="text-sm font-bold text-teal-800 mb-1">Step 3 of 3</p>
              <h2 className="text-xl font-bold text-stone-900 mb-2">Review before sending</h2>
              <div className="divide-y divide-stone-200 mb-2">
                <Row k="Product" v={productoNombre} />
                <Row k="Lot" v={data.lote} />
                <Row k="Sample" v={data.tipoMuestra === "materia_prima" ? `Raw material · ${proveedorNombre || ""}` : "Finished product"} />
                {numericas.filter((p) => !data.noAplica[p.id]).map((p) => {
                  const v = data.medidas[p.id];
                  return <Row key={p.id} k={p.nombre} v={v === undefined || v === "" ? "—" : `${v} ${p.unidad}`} bad={evalRange(p, v) === "bad"} />;
                })}
                {Object.entries(data.conformes).map(([k, v]) => <Row key={k} k={k} v={v ? "Conforming" : "Non-conforming"} bad={!v} />)}
              </div>
              <p className="text-sm text-stone-500">The system will check each value against the product's range when you send it.</p>
              <ClaveOperario value={data.clave} onChange={(v) => set("clave", v)} nombre={operarioNombre} className="mb-5" />
              <div className="flex gap-3">
                <button onClick={() => setStep(1)} className={`${btnSecundario} w-1/3`}>Back</button>
                <button onClick={enviar} disabled={enviando || data.clave.length < 4} className={`${btnPrimario} flex-1`}>{enviando ? "Saving…" : "Sign and send"}</button>
              </div>
            </>
          )}

          {step === 3 && resultado && (
            <div className="text-center py-2">
              <div className="w-16 h-16 rounded-full bg-emerald-50 text-emerald-600 flex items-center justify-center mx-auto mb-4"><Check size={30} strokeWidth={3} /></div>
              <h2 className="text-xl font-bold text-stone-900 mb-3">Analysis saved</h2>
              <div className={`border rounded-xl px-4 py-4 mb-4 ${res.clases}`}>
                <div className="text-[13px] font-semibold mb-1">Result</div>
                <div className="text-2xl font-extrabold">{res.titulo}</div>
                <div className="text-sm mt-1.5">{res.detalle}</div>
              </div>
              <div className="text-left divide-y divide-stone-200 mb-2">
                {resultado.detalle.map((d) => (
                  <Row key={d.prueba} k={d.prueba}
                    v={d.tipo === "numerica" ? `${d.valor} ${d.unidad || ""}` : d.conforme ? "Conforming" : "Non-conforming"}
                    bad={d.dentro_rango === false} />
                ))}
              </div>
              <a href={`${API_BASE}/reportes/laboratorio/${resultado.id}.pdf`} target="_blank" rel="noreferrer"
                className="flex items-center justify-center gap-2 w-full mt-4 py-4 rounded-xl border-2 border-teal-700 text-teal-800 font-bold text-[17px]">
                <FileDown size={20} /> Download PDF
              </a>
              <button onClick={reiniciar} className={`${btnPrimario} mt-3`}>Record another analysis</button>
            </div>
          )}
        </div>

        <Historial titulo="Latest analyses" url="/lab/analisis?limit=15" recargar={resultado?.id}
          fila={(r) => ({ titulo: `${r.producto} · lot ${r.lote}`, detalle: `${new Date(r.fecha_registro).toLocaleString("en-US", { dateStyle: "short", timeStyle: "short" })} · ${r.operario} · ${r.resultado === "conforme" ? "Conforming" : r.resultado === "no_conforme" ? "NON-conforming" : "Pending"}` })}
          pdf={(r) => `/reportes/laboratorio/${r.id}.pdf`} />
      </div>
    </div>
  );
}
