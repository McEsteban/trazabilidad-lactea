import { useState, useEffect, useCallback } from "react";
import { Loader2, Lock, Plus, ChevronDown, ChevronUp, Check, KeyRound } from "lucide-react";
import { comoLista, pedir, enviarJSON, mensajeError, Cabecera, Etiqueta, Aviso, Opciones, inputClasses, btnPrimario, btnSecundario, soloDigitos } from "./ui.jsx";

// Panel de Configuración. Todo exige la clave de administrador (encabezado X-Admin-Clave).
// Nada se borra: operarios, proveedores y agentes se desactivan y se pueden reactivar.
const CLAVE_KEY = "traza_admin_clave";
const leerClave = () => { try { return sessionStorage.getItem(CLAVE_KEY) || ""; } catch { return ""; } };
const guardarClave = (c) => { try { c ? sessionStorage.setItem(CLAVE_KEY, c) : sessionStorage.removeItem(CLAVE_KEY); } catch { /* sin almacenamiento */ } };

const api = (clave) => (url, metodo = "GET", cuerpo) =>
  pedir(`/admin${url}`, {
    method: metodo,
    headers: { "X-Admin-Clave": clave, ...(cuerpo ? { "Content-Type": "application/json" } : {}) },
    body: cuerpo ? JSON.stringify(cuerpo) : undefined,
  });

export default function Configuracion() {
  const [clave, setClave] = useState(leerClave());
  const [entrando, setEntrando] = useState(false);
  const [error, setError] = useState(null);
  const [seccion, setSeccion] = useState("operarios");
  const [intento, setIntento] = useState("");

  const salir = () => { guardarClave(""); setClave(""); setIntento(""); };

  const entrar = async (e) => {
    e.preventDefault();
    setEntrando(true); setError(null);
    try {
      await api(intento)("/verificar", "POST");
      guardarClave(intento); setClave(intento); setIntento("");
    } catch (err) { setError(mensajeError(err)); }
    finally { setEntrando(false); }
  };

  if (!clave) {
    return (
      <div className="min-h-screen bg-stone-50 flex justify-center px-3 py-6">
        <div className="w-full max-w-md">
        <form onSubmit={entrar}>
          <Cabecera letra="⚙" titulo="Configuración" subtitulo="Acceso solo para administradores" />
          {error && <Aviso>{error}</Aviso>}
          <Etiqueta>Clave de administrador</Etiqueta>
          <input type="password" autoComplete="off" value={intento} onChange={(e) => setIntento(e.target.value)}
            className={inputClasses} placeholder="Digite la clave" />
          <div className="mt-4">
            <button type="submit" disabled={!intento || entrando} className={btnPrimario}>
              {entrando ? <Loader2 className="animate-spin inline" size={20} /> : <><Lock size={16} className="inline mr-2 -mt-1" />Entrar</>}
            </button>
          </div>
          <p className="text-sm text-stone-500 mt-4">Aquí se cambian operarios, áreas, productos, proveedores y agentes. Los operarios de planta no necesitan entrar.</p>
        </form>
        <CambiarMiClave />
        </div>
      </div>
    );
  }

  const llamar = api(clave);
  const alFallar = (e) => { if (/Clave de administrador/.test(e.message)) salir(); };

  return (
    <div className="min-h-screen bg-stone-50 flex justify-center px-3 py-6">
      <div className="w-full max-w-md">
        <div className="flex items-start justify-between">
          <Cabecera letra="⚙" titulo="Configuración" subtitulo="Administrador" />
          <button type="button" onClick={salir} className="text-sm font-bold text-teal-700 py-2 px-1">Salir</button>
        </div>
        <div className="mb-5">
          <Opciones valor={seccion} onChange={setSeccion} opciones={[
            { valor: "operarios", etiqueta: "Operarios" },
            { valor: "productos", etiqueta: "Productos por área" },
            { valor: "proveedores", etiqueta: "Proveedores" },
            { valor: "agentes", etiqueta: "Agentes" },
          ]} />
        </div>
        {seccion === "operarios" && <Operarios llamar={llamar} alFallar={alFallar} />}
        {seccion === "productos" && <ProductosArea llamar={llamar} alFallar={alFallar} />}
        {seccion === "proveedores" && <ListaSimple key="p" llamar={llamar} alFallar={alFallar} ruta="/proveedores" singular="proveedor" />}
        {seccion === "agentes" && <ListaSimple key="a" llamar={llamar} alFallar={alFallar} ruta="/agentes" singular="agente" />}
      </div>
    </div>
  );
}

