import { useState, useEffect } from "react";
import { Check, Loader2, FileDown, Trash2 } from "lucide-react";
import Historial from "./Historial.jsx";
import ExistenciasMP from "./ExistenciasMP.jsx";
import {
  API_BASE, comoLista, pedir, enviarJSON, mensajeError, Cabecera, Etiqueta, Aviso, Opciones, Row,
  selectClasses, inputClasses, btnPrimario, btnSecundario, aNumero, soloNumero, soloTemperatura, ClaveOperario,
} from "./ui.jsx";

const DESTINOS = ["Producción", "Laboratorio", "Devolución al proveedor", "Otro"];
const num = (t) => aNumero(t) || 0;
const g = (v) => (Math.round(Number(v) * 100) / 100).toLocaleString("es-CR");

const Tarjeta = ({ children }) => <div className="bg-white border border-stone-200 rounded-2xl p-5 shadow-sm">{children}</div>;
const Subtitulo = ({ children }) => <p className="text-xs font-bold uppercase tracking-wide text-stone-500 mt-6 mb-2">{children}</p>;

function Chip({ activo, onClick, children, deshabilitado }) {
  return (
    <button type="button" onClick={onClick} disabled={deshabilitado}
      className={`w-full text-left px-3.5 py-3 rounded-xl border-2 mb-2 ${activo ? "bg-teal-700 text-white border-teal-700" : "bg-white text-stone-800 border-stone-300 active:bg-stone-100"} disabled:opacity-40`}>
      {children}
    </button>
  );
}

// Datos del viaje: chofer, hora de llegada y salida, temperatura del camión
const TRANSPORTE_VACIO = { chofer: "", horaLlegada: "", horaSalida: "", tempCamion: "" };
const transporteApi = (t) => ({ chofer: t.chofer.trim() || null, hora_llegada: t.horaLlegada || null, hora_salida: t.horaSalida || null, temperatura_camion: aNumero(t.tempCamion) });

function Transporte({ t, onChange, requerido }) {
  const set = (k, v) => onChange({ ...t, [k]: v });
  return (
    <>
      <Subtitulo>Transporte</Subtitulo>
      <Etiqueta nota={requerido ? "" : "· opcional"}>Nombre del chofer</Etiqueta>
      <input type="text" value={t.chofer} onChange={(e) => set("chofer", e.target.value)} className={inputClasses} />
      <div className="grid grid-cols-2 gap-3">
        <div><Etiqueta>Hora de llegada</Etiqueta><input type="time" value={t.horaLlegada} onChange={(e) => set("horaLlegada", e.target.value)} className={inputClasses} /></div>
        <div><Etiqueta>Hora de salida</Etiqueta><input type="time" value={t.horaSalida} onChange={(e) => set("horaSalida", e.target.value)} className={inputClasses} /></div>
      </div>
      <Etiqueta nota="· °C">Temperatura del camión</Etiqueta>
      <input type="text" inputMode="decimal" value={t.tempCamion} onChange={(e) => set("tempCamion", soloTemperatura(e.target.value))} placeholder="Ej: 4" className={inputClasses} />
    </>
  );
}

function Imprimir({ id }) {
  return (
    <a href={`${API_BASE}/reportes/movimiento/${id}.pdf`} target="_blank" rel="noreferrer"
      className="flex items-center justify-center gap-2 w-full mt-4 py-4 rounded-xl border-2 border-teal-700 text-teal-800 font-bold text-[17px]">
      <FileDown size={20} /> Imprimir documento para firmar
    </a>
  );
}

function Exito({ titulo, children, onOtro, textoOtro, movimientoId }) {
  return (
    <Tarjeta>
      <div className="text-center py-2">
        <div className="w-16 h-16 rounded-full bg-emerald-50 text-emerald-600 flex items-center justify-center mx-auto mb-4"><Check size={30} strokeWidth={3} /></div>
        <h2 className="text-xl font-bold text-stone-900 mb-2">{titulo}</h2>
        {children}
        {movimientoId && <Imprimir id={movimientoId} />}
        <button onClick={onOtro} className={`${btnPrimario} mt-3`}>{textoOtro}</button>
      </div>
    </Tarjeta>
  );
}

function Selector({ valor, onChange, operarios, clave, onClave }) {
  const nombre = operarios.find((o) => String(o.id) === String(valor))?.nombre;
  return (
    <>
      <Etiqueta>Su nombre</Etiqueta>
      <select value={valor} onChange={(e) => { onChange(e.target.value); onClave(""); }} className={selectClasses}>
        <option value="">Seleccione su nombre…</option>
        {operarios.map((o) => <option key={o.id} value={o.id}>{o.nombre}</option>)}
      </select>
      {valor && <ClaveOperario value={clave} onChange={onClave} nombre={nombre} />}
    </>
  );
}

