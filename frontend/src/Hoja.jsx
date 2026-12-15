import { Plus, Trash2 } from "lucide-react";
import { aNumero, soloNumero, soloDigitos } from "./ui.jsx";

// Piezas compartidas por las hojas digitales (imitan la distribución de las hojas en papel de la planta).

export const hoyISO = () => new Intl.DateTimeFormat("en-CA", { timeZone: "America/Costa_Rica" }).format(new Date());
export const fechaCorta = (iso) => (iso ? new Date(iso + "T00:00:00").toLocaleDateString("es-CR") : "—");
export const num = (t) => aNumero(t) || 0;
export const kg = (v) => (v === null || v === undefined ? "—" : `${(Math.round(v * 100) / 100).toLocaleString("es-CR")} kg`);
export const pesoTexto = (kgU) => (kgU ? (kgU < 1 ? `${Math.round(kgU * 1000)} g` : `${kgU} kg`) : "—");


export const Barra = ({ children }) => (
  <div className="bg-stone-300 border border-stone-400 text-stone-800 text-[11px] font-bold uppercase tracking-wide text-center py-1.5">{children}</div>
);
export const Cel = ({ etiqueta, children, className = "" }) => (
  <div className={`border border-stone-300 bg-white p-2 ${className}`}>
    <div className="text-[10px] font-bold uppercase tracking-wide text-stone-500 mb-1">{etiqueta}</div>
    {children}
  </div>
);
export const Entrada = ({ className = "", ...p }) => (
  <input {...p} className={`w-full text-lg px-2 py-2.5 border border-stone-300 rounded-md bg-white text-stone-900 focus:outline-none focus:ring-2 focus:ring-teal-300 focus:border-teal-600 ${className}`} />
);
// Teclado numérico grande para lotes y números de equipo: solo salen dígitos, nunca el teclado de letras.
export const EntradaDigitos = ({ value, onChange, maxLength, className = "", ...p }) => (
  <Entrada {...p} type="text" inputMode="numeric" pattern="[0-9]*" autoComplete="off" maxLength={maxLength} value={value}
    onChange={(e) => onChange(soloDigitos(e.target.value))} className={className} />
);
// Para elegir un nombre de la lista de operarios sin escribir
export const SelectorNombre = ({ value, onChange, operarios }) => (
  <select value={value} onChange={(e) => onChange(e.target.value)} className="w-full text-lg px-2 py-2.5 border border-stone-300 rounded-md bg-white">
    <option value="">Elija…</option>
    {operarios.map((o) => <option key={o.id} value={o.nombre}>{o.nombre}</option>)}
  </select>
);
export const Total = ({ etiqueta, valor }) => (
  <div className="flex justify-between items-center bg-stone-100 border border-stone-300 px-3 py-2 text-sm">
    <span className="font-bold uppercase text-[11px] tracking-wide text-stone-600">{etiqueta}</span>
    <b className="text-stone-900">{valor}</b>
  </div>
);

// Tabla como la de la hoja: encabezado gris y una fila por renglón (se pueden agregar renglones)
export function Tabla({ columnas, filas, onChange, nueva, fija = false, listaLotes, calculados = {} }) {
  const grid = { gridTemplateColumns: columnas.map((c) => `${c.fr || 1}fr`).join(" ") + (fija ? "" : " 28px") };
  const set = (i, k, v) => onChange(filas.map((f, j) => (j === i ? { ...f, [k]: v } : f)));
  return (
    <div className="border border-stone-300">
      <div className="grid gap-1.5 bg-stone-200 px-1.5 py-1 text-[10px] font-bold uppercase text-stone-600" style={grid}>
        {columnas.map((c) => <div key={c.k}>{c.label}</div>)}{!fija && <div />}
      </div>
      {filas.map((f, i) => (
        <div key={i} className="grid gap-1.5 items-center px-1.5 py-1.5 border-t border-stone-200 bg-white" style={grid}>
          {columnas.map((c) =>
            c.fijo ? (
              <div key={c.k} className="text-[13px] font-semibold text-stone-800 leading-tight">{calculados[c.k] ? calculados[c.k](f) : f[c.k]}</div>
            ) : (
              <Entrada key={c.k} type="text" value={f[c.k]} placeholder={c.ph || ""}
                inputMode={c.tipo === "num" ? "decimal" : c.tipo === "int" || c.k === "lote" ? "numeric" : "text"}
                pattern={c.tipo === "int" || c.k === "lote" ? "[0-9]*" : undefined} autoComplete="off"
                onChange={(e) => set(i, c.k, c.tipo === "num" ? soloNumero(e.target.value) : c.tipo === "int" || c.k === "lote" ? soloDigitos(e.target.value) : e.target.value)}
                className="!px-1.5 !py-1.5" />
            )
          )}
          {!fija && (
            <button type="button" onClick={() => filas.length > 1 && onChange(filas.filter((_, j) => j !== i))}
              className={`p-1 ${filas.length > 1 ? "text-red-600" : "text-stone-300"}`} aria-label="Quitar renglón"><Trash2 size={16} /></button>
          )}
        </div>
      ))}
      {!fija && (
        <button type="button" onClick={() => onChange([...filas, nueva()])}
          className="flex items-center gap-1 w-full justify-center border-t border-stone-200 bg-stone-50 text-teal-800 font-bold text-sm py-2">
          <Plus size={16} /> Agregar renglón
        </button>
      )}
    </div>
  );
}