// ------------------------------------------------------------------ utilidades
function useCarga(cargar, alFallar) {
  const [datos, setDatos] = useState(null);
  const [error, setError] = useState(null);
  const recargar = useCallback(() => cargar().then(setDatos).catch((e) => { alFallar(e); setError(mensajeError(e)); }), []); // eslint-disable-line
  useEffect(() => { recargar(); }, [recargar]);
  return { datos, error, setError, recargar };
}

function Cargando() {
  return <div className="py-10 flex justify-center"><Loader2 className="animate-spin text-teal-700" size={28} /></div>;
}

// Botón de dos pasos: evita desactivar a alguien por un toque accidental.
function Confirmar({ texto, etiqueta, onConfirmar, peligro = true }) {
  const [pidiendo, setPidiendo] = useState(false);
  if (!pidiendo) {
    return (
      <button type="button" onClick={() => setPidiendo(true)}
        className={`py-3 px-4 rounded-xl border-2 font-bold text-[15px] ${peligro ? "border-red-200 text-red-700 bg-white active:bg-red-50" : "border-teal-200 text-teal-800 bg-white active:bg-teal-50"}`}>
        {etiqueta}
      </button>
    );
  }
  return (
    <div className={`w-full border rounded-xl p-3 ${peligro ? "bg-red-50 border-red-200" : "bg-teal-50 border-teal-200"}`}>
      <p className="text-[15px] font-semibold text-stone-800 mb-3">{texto}</p>
      <div className="flex gap-2">
        <button type="button" onClick={() => { setPidiendo(false); onConfirmar(); }}
          className={`flex-1 py-3 rounded-xl font-bold text-white ${peligro ? "bg-red-600 active:bg-red-700" : "bg-teal-700 active:bg-teal-800"}`}>Sí, confirmar</button>
        <button type="button" onClick={() => setPidiendo(false)} className="flex-1 py-3 rounded-xl border border-stone-300 bg-white font-bold text-stone-700">Cancelar</button>
      </div>
    </div>
  );
}

function ChipsAreas({ areas, elegidas, onChange }) {
  const alternar = (a) => onChange(elegidas.includes(a) ? elegidas.filter((x) => x !== a) : [...elegidas, a]);
  const prod = areas.filter((a) => !["Laboratorio", "Recepción"].includes(a));
  const todasProd = prod.every((a) => elegidas.includes(a));
  return (
    <div>
      <div className="flex flex-wrap gap-2">
        {areas.map((a) => (
          <button key={a} type="button" onClick={() => alternar(a)}
            className={`px-3.5 py-2.5 rounded-xl border-2 text-[15px] font-bold ${elegidas.includes(a) ? "bg-teal-700 text-white border-teal-700" : "bg-white text-stone-700 border-stone-300"}`}>
            {elegidas.includes(a) && <Check size={14} className="inline mr-1 -mt-0.5" />}{a}
          </button>
        ))}
      </div>
      <button type="button" className="mt-2 text-sm font-bold text-teal-700 py-1"
        onClick={() => onChange(todasProd ? elegidas.filter((a) => !prod.includes(a)) : [...new Set([...elegidas, ...prod])])}>
        {todasProd ? "Quitar todas las de Producción" : "Marcar todas las de Producción"}
      </button>
    </div>
  );
}