export default function MateriaPrima() {
  const [grupo, setGrupo] = useState("proveedores");
  const [sub, setSub] = useState({ proveedores: "recibir", agentes: "despachar" });
  const [operarios, setOperarios] = useState([]);
  const [proveedores, setProveedores] = useState([]);
  const [productos, setProductos] = useState([]);
  const [caracteristicas, setCaracteristicas] = useState([]);
  const [recepciones, setRecepciones] = useState([]);
  const [lotesDisp, setLotesDisp] = useState([]);
  const [agentes, setAgentes] = useState([]);
  const [ptDisp, setPtDisp] = useState([]);
  const [loading, setLoading] = useState(true);
  const [errorCarga, setErrorCarga] = useState(null);

  const recargar = () => Promise.all([
    pedir("/mp/recepciones").then((r) => setRecepciones(comoLista(r))),
    pedir("/mp/lotes-disponibles").then((r) => setLotesDisp(comoLista(r))),
    pedir("/agentes/producto-disponible").then((r) => setPtDisp(comoLista(r))),
  ]);
  const cargarProveedores = () => pedir("/proveedores").then((v) => setProveedores(comoLista(v)));
  const cargarAgentes = () => pedir("/agentes").then((v) => setAgentes(comoLista(v)));

  useEffect(() => {
    Promise.all([pedir("/operarios?area=Recepción"), pedir("/lab/productos?para=recepcion"), pedir("/mp/caracteristicas"), cargarProveedores(), cargarAgentes(), recargar()])
      .then(([o, p, c]) => { setOperarios(comoLista(o)); setProductos(comoLista(p)); setCaracteristicas(comoLista(c)); })
      .catch((e) => setErrorCarga(mensajeError(e)))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="min-h-screen flex items-center justify-center"><Loader2 className="animate-spin text-teal-700" size={32} /></div>;

  const SUBS = {
    proveedores: [{ valor: "recibir", etiqueta: "Recibir" }, { valor: "despachar", etiqueta: "Despachar" }, { valor: "existencias", etiqueta: "Existencias" }, { valor: "historial", etiqueta: "Historial" }],
    agentes: [{ valor: "despachar", etiqueta: "Despachar" }, { valor: "recibir", etiqueta: "Recibir" }, { valor: "agentes", etiqueta: "Agentes" }],
  };
  const visible = (g, s) => (grupo === g && sub[g] === s ? "" : "hidden");

  return (
    <div className="min-h-screen bg-stone-50 flex justify-center px-4 py-8">
      <div className="w-full max-w-md">
        <Cabecera letra="R" titulo="Recepción y despacho" subtitulo="Entradas y salidas · Planta demo" />
        {errorCarga && <Aviso>{errorCarga}</Aviso>}
        <div className="mb-3">
          <Opciones valor={grupo} onChange={setGrupo} opciones={[{ valor: "proveedores", etiqueta: "Proveedores" }, { valor: "agentes", etiqueta: "Agentes" }]} />
        </div>
        <div className="mb-5">
          <Opciones valor={sub[grupo]} onChange={(v) => setSub((s) => ({ ...s, [grupo]: v }))} opciones={SUBS[grupo]} />
        </div>
        {/* Todas las secciones quedan montadas para no perder lo que se esté llenando */}
        <div className={visible("proveedores", "recibir")}>
          <Recibir operarios={operarios} proveedores={proveedores} productos={productos} caracteristicas={caracteristicas} recepciones={recepciones} onGuardado={recargar} />
        </div>
        <div className={visible("proveedores", "despachar")}><DespacharMP operarios={operarios} lotes={lotesDisp} onGuardado={recargar} /></div>
        <div className={visible("proveedores", "existencias")}>{grupo === "proveedores" && sub.proveedores === "existencias" && <ExistenciasMP recargar={lotesDisp.length + recepciones.length} />}</div>
        <div className={visible("proveedores", "historial")}><Proveedores proveedores={proveedores} productos={productos} onCambio={cargarProveedores} activo={grupo === "proveedores" && sub.proveedores === "historial"} /></div>
        <div className={visible("agentes", "despachar")}><DespachoAgente operarios={operarios} agentes={agentes} pt={ptDisp} onGuardado={recargar} /></div>
        <div className={visible("agentes", "recibir")}><RecepcionAgente operarios={operarios} agentes={agentes} onGuardado={recargar} activo={grupo === "agentes" && sub.agentes === "recibir"} /></div>
        <div className={visible("agentes", "agentes")}><Agentes agentes={agentes} onCambio={cargarAgentes} activo={grupo === "agentes" && sub.agentes === "agentes"} /></div>
        <Historial titulo="Últimos documentos para imprimir" url="/reportes/movimientos?limit=15"
          fila={(r) => ({ titulo: `N.º ${r.id} · ${({ recepcion_proveedor: "Recepción de proveedor", despacho_mp: "Despacho de materia prima", despacho_agente: "Despacho a agente", recepcion_agente: "Recepción de agente" })[r.tipo] || r.tipo}`, detalle: `${new Date(r.fecha_registro).toLocaleString("es-CR", { dateStyle: "short", timeStyle: "short" })} · ${r.contraparte || "—"} · lote ${r.lotes || "—"}` })}
          pdf={(r) => `/reportes/movimiento/${r.id}.pdf`} />
      </div>
    </div>
  );
}

// ------------------------------------------------------------ PROVEEDORES · RECIBIR
const RECIBO_VACIO = { proveedorId: "", producto: "", lote: "", peso: "", temperatura: "", responsable: "", observaciones: "", conformes: {} };

function Recibir({ operarios, proveedores, productos, caracteristicas, recepciones, onGuardado }) {
  const [d, setD] = useState(RECIBO_VACIO);
  const [tr, setTr] = useState(TRANSPORTE_VACIO);
  const [delProveedor, setDelProveedor] = useState([]);
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState(null);
  const [listo, setListo] = useState(null);
  const set = (k, v) => setD((x) => ({ ...x, [k]: v }));

  useEffect(() => {
    setDelProveedor([]);
    setD((x) => ({ ...x, producto: "" }));
    if (!d.proveedorId) return;
    let vigente = true;
    pedir(`/proveedores/${d.proveedorId}/productos`).then((r) => vigente && setDelProveedor(comoLista(r))).catch(() => {});
    return () => { vigente = false; };
  }, [d.proveedorId]);

  const faltanCaracteristicas = caracteristicas.some((c) => d.conformes[c.nombre] === undefined);
  const peso = aNumero(d.peso);
  const [clave, setClave] = useState("");
  const completo = d.proveedorId && d.producto.trim() && d.lote.trim() && peso > 0 && d.responsable && clave.length >= 4 && !faltanCaracteristicas;

  async function enviar() {
    setEnviando(true); setError(null);
    try {
      const r = await enviarJSON("/mp/recepciones", {
        lote_mp: d.lote.trim(), proveedor_id: parseInt(d.proveedorId), producto: d.producto.trim(), cantidad: peso,
        temperatura: aNumero(d.temperatura), operario_id: parseInt(d.responsable), clave, observaciones: d.observaciones,
        caracteristicas: Object.entries(d.conformes).map(([caracteristica, conforme]) => ({ caracteristica, conforme })),
        ...transporteApi(tr),
      });
      setListo(r); onGuardado();
    } catch (e) { setError(mensajeError(e)); } finally { setEnviando(false); setClave(""); }
  }

  if (listo) {
    return (
      <Exito titulo="Recepción guardada" movimientoId={listo.movimiento_id} textoOtro="Recibir otro lote" onOtro={() => { setD(RECIBO_VACIO); setTr(TRANSPORTE_VACIO); setListo(null); }}>
        <p className="text-stone-600">Lote {listo.lote_mp}</p>
        {listo.no_conformes.length > 0 && (
          <div className="mt-4 text-left"><Aviso tipo="aviso"><b>Características no conformes:</b> {listo.no_conformes.join(", ")}. Avise a Calidad antes de usar este lote.</Aviso></div>
        )}
      </Exito>
    );
  }

  return (
    <>
      <Tarjeta>
        {error && <Aviso>{error}</Aviso>}
        <Etiqueta>Proveedor</Etiqueta>
        <select value={d.proveedorId} onChange={(e) => set("proveedorId", e.target.value)} className={selectClasses}>
          <option value="">Seleccione el proveedor…</option>
          {proveedores.map((p) => <option key={p.id} value={p.id}>{p.nombre}</option>)}
        </select>

        <Etiqueta>Producto</Etiqueta>
        {!d.proveedorId ? (
          <p className="text-[15px] text-stone-500 bg-stone-100 rounded-xl px-4 py-3">Primero elija el proveedor y aquí aparecerán solo sus productos.</p>
        ) : delProveedor.length > 0 ? (
          <Opciones valor={d.producto} onChange={(v) => set("producto", v)} opciones={delProveedor.map((p) => ({ valor: p.nombre, etiqueta: p.nombre }))} />
        ) : (
          <>
            <input list="productos-lista" value={d.producto} onChange={(e) => set("producto", e.target.value)} placeholder="Escriba o elija el producto" className={inputClasses} />
            <datalist id="productos-lista">{productos.map((p) => <option key={p.id} value={p.nombre} />)}</datalist>
            {d.proveedorId && <p className="text-[13px] text-stone-500 mt-1.5">Este proveedor aún no tiene lista de productos (se carga en Historial).</p>}
          </>
        )}

        <Etiqueta>Lote del proveedor</Etiqueta>
        <input type="text" inputMode="numeric" pattern="[0-9]*" autoComplete="off" value={d.lote} onChange={(e) => set("lote", e.target.value.replace(/\D/g, ""))} placeholder="Solo números" className={inputClasses} />
        <Etiqueta>Peso recibido (kg)</Etiqueta>
        <input type="text" inputMode="decimal" value={d.peso} onChange={(e) => set("peso", soloNumero(e.target.value))} placeholder="Ej: 250.5" className={inputClasses} />
        <Etiqueta nota="· opcional">Temperatura del producto (°C)</Etiqueta>
        <input type="text" inputMode="decimal" value={d.temperatura} onChange={(e) => set("temperatura", soloTemperatura(e.target.value))} className={inputClasses} />

        <Subtitulo>Características físicas</Subtitulo>
        {caracteristicas.map((c) => (
          <div key={c.id} className="mb-3">
            <div className="text-[15px] font-semibold text-stone-800 mb-1.5">{c.nombre}</div>
            <Opciones valor={d.conformes[c.nombre] === undefined ? null : d.conformes[c.nombre]}
              onChange={(v) => setD((x) => ({ ...x, conformes: { ...x.conformes, [c.nombre]: v } }))}
              opciones={[{ valor: true, etiqueta: "Conforme" }, { valor: false, etiqueta: "No conforme", malo: true }]} />
          </div>
        ))}

        <Transporte t={tr} onChange={setTr} />
        <Etiqueta nota="· opcional">Observaciones</Etiqueta>
        <textarea rows={2} value={d.observaciones} onChange={(e) => set("observaciones", e.target.value)} className={inputClasses} />
        <Selector valor={d.responsable} onChange={(v) => set("responsable", v)} operarios={operarios} clave={clave} onClave={setClave} />
        <button onClick={enviar} disabled={!completo || enviando} className={`${btnPrimario} mt-6`}>{enviando ? "Guardando…" : "Registrar recepción"}</button>
      </Tarjeta>

      {recepciones.length > 0 && (
        <div className="mt-5">
          <p className="text-xs font-bold uppercase tracking-wide text-stone-500 mb-2">Últimas recepciones</p>
          <div className="bg-white border border-stone-200 rounded-2xl divide-y divide-stone-200">
            {recepciones.slice(0, 5).map((r) => (
              <div key={r.id} className="px-4 py-3 text-sm">
                <div className="font-bold text-stone-900">{r.lote_mp} · {r.producto}</div>
                <div className="text-stone-500">{r.proveedor} · {g(r.cantidad)} {r.unidad} · despachado {g(r.despachado)}</div>
                {r.no_conformes && <div className="text-amber-700">No conforme: {r.no_conformes}</div>}
              </div>
            ))}
          </div>
        </div>
      )}
    </>
  );
}

// ------------------------------------------------------------ PROVEEDORES · DESPACHAR (lotes con botones, sin pasarse del saldo)
const DESP_VACIO = { lote: "", cantidad: "", destino: "", otro: "", responsable: "", observaciones: "" };

function DespacharMP({ operarios, lotes, onGuardado }) {
  const [d, setD] = useState(DESP_VACIO);
  const [tr, setTr] = useState(TRANSPORTE_VACIO);
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState(null);
  const [listo, setListo] = useState(null);
  const set = (k, v) => setD((x) => ({ ...x, [k]: v }));
  const lote = lotes.find((r) => r.lote_mp === d.lote);
  const saldo = lote ? Number(lote.saldo) : 0;
  const destinoFinal = d.destino === "Otro" ? d.otro.trim() : d.destino;
  const cantidad = aNumero(d.cantidad);
  const excede = lote && cantidad > saldo + 1e-9;
  const [clave, setClave] = useState("");
  const completo = lote && cantidad > 0 && !excede && destinoFinal && d.responsable && clave.length >= 4;

  async function enviar() {
    setEnviando(true); setError(null);
    try {
      setListo(await enviarJSON("/mp/despachos", { lote_mp: d.lote, cantidad, unidad: lote.unidad, destino: destinoFinal, operario_id: parseInt(d.responsable), clave, observaciones: d.observaciones, ...transporteApi(tr) }));
      onGuardado();
    } catch (e) { setError(mensajeError(e)); } finally { setEnviando(false); setClave(""); }
  }

  if (listo) {
    return (
      <Exito titulo="Salida registrada" movimientoId={listo.movimiento_id} textoOtro="Registrar otra salida" onOtro={() => { setD(DESP_VACIO); setTr(TRANSPORTE_VACIO); setListo(null); }}>
        <p className="text-stone-600">Despachado en total: {g(listo.total_despachado)} de {g(listo.recibido)} {listo.unidad} · quedan {g(listo.saldo)}</p>
      </Exito>
    );
  }

  return (
    <Tarjeta>
      {error && <Aviso>{error}</Aviso>}
      <Etiqueta>Lote recibido</Etiqueta>
      {lotes.length === 0 && <Aviso tipo="aviso">No hay lotes con saldo para despachar. Primero se registra la recepción.</Aviso>}
      {lotes.map((r) => (
        <Chip key={r.lote_mp} activo={d.lote === r.lote_mp} onClick={() => set("lote", r.lote_mp)}>
          <div className="font-bold">{r.lote_mp} · {r.producto}</div>
          <div className="text-[13px] opacity-80">{r.proveedor} · quedan {g(r.saldo)} de {g(r.recibido)} {r.unidad}</div>
        </Chip>
      ))}

      {lote && (
        <>
          <Etiqueta nota={`· máximo ${g(saldo)} ${lote.unidad}`}>Cantidad que sale ({lote.unidad})</Etiqueta>
          <input type="text" inputMode="decimal" value={d.cantidad} onChange={(e) => set("cantidad", soloNumero(e.target.value))} className={`${inputClasses} ${excede ? "!border-red-500" : ""}`} />
          {excede && <p className="text-sm text-red-600 mt-1.5">No puede despachar más de lo que quedó del lote ({g(saldo)} {lote.unidad}).</p>}
        </>
      )}

      <Etiqueta>Destino</Etiqueta>
      <Opciones valor={d.destino} onChange={(v) => set("destino", v)} opciones={DESTINOS.map((x) => ({ valor: x, etiqueta: x }))} />
      {d.destino === "Otro" && <input type="text" value={d.otro} onChange={(e) => set("otro", e.target.value)} placeholder="Indique el destino" className={`${inputClasses} mt-2`} />}

      <Transporte t={tr} onChange={setTr} />
      <Etiqueta nota="· opcional">Observaciones</Etiqueta>
      <textarea rows={2} value={d.observaciones} onChange={(e) => set("observaciones", e.target.value)} className={inputClasses} />
      <Selector valor={d.responsable} onChange={(v) => set("responsable", v)} operarios={operarios} clave={clave} onClave={setClave} />
      <button onClick={enviar} disabled={!completo || enviando} className={`${btnPrimario} mt-6`}>{enviando ? "Guardando…" : "Registrar salida"}</button>
    </Tarjeta>
  );
}

// ------------------------------------------------------------ PROVEEDORES · HISTORIAL
function Proveedores({ proveedores, productos, onCambio, activo }) {
  const [estad, setEstad] = useState([]);
  const [abierto, setAbierto] = useState(null);
  const [detalle, setDetalle] = useState(null);
  const [seleccion, setSeleccion] = useState({});
  const [nuevo, setNuevo] = useState({ nombre: "", tipo: "" });
  const [msg, setMsg] = useState(null);
  const [error, setError] = useState(null);

  const cargarEstad = () => pedir("/estadistica/proveedores").then((r) => setEstad(comoLista(r))).catch(() => {});
  useEffect(() => { if (activo) cargarEstad(); }, [activo]);

  async function abrir(p) {
    setAbierto(p); setDetalle(null); setMsg(null); setError(null);
    try {
      const h = await pedir(`/estadistica/proveedores/${p.id}`);
      setDetalle(h);
      setSeleccion(Object.fromEntries(comoLista(h.productos).map((x) => [x.id, true])));
    } catch (e) { setError(mensajeError(e)); }
  }
  async function guardarProductos() {
    setError(null);
    try {
      const ids = Object.entries(seleccion).filter(([, v]) => v).map(([k]) => parseInt(k));
      await enviarJSON(`/proveedores/${abierto.id}/productos`, { producto_ids: ids }, "PUT");
      setMsg("Lista de productos guardada");
    } catch (e) { setError(mensajeError(e)); }
  }
  async function agregar() {
    setError(null); setMsg(null);
    try {
      await enviarJSON("/proveedores", { nombre: nuevo.nombre, tipo_materia_prima: nuevo.tipo });
      setNuevo({ nombre: "", tipo: "" }); setMsg("Proveedor agregado"); onCambio();
    } catch (e) { setError(mensajeError(e)); }
  }

  if (abierto) {
    const r = detalle?.resumen;
    return (
      <Tarjeta>
        <button onClick={() => { setAbierto(null); cargarEstad(); }} className="text-sm font-bold text-teal-800 mb-3">← Volver a proveedores</button>
        <h2 className="text-xl font-bold text-stone-900 mb-3">{abierto.nombre}</h2>
        {error && <Aviso>{error}</Aviso>}
        {msg && <Aviso tipo="info">{msg}</Aviso>}
        {!detalle ? <Loader2 className="animate-spin text-teal-700" /> : (
          <>
            <div className="grid grid-cols-2 gap-3 mb-4">
              <div className="bg-stone-50 rounded-xl p-3 text-center"><div className="text-2xl font-extrabold">{r.analisis}</div><div className="text-xs text-stone-500">análisis hechos</div></div>
              <div className={`rounded-xl p-3 text-center ${Number(r.fuera_de_rango) > 0 ? "bg-red-50 text-red-700" : "bg-emerald-50 text-emerald-700"}`}>
                <div className="text-2xl font-extrabold">{r.fuera_de_rango}</div><div className="text-xs">productos fuera de rango</div>
              </div>
            </div>
            {detalle.por_prueba.length > 0 && (
              <div className="divide-y divide-stone-200 mb-4">
                {detalle.por_prueba.map((p) => <Row key={p.prueba} k={p.prueba} v={`${p.fuera_de_rango} de ${p.medidas} fuera`} bad={Number(p.fuera_de_rango) > 0} />)}
              </div>
            )}
            <p className="text-xs font-bold uppercase tracking-wide text-stone-500 mb-2">Productos que trae este proveedor</p>
            <div className="max-h-56 overflow-y-auto border border-stone-200 rounded-xl divide-y divide-stone-100 mb-3">
              {productos.map((p) => (
                <label key={p.id} className="flex items-center gap-3 px-3 py-2.5 text-[15px]">
                  <input type="checkbox" checked={!!seleccion[p.id]} onChange={() => setSeleccion((s) => ({ ...s, [p.id]: !s[p.id] }))} className="w-5 h-5" />
                  {p.nombre}
                </label>
              ))}
            </div>
            <button onClick={guardarProductos} className={btnPrimario}>Guardar lista de productos</button>
          </>
        )}
      </Tarjeta>
    );
  }

  return (
    <>
      <Tarjeta>
        <p className="text-xs font-bold uppercase tracking-wide text-stone-500 mb-2">Historial por proveedor</p>
        {proveedores.length === 0 && <p className="text-sm text-stone-500">No hay proveedores registrados.</p>}
        <div className="divide-y divide-stone-200">
          {proveedores.map((p) => {
            const filas = estad.filter((e) => e.proveedor_id === p.id);
            const total = filas.reduce((a, e) => a + Number(e.analisis), 0);
            const fuera = filas.reduce((a, e) => a + Number(e.fuera_de_rango), 0);
            return (
              <button key={p.id} onClick={() => abrir(p)} className="w-full text-left py-3 flex justify-between items-center gap-2 active:bg-stone-50">
                <div>
                  <div className="font-bold text-stone-900">{p.nombre}</div>
                  <div className="text-[13px] text-stone-500">{total === 0 ? "Sin análisis todavía" : `${total} análisis`}</div>
                </div>
                {total > 0 && <span className={`text-sm font-bold px-2.5 py-1 rounded-lg ${fuera > 0 ? "bg-red-50 text-red-700" : "bg-emerald-50 text-emerald-700"}`}>{fuera} fuera de rango</span>}
              </button>
            );
          })}
        </div>
        <a href={`${API_BASE}/reportes/proveedores.pdf`} target="_blank" rel="noreferrer"
          className="flex items-center justify-center gap-2 w-full mt-4 py-3.5 rounded-xl border-2 border-teal-700 text-teal-800 font-bold text-[16px]">
          <FileDown size={19} /> Descargar historial en PDF
        </a>
      </Tarjeta>

      <div className="mt-5"><Tarjeta>
        <p className="text-xs font-bold uppercase tracking-wide text-stone-500 mb-2">Ingresar un proveedor nuevo</p>
        {error && <Aviso>{error}</Aviso>}
        {msg && <Aviso tipo="info">{msg}</Aviso>}
        <input type="text" value={nuevo.nombre} onChange={(e) => setNuevo((n) => ({ ...n, nombre: e.target.value }))} placeholder="Nombre del proveedor" className={inputClasses} />
        <input type="text" value={nuevo.tipo} onChange={(e) => setNuevo((n) => ({ ...n, tipo: e.target.value }))} placeholder="Tipo de materia prima (opcional)" className={`${inputClasses} mt-2`} />
        <button onClick={agregar} disabled={!nuevo.nombre.trim()} className={`${btnSecundario} w-full mt-3`}>Agregar proveedor</button>
      </Tarjeta></div>
    </>
  );
}

// ------------------------------------------------------------ AGENTES · DESPACHAR (se lleva producto)
const DA_VACIO = { agenteId: "", lineas: [], responsable: "", observaciones: "" };

function DespachoAgente({ operarios, agentes, pt, onGuardado }) {
  const [d, setD] = useState(DA_VACIO);
  const [tr, setTr] = useState(TRANSPORTE_VACIO);
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState(null);
  const [listo, setListo] = useState(null);

  const [buscar, setBuscar] = useState("");
  const [verTodos, setVerTodos] = useState(false);
  const ptFiltrados = buscar ? pt.filter((p) => p.lote.includes(buscar)) : pt;
  const ptVisibles = verTodos || buscar ? ptFiltrados : ptFiltrados.slice(0, 8);
  const yaElegido = (lote) => d.lineas.some((l) => l.lote === lote);
  const agregar = (p) => !yaElegido(p.lote) && setD((x) => ({ ...x, lineas: [...x.lineas, { lote: p.lote, producto: p.producto, saldo: Number(p.saldo), cantidad: "" }] }));
  const cambiar = (i, v) => setD((x) => ({ ...x, lineas: x.lineas.map((l, j) => (j === i ? { ...l, cantidad: v } : l)) }));
  const quitar = (i) => setD((x) => ({ ...x, lineas: x.lineas.filter((_, j) => j !== i) }));
  const excede = d.lineas.some((l) => num(l.cantidad) > l.saldo + 1e-9);
  const [clave, setClave] = useState("");
  const completo = d.agenteId && tr.chofer.trim() && d.lineas.length > 0 && d.lineas.every((l) => num(l.cantidad) > 0) && !excede && d.responsable && clave.length >= 4;

  async function enviar() {
    setEnviando(true); setError(null);
    try {
      setListo(await enviarJSON("/agentes/despachos", {
        agente_id: parseInt(d.agenteId), operario_id: parseInt(d.responsable), clave, observaciones: d.observaciones,
        chofer: tr.chofer, hora_llegada: tr.horaLlegada || null, hora_salida: tr.horaSalida || null, temperatura_camion: aNumero(tr.tempCamion),
        lineas: d.lineas.map((l) => ({ lote: l.lote, cantidad: num(l.cantidad) })),
      }));
      onGuardado();
    } catch (e) { setError(mensajeError(e)); } finally { setEnviando(false); setClave(""); }
  }

  if (listo) {
    return (
      <Exito titulo="Salida registrada" movimientoId={listo.movimiento_id} textoOtro="Registrar otro despacho" onOtro={() => { setD(DA_VACIO); setTr(TRANSPORTE_VACIO); setListo(null); }}>
        <div className="text-left divide-y divide-stone-200">
          {listo.lineas.map((l) => <Row key={l.lote} k={`${l.lote}`} v={`${g(l.cantidad)} unid.`} />)}
        </div>
      </Exito>
    );
  }

  return (
    <Tarjeta>
      {error && <Aviso>{error}</Aviso>}
      <Etiqueta>Agente</Etiqueta>
      {agentes.length === 0 && <Aviso tipo="aviso">No hay agentes. Agréguelos en la sección Agentes.</Aviso>}
      <Opciones valor={d.agenteId} onChange={(v) => setD((x) => ({ ...x, agenteId: v }))} opciones={agentes.map((a) => ({ valor: String(a.id), etiqueta: a.nombre }))} />

      <Etiqueta>Producto que se lleva <span className="font-normal text-stone-500">· toque el lote</span></Etiqueta>
      {pt.length === 0 && <Aviso tipo="aviso">No hay producto terminado con saldo. Primero se registra la producción.</Aviso>}
      {pt.length > 8 && (
        <input type="text" inputMode="numeric" value={buscar} onChange={(e) => { setBuscar(e.target.value.replace(/\D/g, "")); setVerTodos(false); }}
          placeholder="Buscar por lote (números)" className={`${inputClasses} mb-3`} />
      )}
      {ptVisibles.map((p) => (
        <Chip key={p.lote} activo={yaElegido(p.lote)} onClick={() => agregar(p)} deshabilitado={yaElegido(p.lote)}>
          <div className="font-bold">{p.lote}</div>
          <div className="text-[13px] opacity-80">{p.producto} · hay {g(p.saldo)} unid.</div>
        </Chip>
      ))}
      {ptFiltrados.length > ptVisibles.length && (
        <button type="button" onClick={() => setVerTodos(true)} className="text-sm font-semibold text-teal-800 underline mb-2">
          Ver los {ptFiltrados.length - ptVisibles.length} lotes restantes
        </button>
      )}
      {pt.length > 8 && buscar && ptFiltrados.length === 0 && <p className="text-sm text-stone-500 mb-2">Ningún lote coincide con ese número.</p>}

      {d.lineas.length > 0 && <Subtitulo>Cantidades que salen</Subtitulo>}
      {d.lineas.map((l, i) => (
        <div key={l.lote} className="border border-stone-200 rounded-xl p-3 mb-2 bg-stone-50">
          <div className="flex justify-between items-start gap-2">
            <div className="text-sm"><b>{l.lote}</b><br /><span className="text-stone-500">{l.producto}</span></div>
            <button type="button" onClick={() => quitar(i)} className="text-red-600 p-1" aria-label="Quitar"><Trash2 size={18} /></button>
          </div>
          <Etiqueta nota={`· máximo ${g(l.saldo)}`}>Unidades</Etiqueta>
          <input type="text" inputMode="numeric" value={l.cantidad} onChange={(e) => cambiar(i, e.target.value.replace(/\D/g, ""))}
            className={`${inputClasses} ${num(l.cantidad) > l.saldo ? "!border-red-500" : ""}`} />
          {num(l.cantidad) > l.saldo && <p className="text-sm text-red-600 mt-1">Solo hay {g(l.saldo)} unidades de este lote.</p>}
        </div>
      ))}

      <Transporte t={tr} onChange={setTr} requerido />
      <Etiqueta nota="· opcional">Observaciones</Etiqueta>
      <textarea rows={2} value={d.observaciones} onChange={(e) => setD((x) => ({ ...x, observaciones: e.target.value }))} className={inputClasses} />
      <Selector valor={d.responsable} onChange={(v) => setD((x) => ({ ...x, responsable: v }))} operarios={operarios} clave={clave} onClave={setClave} />
      <button onClick={enviar} disabled={!completo || enviando} className={`${btnPrimario} mt-6`}>{enviando ? "Guardando…" : "Registrar salida"}</button>
    </Tarjeta>
  );
}

// ------------------------------------------------------------ AGENTES · RECIBIR (regresa con lo que no vendió)
function RecepcionAgente({ operarios, agentes, onGuardado, activo }) {
  const [agenteId, setAgenteId] = useState("");
  const [abiertos, setAbiertos] = useState([]);
  const [despacho, setDespacho] = useState(null);
  const [devueltas, setDevueltas] = useState({});
  const [tr, setTr] = useState(TRANSPORTE_VACIO);
  const [responsable, setResponsable] = useState("");
  const [observaciones, setObservaciones] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState(null);
  const [listo, setListo] = useState(null);

  useEffect(() => {
    setAbiertos([]); setDespacho(null); setDevueltas({});
    if (!agenteId) return;
    let vigente = true;
    pedir(`/agentes/${agenteId}/despachos-abiertos`).then((r) => vigente && setAbiertos(comoLista(r))).catch((e) => vigente && setError(mensajeError(e)));
    return () => { vigente = false; };
  }, [agenteId, activo, listo]);

  const lineas = despacho ? despacho.lineas : [];
  const excede = lineas.some((l) => num(devueltas[l.lote]) > Number(l.cantidad) + 1e-9);
  const vendidoTotal = lineas.reduce((a, l) => a + Number(l.cantidad) - num(devueltas[l.lote]), 0);
  const [clave, setClave] = useState("");
  const completo = despacho && tr.chofer.trim() && !excede && responsable && clave.length >= 4;

  async function enviar() {
    setEnviando(true); setError(null);
    try {
      setListo(await enviarJSON("/agentes/recepciones", {
        despacho_id: despacho.id, operario_id: parseInt(responsable), clave, observaciones,
        chofer: tr.chofer, hora_llegada: tr.horaLlegada || null, hora_salida: tr.horaSalida || null, temperatura_camion: aNumero(tr.tempCamion),
        lineas: lineas.map((l) => ({ lote: l.lote, devuelta: num(devueltas[l.lote]) })),
      }));
      onGuardado();
    } catch (e) { setError(mensajeError(e)); } finally { setEnviando(false); setClave(""); }
  }

  function reiniciar() { setAgenteId(""); setDespacho(null); setDevueltas({}); setTr(TRANSPORTE_VACIO); setResponsable(""); setObservaciones(""); setListo(null); setError(null); }

  if (listo) {
    return (
      <Exito titulo="Recepción registrada" movimientoId={listo.movimiento_id} textoOtro="Recibir de otro agente" onOtro={reiniciar}>
        <div className="text-left divide-y divide-stone-200 mb-2">
          {listo.resumen.map((r) => <Row key={r.lote} k={r.lote} v={`salió ${g(r.despachado)} · regresó ${g(r.devuelto)} · vendió ${g(r.vendido)}`} />)}
        </div>
        <p className="font-bold text-stone-900">Total vendido: {g(listo.vendido_total)} unid.</p>
      </Exito>
    );
  }

  return (
    <Tarjeta>
      {error && <Aviso>{error}</Aviso>}
      <Etiqueta>Agente</Etiqueta>
      <Opciones valor={agenteId} onChange={setAgenteId} opciones={agentes.map((a) => ({ valor: String(a.id), etiqueta: a.nombre }))} />

      {agenteId && (
        <>
          <Etiqueta>¿Qué despacho está recibiendo?</Etiqueta>
          {abiertos.length === 0 && <Aviso tipo="aviso">Este agente no tiene despachos pendientes de recibir.</Aviso>}
          {abiertos.map((a) => (
            <Chip key={a.id} activo={despacho?.id === a.id} onClick={() => { setDespacho(a); setDevueltas({}); }}>
              <div className="font-bold">Despacho N.º {a.id} · {new Date(a.fecha_registro).toLocaleDateString("es-CR")}</div>
              <div className="text-[13px] opacity-80">{a.lineas.map((l) => `${l.lote} (${g(l.cantidad)})`).join(" · ")} · chofer {a.chofer || "—"}</div>
            </Chip>
          ))}
        </>
      )}

      {despacho && (
        <>
          <Subtitulo>Lo que regresa sin vender</Subtitulo>
          {lineas.map((l) => (
            <div key={l.lote} className="border border-stone-200 rounded-xl p-3 mb-2 bg-stone-50">
              <div className="text-sm"><b>{l.lote}</b> · {l.producto}<br /><span className="text-stone-500">Salieron {g(l.cantidad)} unidades</span></div>
              <Etiqueta nota={`· máximo ${g(l.cantidad)}`}>Unidades que regresan</Etiqueta>
              <input type="text" inputMode="numeric" value={devueltas[l.lote] ?? ""} placeholder="0"
                onChange={(e) => setDevueltas((x) => ({ ...x, [l.lote]: e.target.value.replace(/\D/g, "") }))}
                className={`${inputClasses} ${num(devueltas[l.lote]) > Number(l.cantidad) ? "!border-red-500" : ""}`} />
              <p className="text-sm mt-1.5 text-stone-600">Vendió: <b>{g(Number(l.cantidad) - num(devueltas[l.lote]))}</b> unidades</p>
            </div>
          ))}
          <div className="bg-teal-50 border border-teal-100 rounded-xl px-4 py-3 text-teal-900 font-bold">Total vendido: {g(vendidoTotal)} unidades</div>
          {excede && <p className="text-sm text-red-600 mt-2">No puede regresar más de lo que salió.</p>}

          <Transporte t={tr} onChange={setTr} requerido />
          <Etiqueta nota="· opcional">Observaciones</Etiqueta>
          <textarea rows={2} value={observaciones} onChange={(e) => setObservaciones(e.target.value)} className={inputClasses} />
          <Selector valor={responsable} onChange={setResponsable} operarios={operarios} clave={clave} onClave={setClave} />
          <button onClick={enviar} disabled={!completo || enviando} className={`${btnPrimario} mt-6`}>{enviando ? "Guardando…" : "Registrar recepción"}</button>
        </>
      )}
    </Tarjeta>
  );
}

// ------------------------------------------------------------ AGENTES · lista y ventas
function Agentes({ agentes, onCambio, activo }) {
  const [resumen, setResumen] = useState([]);
  const [nombre, setNombre] = useState("");
  const [error, setError] = useState(null);
  const [msg, setMsg] = useState(null);
  useEffect(() => { if (activo) pedir("/agentes/resumen").then((r) => setResumen(comoLista(r))).catch(() => {}); }, [activo, agentes]);

  async function agregar() {
    setError(null); setMsg(null);
    try { await enviarJSON("/agentes", { nombre }); setNombre(""); setMsg("Agente agregado"); onCambio(); } catch (e) { setError(mensajeError(e)); }
  }
  return (
    <>
      <Tarjeta>
        <p className="text-xs font-bold uppercase tracking-wide text-stone-500 mb-2">Ventas por agente</p>
        {agentes.length === 0 && <p className="text-sm text-stone-500">Todavía no hay agentes.</p>}
        <div className="divide-y divide-stone-200">
          {agentes.map((a) => {
            const r = resumen.find((x) => x.agente_id === a.id);
            return (
              <div key={a.id} className="py-3">
                <div className="font-bold text-stone-900">{a.nombre}</div>
                <div className="text-[13px] text-stone-500">{r ? `Salieron ${g(r.despachado)} · regresaron ${g(r.devuelto)} · vendió ${g(r.vendido)} unidades` : "Sin liquidaciones todavía"}</div>
              </div>
            );
          })}
        </div>
      </Tarjeta>
      <div className="mt-5"><Tarjeta>
        <p className="text-xs font-bold uppercase tracking-wide text-stone-500 mb-2">Agregar un agente</p>
        {error && <Aviso>{error}</Aviso>}
        {msg && <Aviso tipo="info">{msg}</Aviso>}
        <input type="text" value={nombre} onChange={(e) => setNombre(e.target.value)} placeholder="Nombre del agente" className={inputClasses} />
        <button onClick={agregar} disabled={!nombre.trim()} className={`${btnSecundario} w-full mt-3`}>Agregar agente</button>
      </Tarjeta></div>
    </>
  );
}
