import { Plus, Minus } from "lucide-react";
import { soloNumero } from "./ui.jsx";

// Control numérico (+ / −) con semáforo contra el rango; lo usa la pestaña Laboratorio.
export function evalRange(variable, value) {
  if (value === "" || value === null || value === undefined || isNaN(value)) return "pending";
  if (variable.valor_min == null && variable.valor_max == null) return "pending";
  const v = parseFloat(value);
  if (variable.valor_min != null && v < variable.valor_min) return "bad";
  if (variable.valor_max != null && v > variable.valor_max) return "bad";
  return "good";
}

function badgeClasses(status) {
  if (status === "na") return "bg-stone-200 text-stone-600";
  if (status === "good") return "bg-emerald-50 text-emerald-700";
  if (status === "bad") return "bg-red-50 text-red-700";
  return "bg-stone-100 text-stone-500";
}
function badgeText(status) {
  if (status === "na") return "No aplica";
  if (status === "good") return "Dentro de rango";
  if (status === "bad") return "Fuera de rango";
  return "Toque + para iniciar";
}

export function Stepper({ variable, value, onChange, noAplica, onToggleNoAplica }) {
  const status = noAplica ? "na" : evalRange(variable, value);
  const step = variable.unidad === "%" || variable.nombre.toLowerCase().includes("ph") ? 0.1 : 1;

  function adjust(dir) {
    let current = value === "" || value === undefined ? null : parseFloat(value);
    if (current === null || isNaN(current)) {
      current = (dir === 1 ? variable.valor_min : variable.valor_max) ?? 0;
    } else {
      current = Math.max(0, Math.round((current + dir * step) * 100) / 100);   // humedad, pH y sal nunca son negativos
    }
    onChange(variable.id, String(current));
  }

  return (
    <div className="mb-5">
      <label className="block text-[15px] font-semibold text-stone-800 mb-2">
        {variable.nombre}{" "}
        <span className="font-normal text-stone-500">
          {variable.valor_min != null && variable.valor_max != null ? `(rango ${variable.valor_min}–${variable.valor_max}${variable.unidad || ""})` : variable.valor_max != null ? `(máx. ${variable.valor_max}${variable.unidad || ""})` : variable.valor_min != null ? `(mín. ${variable.valor_min}${variable.unidad || ""})` : ""}
        </span>
      </label>
      <div className={`flex items-center gap-2 ${noAplica ? "opacity-40 pointer-events-none" : ""}`}>
        <div className="flex items-center flex-1 border border-stone-300 rounded-xl overflow-hidden">
          <button type="button" onClick={() => adjust(-1)}
            className="w-12 h-12 flex items-center justify-center bg-teal-50 text-teal-800 active:bg-teal-100 border-r border-stone-300 flex-shrink-0">
            <Minus size={20} strokeWidth={2.5} />
          </button>
          <input
            type="text" inputMode="decimal"
            value={value === undefined || value === "" ? "—" : value}
            onChange={(e) => onChange(variable.id, soloNumero(e.target.value === "—" ? "" : e.target.value))}
            className="flex-1 min-w-0 text-center text-lg font-bold py-3 outline-none"
          />
          <button type="button" onClick={() => adjust(1)}
            className="w-12 h-12 flex items-center justify-center bg-teal-50 text-teal-800 active:bg-teal-100 border-l border-stone-300 flex-shrink-0">
            <Plus size={20} strokeWidth={2.5} />
          </button>
        </div>
        <span className={`text-xs font-bold px-2.5 py-2.5 rounded-lg text-center min-w-[92px] flex-shrink-0 ${badgeClasses(status)}`}>
          {badgeText(status)}
        </span>
      </div>
      <button type="button" onClick={() => onToggleNoAplica(variable.id)}
        className={`mt-2 text-sm font-semibold px-4 py-2.5 rounded-lg border ${noAplica ? "bg-stone-700 text-white border-stone-700" : "bg-white text-stone-600 border-stone-300"}`}>
        {noAplica ? "✓ No aplica (toque para volver a medir)" : "No aplica"}
      </button>
    </div>
  );
}
