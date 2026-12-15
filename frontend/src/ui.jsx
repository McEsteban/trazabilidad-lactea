import { useState } from "react";
import { Eye, EyeOff } from "lucide-react";

// Adapts to the address the app is opened from (PC or iPhone via the network IP).
// In production it can be set with VITE_API_URL; otherwise the same machine on port 8000 is used (tablets on the local network).
export const API_BASE = (import.meta.env.VITE_API_URL || `http://${window.location.hostname}:8000`).replace(/\/$/, "");
export const comoLista = (x) => (Array.isArray(x) ? x : []);
const ERROR_RED = "Could not connect to the server. Check that the backend is running.";

export const selectClasses =
  "w-full text-lg px-3.5 py-3.5 border border-stone-300 rounded-xl bg-white text-stone-900 focus:outline-none focus:ring-2 focus:ring-teal-300 focus:border-teal-600";
export const inputClasses = selectClasses;
export const btnPrimario =
  "w-full py-4 rounded-xl bg-teal-700 text-white font-bold text-[17px] disabled:opacity-40 active:bg-teal-800";
export const btnSecundario =
  "py-4 px-5 rounded-xl border border-stone-300 bg-white text-stone-700 font-bold text-[17px] active:bg-stone-100";

export async function pedir(url, opciones) {
  const res = await fetch(`${API_BASE}${url}`, opciones);
  if (!res.ok) {
    const e = await res.json().catch(() => ({}));
    throw new Error(typeof e.detail === "string" ? e.detail
      : res.status >= 500 ? `The server had an error (${res.status}). Check the backend terminal; the latest SQL script may need to be run.`
      : "The operation could not be completed");
  }
  return res.json();
}
export const enviarJSON = (url, cuerpo, metodo = "POST") =>
  pedir(url, { method: metodo, headers: { "Content-Type": "application/json" }, body: JSON.stringify(cuerpo) });

export const mensajeError = (e) => (e instanceof TypeError ? ERROR_RED : e.message);

export function ProgressBar({ step, total = 3 }) {
  return (
    <div className="flex gap-1.5 mb-5">
      {Array.from({ length: total }, (_, i) => (
        <div key={i} className={`h-1.5 flex-1 rounded-full ${i <= step ? "bg-teal-700" : "bg-stone-200"}`} />
      ))}
    </div>
  );
}

export function Row({ k, v, bad }) {
  return (
    <div className="flex justify-between items-start py-3 gap-2.5">
      <div className="text-sm text-stone-500">{k}</div>
      <div className={`text-base font-bold text-right ${bad ? "text-red-600" : "text-stone-900"}`}>{v} {bad ? "⚠" : ""}</div>
    </div>
  );
}

export function Cabecera({ letra, titulo, subtitulo }) {
  return (
    <div className="flex items-center gap-3 mb-5">
      <div className="w-11 h-11 rounded-xl bg-teal-700 text-white flex items-center justify-center font-bold text-lg flex-shrink-0">{letra}</div>
      <div>
        <h1 className="text-[17px] font-bold text-stone-900 leading-tight">{titulo}</h1>
        <p className="text-[13px] text-stone-500">{subtitulo}</p>
      </div>
    </div>
  );
}

export function Etiqueta({ children, nota }) {
  return (
    <label className="block text-[15px] font-semibold text-stone-800 mt-4 mb-2 first:mt-0">
      {children} {nota && <span className="font-normal text-stone-500">{nota}</span>}
    </label>
  );
}

export function Aviso({ tipo = "error", children }) {
  const c = tipo === "error" ? "bg-red-50 border-red-100 text-red-700"
    : tipo === "aviso" ? "bg-amber-50 border-amber-200 text-amber-900" : "bg-teal-50 border-teal-100 text-teal-800";
  return <div className={`mb-4 border rounded-xl px-3.5 py-3 text-sm ${c}`}>{children}</div>;
}

// Large single-choice buttons (e.g. production type, conforming / non-conforming)
export function Opciones({ opciones, valor, onChange }) {
  return (
    <div className="flex gap-2 flex-wrap">
      {opciones.map((o) => (
        <button key={o.valor} type="button" onClick={() => onChange(o.valor)}
          className={`flex-1 min-w-[44%] py-3 rounded-xl font-bold text-[15px] border-2 ${
            valor === o.valor ? (o.malo ? "bg-red-600 text-white border-red-600" : "bg-teal-700 text-white border-teal-700")
              : "bg-white text-stone-700 border-stone-300 active:bg-stone-100"}`}>
          {o.etiqueta}
        </button>
      ))}
    </div>
  );
}

export const aNumero = (t) => (t === "" || t === undefined || t === null || isNaN(t) ? null : parseFloat(t));
export const soloDigitos = (t) => String(t ?? "").replace(/\D/g, "");
// Quantity fields: only digits and ONE decimal separator (a comma becomes a dot). Any letter or symbol
// is dropped while typing, so "1.2.3", "5-3" or "12abc" can never stay in the field.
// The minus sign is only accepted at the start and only where it makes sense (temperatures: a freezer is below zero).
export const soloNumero = (t, { negativo = false } = {}) => {
  let s = String(t ?? "").replace(/,/g, ".");
  const menos = negativo && s.trimStart().startsWith("-");
  s = s.replace(/[^0-9.]/g, "");
  const punto = s.indexOf(".");
  if (punto >= 0) s = s.slice(0, punto + 1) + s.slice(punto + 1).replace(/\./g, "");
  return (menos ? "-" : "") + s;
};
export const soloTemperatura = (t) => soloNumero(t, { negativo: true });

// Operator PIN: signs each record. Digits only, hidden, with a button to show it while typing.
export function ClaveOperario({ value, onChange, nombre, className = "" }) {
  const [ver, setVer] = useState(false);
  return (
    <div className={className}>
      <label className="block text-[15px] font-semibold text-stone-800 mt-4 mb-2">
        PIN for {nombre || "the person recording"} <span className="font-normal text-stone-500">· 4 to 8 digits</span>
      </label>
      <div className="flex gap-2">
        <input type={ver ? "text" : "password"} inputMode="numeric" pattern="[0-9]*" autoComplete="off" maxLength={8}
          value={value} onChange={(e) => onChange(soloDigitos(e.target.value))} placeholder="••••"
          aria-label="Operator PIN" className={`${inputClasses} tracking-[0.4em] text-center font-bold`} />
        <button type="button" onClick={() => setVer((v) => !v)} aria-label={ver ? "Hide PIN" : "Show PIN"}
          className="px-4 rounded-xl border border-stone-300 bg-white text-stone-600 active:bg-stone-100">
          {ver ? <EyeOff size={20} /> : <Eye size={20} />}
        </button>
      </div>
      <p className="text-xs text-stone-500 mt-1.5">The PIN confirms that you are the one recording. Do not share it.</p>
    </div>
  );
}