// ------------------------------------------------------------------ operarios
function Operarios({ llamar, alFallar }) {
  const { datos, error, setError, recargar } = useCarga(async () => {
    const [ops, areas] = await Promise.all([llamar("/operarios"), llamar("/areas")]);
    return { ops: comoLista(ops), areas: comoLista(areas) };
  }, alFallar);
  const [filtro, setFiltro] = useState("");
  const [nuevo, setNuevo] = useState(false);
  const [abierto, setAbierto] = useState(null);
  const [mensaje, setMensaje] = useState(null);

  if (!datos) return error ? <Aviso>{error}</Aviso> : <Cargando />;
  const { ops, areas } = datos;
  const visibles = ops.filter((o) => !filtro || o.areas.includes(filtro));

  const accion = async (fn, ok) => {
    setError(null); setMensaje(null);
    try { await fn(); setMensaje(ok); await recargar(); return true; }
    catch (e) { alFallar(e); setError(mensajeError(e)); return false; }
  };

  return (
    <div>
      {error && <Aviso>{error}</Aviso>}
      {mensaje && <Aviso tipo="ok">{mensaje}</Aviso>}
      <Etiqueta nota="(quién trabaja en cada una)">Ver por área</Etiqueta>
      <select value={filtro} onChange={(e) => setFiltro(e.target.value)} className={inputClasses}>
        <option value="">Todas las áreas ({ops.filter((o) => o.activo).length} activos)</option>
        {areas.map((a) => <option key={a} value={a}>{a} ({ops.filter((o) => o.activo && o.areas.includes(a)).length})</option>)}
      </select>

      {ops.some((o) => o.activo && !o.tiene_clave) && (
        <div className="mt-4"><Aviso tipo="aviso">
          {ops.filter((o) => o.activo && !o.tiene_clave).length} operario(s) activos todavía no tienen clave: no pueden registrar hasta que se la asigne (ábralos en la lista).
        </Aviso></div>
      )}

      <div className="mt-4">
        {!nuevo ? (
          <button type="button" onClick={() => { setNuevo(true); setMensaje(null); }} className={btnPrimario}>
            <Plus size={18} className="inline mr-1 -mt-0.5" /> Agregar operario
          </button>
        ) : (
          <FormOperario areas={areas} titulo="Nuevo operario" onCancelar={() => setNuevo(false)}
            onGuardar={async (nombre, a, clave) => {
              const ok = await accion(() => llamar("/operarios", "POST", { nombre, areas: a, clave: clave || null }),
                `Se agregó a ${nombre}${clave ? ". Entréguele su clave en persona." : ". Recuerde asignarle una clave."}`);
              if (ok) setNuevo(false);
            }} />
        )}
      </div>

      <div className="mt-5 space-y-2">
        {visibles.length === 0 && <p className="text-sm text-stone-500">No hay operarios en esta área.</p>}
        {visibles.map((o) => (
          <div key={o.id} className={`bg-white border rounded-xl ${o.activo ? "border-stone-200" : "border-stone-200 opacity-60"}`}>
            <button type="button" onClick={() => setAbierto(abierto === o.id ? null : o.id)} className="w-full text-left px-3.5 py-3 flex items-start gap-2">
              <div className="flex-1">
                <div className="font-bold text-stone-900 text-[16px]">{o.nombre} {!o.activo && <span className="text-xs font-bold text-red-700 bg-red-50 rounded px-1.5 py-0.5 ml-1">Desactivado</span>}
                  {o.activo && !o.tiene_clave && <span className="text-xs font-bold text-amber-800 bg-amber-50 rounded px-1.5 py-0.5 ml-1">Sin clave</span>}</div>
                <div className="text-[13px] text-stone-500 mt-0.5">{o.areas.length ? o.areas.join(" · ") : "Sin áreas asignadas"}</div>
              </div>
              {abierto === o.id ? <ChevronUp size={20} className="text-stone-400 mt-1" /> : <ChevronDown size={20} className="text-stone-400 mt-1" />}
            </button>
            {abierto === o.id && (
              <div className="px-3.5 pb-3.5 border-t border-stone-100 pt-3">
                <FormOperario areas={areas} inicial={o} titulo="" onCancelar={() => setAbierto(null)}
                  onGuardar={async (nombre, a) => { const ok = await accion(() => llamar(`/operarios/${o.id}`, "PUT", { nombre, areas: a }), `Se guardaron los cambios de ${nombre}.`); if (ok) setAbierto(null); }} />
                <AsignarClave operario={o} onGuardar={(clave) => accion(() => llamar(`/operarios/${o.id}/clave`, "PUT", { clave }),
                  `Clave de ${o.nombre} guardada. Entréguesela en persona; nadie más puede verla.`)} />
                <div className="mt-3">
                  {o.activo
                    ? <Confirmar etiqueta="Desactivar operario" texto={`¿Desactivar a ${o.nombre}? Dejará de salir en las listas; sus registros anteriores se conservan.`}
                        onConfirmar={() => accion(() => llamar(`/operarios/${o.id}/activo`, "POST", { activo: false }), `${o.nombre} quedó desactivado.`).then(() => setAbierto(null))} />
                    : <Confirmar peligro={false} etiqueta="Reactivar operario" texto={`¿Reactivar a ${o.nombre}?`}
                        onConfirmar={() => accion(() => llamar(`/operarios/${o.id}/activo`, "POST", { activo: true }), `${o.nombre} volvió a estar activo.`).then(() => setAbierto(null))} />}
                </div>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

function FormOperario({ areas, inicial, titulo, onGuardar, onCancelar }) {
  const [nombre, setNombre] = useState(inicial?.nombre || "");
  const [elegidas, setElegidas] = useState(inicial?.areas || []);
  const [clave, setClave] = useState("");
  const [guardando, setGuardando] = useState(false);
  const claveOk = !clave || (clave.length >= 4 && clave.length <= 8);
  const valido = nombre.trim().length > 0 && elegidas.length > 0 && claveOk;
  return (
    <div className={titulo ? "bg-white border border-stone-200 rounded-xl p-3.5" : ""}>
      {titulo && <div className="font-bold text-stone-900 mb-1">{titulo}</div>}
      <Etiqueta>Nombre</Etiqueta>
      <input value={nombre} onChange={(e) => setNombre(e.target.value)} className={inputClasses} placeholder="Nombre y apellido" />
      <Etiqueta nota="(en cuáles puede registrar)">Áreas</Etiqueta>
      <ChipsAreas areas={areas} elegidas={elegidas} onChange={setElegidas} />
      {!elegidas.length && <p className="text-sm text-amber-700 mt-2">Elija al menos un área.</p>}
      {!inicial && (
        <>
          <Etiqueta nota="(opcional · 4 a 8 números; se puede asignar después)">Clave inicial</Etiqueta>
          <CampoClave value={clave} onChange={setClave} />
        </>
      )}
      <div className="flex gap-2 mt-4">
        <button type="button" disabled={!valido || guardando} className={`${btnPrimario} flex-1`}
          onClick={async () => { setGuardando(true); await onGuardar(nombre, elegidas, clave); setGuardando(false); }}>
          {guardando ? <Loader2 className="animate-spin inline" size={20} /> : "Guardar"}
        </button>
        <button type="button" onClick={onCancelar} className={btnSecundario}>Cancelar</button>
      </div>
    </div>
  );
}

// ------------------------------------------------------------------ claves (PIN) de los operarios
function CampoClave({ value, onChange, placeholder = "••••" }) {
  return (
    <input type="password" inputMode="numeric" pattern="[0-9]*" autoComplete="new-password" maxLength={8} value={value}
      onChange={(e) => onChange(soloDigitos(e.target.value))} placeholder={placeholder}
      className={`${inputClasses} tracking-[0.4em] text-center font-bold`} />
  );
}

// El administrador asigna o restablece la clave (por ejemplo, si el operario la olvidó).
function AsignarClave({ operario, onGuardar }) {
  const [clave, setClave] = useState("");
  const [repetir, setRepetir] = useState("");
  const [guardando, setGuardando] = useState(false);
  const distintas = repetir.length > 0 && clave !== repetir;
  const valido = clave.length >= 4 && clave === repetir;
  return (
    <div className="mt-4 border border-stone-200 rounded-xl p-3 bg-stone-50">
      <div className="font-bold text-stone-900 flex items-center gap-1.5"><KeyRound size={16} />
        {operario.tiene_clave ? "Restablecer clave" : "Asignar clave"}
      </div>
      <p className="text-[13px] text-stone-500 mt-0.5">Con esta clave firma sus registros. Después la puede cambiar él mismo.</p>
      <div className="grid grid-cols-2 gap-2 mt-2">
        <CampoClave value={clave} onChange={setClave} placeholder="Nueva" />
        <CampoClave value={repetir} onChange={setRepetir} placeholder="Repetir" />
      </div>
      {distintas && <p className="text-sm text-red-600 mt-1.5">Las dos claves no coinciden.</p>}
      <button type="button" disabled={!valido || guardando} className={`${btnPrimario} mt-3`}
        onClick={async () => { setGuardando(true); const ok = await onGuardar(clave); setGuardando(false); if (ok) { setClave(""); setRepetir(""); } }}>
        {guardando ? <Loader2 className="animate-spin inline" size={20} /> : "Guardar clave"}
      </button>
    </div>
  );
}

// Cualquier operario puede cambiar su propia clave sabiendo la actual (no necesita al administrador).
function CambiarMiClave() {
  const [abierto, setAbierto] = useState(false);
  const [operarios, setOperarios] = useState([]);
  const [d, setD] = useState({ id: "", actual: "", nueva: "", repetir: "" });
  const [estado, setEstado] = useState({ error: null, ok: null, enviando: false });
  const set = (k, v) => setD((x) => ({ ...x, [k]: v }));
  useEffect(() => { if (abierto) pedir("/operarios").then((o) => setOperarios(comoLista(o))).catch(() => {}); }, [abierto]);
  const valido = d.id && d.actual.length >= 4 && d.nueva.length >= 4 && d.nueva === d.repetir;
  const cambiar = async () => {
    setEstado({ error: null, ok: null, enviando: true });
    try {
      await enviarJSON(`/operarios/${d.id}/clave`, { actual: d.actual, nueva: d.nueva });
      setEstado({ error: null, ok: "Su clave se cambió. Úsela desde el próximo registro.", enviando: false });
      setD({ id: "", actual: "", nueva: "", repetir: "" });
    } catch (e) { setEstado({ error: mensajeError(e), ok: null, enviando: false }); set("actual", ""); }
  };
  if (!abierto) {
    return (
      <button type="button" onClick={() => setAbierto(true)} className="mt-6 w-full flex items-center justify-center gap-2 py-3 rounded-xl border-2 border-teal-200 text-teal-800 font-bold bg-white">
        <KeyRound size={18} /> Soy operario: cambiar mi clave
      </button>
    );
  }
  return (
    <div className="mt-6 bg-white border border-stone-200 rounded-2xl p-4">
      <div className="font-bold text-stone-900 flex items-center gap-1.5"><KeyRound size={18} /> Cambiar mi clave</div>
      {estado.error && <div className="mt-3"><Aviso>{estado.error}</Aviso></div>}
      {estado.ok && <div className="mt-3"><Aviso tipo="ok">{estado.ok}</Aviso></div>}
      <Etiqueta>Su nombre</Etiqueta>
      <select value={d.id} onChange={(e) => set("id", e.target.value)} className={inputClasses}>
        <option value="">Seleccione su nombre…</option>
        {operarios.map((o) => <option key={o.id} value={o.id}>{o.nombre}</option>)}
      </select>
      <Etiqueta>Clave actual</Etiqueta>
      <CampoClave value={d.actual} onChange={(v) => set("actual", v)} />
      <Etiqueta nota="(4 a 8 números, que no sean repetidos ni seguidos)">Clave nueva</Etiqueta>
      <div className="grid grid-cols-2 gap-2">
        <CampoClave value={d.nueva} onChange={(v) => set("nueva", v)} placeholder="Nueva" />
        <CampoClave value={d.repetir} onChange={(v) => set("repetir", v)} placeholder="Repetir" />
      </div>
      {d.repetir && d.nueva !== d.repetir && <p className="text-sm text-red-600 mt-1.5">Las dos claves nuevas no coinciden.</p>}
      <div className="flex gap-2 mt-4">
        <button type="button" disabled={!valido || estado.enviando} onClick={cambiar} className={`${btnPrimario} flex-1`}>
          {estado.enviando ? <Loader2 className="animate-spin inline" size={20} /> : "Cambiar clave"}
        </button>
        <button type="button" onClick={() => setAbierto(false)} className={btnSecundario}>Cerrar</button>
      </div>
    </div>
  );
}

// ------------------------------------------------------------------ productos por área
function ProductosArea({ llamar, alFallar }) {
  const [tipo, setTipo] = useState("");
  const [tipos, setTipos] = useState([]);
  const [productos, setProductos] = useState(null);
  const [marcados, setMarcados] = useState([]);
  const [original, setOriginal] = useState([]);
  const [error, setError] = useState(null);
  const [mensaje, setMensaje] = useState(null);
  const [guardando, setGuardando] = useState(false);

  const aplicar = (r) => {
    setTipos(comoLista(r.tipos));
    if (r.productos) {
      const m = r.productos.filter((p) => p.incluido).map((p) => p.producto);
      setProductos(r.productos.map((p) => p.producto)); setMarcados(m); setOriginal(m);
    }
  };
  useEffect(() => { llamar("/productos-area").then(aplicar).catch((e) => { alFallar(e); setError(mensajeError(e)); }); }, []); // eslint-disable-line
  const elegir = (t) => {
    setTipo(t); setProductos(null); setMensaje(null); setError(null);
    llamar(`/productos-area?tipo=${encodeURIComponent(t)}`).then(aplicar).catch((e) => { alFallar(e); setError(mensajeError(e)); });
  };
  const cambios = marcados.length !== original.length || marcados.some((m) => !original.includes(m));
  const agregan = marcados.filter((m) => !original.includes(m));
  const quitan = original.filter((m) => !marcados.includes(m));

  const guardar = async () => {
    setGuardando(true); setError(null); setMensaje(null);
    try { aplicar(await llamar("/productos-area", "PUT", { tipo, productos: marcados })); setMensaje(`Se actualizaron los productos de ${tipo}.`); }
    catch (e) { alFallar(e); setError(mensajeError(e)); }
    finally { setGuardando(false); }
  };

  return (
    <div>
      {error && <Aviso>{error}</Aviso>}
      {mensaje && <Aviso tipo="ok">{mensaje}</Aviso>}
      <Etiqueta>¿De qué hoja o área?</Etiqueta>
      <select value={tipo} onChange={(e) => elegir(e.target.value)} className={inputClasses}>
        <option value="">Elija…</option>
        {tipos.map((t) => <option key={t} value={t}>{t}</option>)}
      </select>
      {tipo && !productos && !error && <Cargando />}
      {tipo && productos && (
        <div className="mt-4">
          <p className="text-sm text-stone-600 mb-3">Marque los productos que pueden registrarse en <b>{tipo}</b>. Un producto puede estar en más de una hoja.</p>
          <div className="bg-white border border-stone-200 rounded-xl divide-y divide-stone-100">
            {productos.map((p) => {
              const on = marcados.includes(p);
              return (
                <button key={p} type="button" onClick={() => setMarcados(on ? marcados.filter((m) => m !== p) : [...marcados, p])}
                  className="w-full flex items-center gap-3 px-3.5 py-3 text-left active:bg-stone-50">
                  <span className={`w-6 h-6 rounded-md border-2 flex items-center justify-center flex-shrink-0 ${on ? "bg-teal-700 border-teal-700 text-white" : "border-stone-300 bg-white"}`}>{on && <Check size={16} />}</span>
                  <span className="text-[15px] font-semibold text-stone-800">{p}</span>
                </button>
              );
            })}
          </div>
          {cambios && (
            <div className="mt-4">
              <Aviso tipo="aviso">
                {agregan.length > 0 && <div><b>Se agregan:</b> {agregan.join(", ")}</div>}
                {quitan.length > 0 && <div><b>Se quitan:</b> {quitan.join(", ")}</div>}
              </Aviso>
              <div className="flex gap-2">
                <button type="button" onClick={guardar} disabled={guardando} className={`${btnPrimario} flex-1`}>
                  {guardando ? <Loader2 className="animate-spin inline" size={20} /> : "Guardar cambios"}
                </button>
                <button type="button" onClick={() => setMarcados(original)} className={btnSecundario}>Deshacer</button>
              </div>
            </div>
          )}
          <p className="text-xs text-stone-500 mt-4">Los productos nuevos del catálogo (con su código) se agregan en la base de datos; aquí solo se asignan a las hojas.</p>
        </div>
      )}
    </div>
  );
}

// ------------------------------------------------------------------ proveedores y agentes
function ListaSimple({ llamar, alFallar, ruta, singular }) {
  const { datos, error, setError, recargar } = useCarga(async () => comoLista(await llamar(ruta)), alFallar);
  const [nombre, setNombre] = useState("");
  const [mensaje, setMensaje] = useState(null);

  if (!datos) return error ? <Aviso>{error}</Aviso> : <Cargando />;
  const accion = async (fn, ok) => {
    setError(null); setMensaje(null);
    try { await fn(); setMensaje(ok); await recargar(); return true; }
    catch (e) { alFallar(e); setError(mensajeError(e)); return false; }
  };
  return (
    <div>
      {error && <Aviso>{error}</Aviso>}
      {mensaje && <Aviso tipo="ok">{mensaje}</Aviso>}
      <Etiqueta>Agregar {singular}</Etiqueta>
      <div className="flex gap-2">
        <input value={nombre} onChange={(e) => setNombre(e.target.value)} className={inputClasses} placeholder="Nombre" />
        <button type="button" disabled={!nombre.trim()} className="px-5 rounded-xl bg-teal-700 text-white font-bold disabled:opacity-40"
          onClick={async () => { if (await accion(() => llamar(ruta, "POST", { nombre }), `Se agregó ${nombre.trim()}.`)) setNombre(""); }}>
          <Plus size={22} />
        </button>
      </div>
      <div className="mt-5 space-y-2">
        {datos.map((f) => (
          <div key={f.id} className={`bg-white border border-stone-200 rounded-xl px-3.5 py-3 ${f.activo ? "" : "opacity-60"}`}>
            <div className="font-bold text-stone-900 text-[16px]">{f.nombre} {!f.activo && <span className="text-xs font-bold text-red-700 bg-red-50 rounded px-1.5 py-0.5 ml-1">Desactivado</span>}</div>
            {ruta === "/proveedores" && <ProductosProveedor proveedor={f} llamar={llamar} alFallar={alFallar} alCambiar={recargar} />}
            <div className="mt-2">
              {f.activo
                ? <Confirmar etiqueta="Desactivar" texto={`¿Desactivar a ${f.nombre}? Dejará de salir en las listas; los registros anteriores se conservan.`}
                    onConfirmar={() => accion(() => llamar(`${ruta}/${f.id}/activo`, "POST", { activo: false }), `${f.nombre} quedó desactivado.`)} />
                : <Confirmar peligro={false} etiqueta="Reactivar" texto={`¿Reactivar a ${f.nombre}?`}
                    onConfirmar={() => accion(() => llamar(`${ruta}/${f.id}/activo`, "POST", { activo: true }), `${f.nombre} volvió a estar activo.`)} />}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

// Productos que trae cada proveedor: se ven, se quitan y se asignan (lo que aquí se defina filtra la lista de Recepción).
function ProductosProveedor({ proveedor, llamar, alFallar, alCambiar }) {
  const [abierto, setAbierto] = useState(false);
  const [datos, setDatos] = useState(null);
  const [error, setError] = useState(null);
  const [nuevo, setNuevo] = useState("");
  const [filtro, setFiltro] = useState("");

  const cargar = async () => {
    try { setDatos(await llamar(`/proveedores/${proveedor.id}/productos`)); setError(null); }
    catch (e) { alFallar(e); setError(mensajeError(e)); }
  };
  const alternar = () => { if (!abierto && !datos) cargar(); setAbierto(!abierto); };
  const cambiar = async (metodo, id) => {
    try { await llamar(`/proveedores/${proveedor.id}/productos/${id}`, metodo); setNuevo(""); await cargar(); alCambiar(); }
    catch (e) { alFallar(e); setError(mensajeError(e)); }
  };
  const lista = datos ? datos.disponibles.filter((p) => p.nombre.toLowerCase().includes(filtro.trim().toLowerCase())) : [];

  return (
    <div className="mt-1">
      <button type="button" onClick={alternar} className="flex items-center gap-1 text-sm font-bold text-teal-700 py-1">
        {abierto ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
        Productos ({datos ? datos.asignados.length : proveedor.n_productos ?? 0})
      </button>
      {abierto && (
        <div className="mt-1 mb-2">
          {error && <Aviso>{error}</Aviso>}
          {!datos ? <Cargando /> : (
            <>
              {datos.asignados.length === 0 && <p className="text-sm text-stone-500">Sin productos asignados: en Recepción no se podrá elegir ninguno.</p>}
              <div className="flex flex-wrap gap-1.5">
                {datos.asignados.map((p) => (
                  <span key={p.id} className="inline-flex items-center gap-1 bg-teal-50 border border-teal-200 text-teal-900 text-sm rounded-lg pl-2.5 pr-1 py-1">
                    {p.nombre}
                    <button type="button" aria-label={`Quitar ${p.nombre}`} onClick={() => cambiar("DELETE", p.id)}
                      className="w-6 h-6 rounded-md text-red-700 font-bold hover:bg-red-50">✕</button>
                  </span>
                ))}
              </div>
              <div className="mt-3">
                <Etiqueta>Asignar producto</Etiqueta>
                <input value={filtro} onChange={(e) => setFiltro(e.target.value)} className={inputClasses} placeholder="Buscar producto…" />
                <div className="mt-2 max-h-44 overflow-y-auto border border-stone-200 rounded-xl divide-y divide-stone-100 bg-white">
                  {lista.length === 0 && <div className="px-3 py-2 text-sm text-stone-500">No hay productos para asignar.</div>}
                  {lista.slice(0, 60).map((p) => (
                    <button key={p.id} type="button" onClick={() => cambiar("POST", p.id)}
                      className="w-full text-left px-3 py-2 text-sm hover:bg-teal-50 flex items-center justify-between">
                      <span>{p.nombre}</span><Plus size={16} className="text-teal-700" />
                    </button>
                  ))}
                </div>
              </div>
            </>
          )}
        </div>
      )}
    </div>
  );
}
