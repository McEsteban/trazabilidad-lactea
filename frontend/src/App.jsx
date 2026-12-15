import { useState } from "react";
import Laboratorio from "./Laboratorio.jsx";
import Produccion from "./Produccion.jsx";
import MateriaPrima from "./MateriaPrima.jsx";
import Inventario from "./Inventario.jsx";
import Configuracion from "./Configuracion.jsx";
import { Settings } from "lucide-react";

const TABS = [
  { id: "laboratorio", label: "Laboratorio" },
  { id: "produccion", label: "Producción" },
  { id: "materia", label: "Recepción" },
  { id: "inventario", label: "Inventario" },
];

export default function App() {
  const [tab, setTab] = useState("laboratorio");

  return (
    <div className="min-h-screen bg-stone-50">
      <div className="sticky top-0 z-10 bg-stone-50 border-b border-stone-200">
        <div className="max-w-md mx-auto px-3 pt-2.5 flex justify-center">
          <img src="/logo.png" alt="Trazabilidad Láctea" className="h-11 w-auto select-none" draggable="false" />
        </div>
        <div className="max-w-md mx-auto px-3 py-3 flex gap-1.5">
          {TABS.map((t) => (
            <button key={t.id} type="button" onClick={() => setTab(t.id)}
              className={`flex-1 py-3 rounded-xl font-bold text-[13px] border-2 min-w-0 px-0 ${
                tab === t.id ? "bg-teal-700 text-white border-teal-700" : "bg-white text-stone-700 border-stone-300 active:bg-stone-100"}`}>
              {t.label}
            </button>
          ))}
          {/* Configuración: acceso restringido con clave de administrador */}
          <button type="button" onClick={() => setTab("config")} aria-label="Configuración"
            className={`w-10 flex-shrink-0 flex items-center justify-center rounded-xl border-2 ${
              tab === "config" ? "bg-teal-700 text-white border-teal-700" : "bg-white text-stone-500 border-stone-300 active:bg-stone-100"}`}>
            <Settings size={20} />
          </button>
        </div>
      </div>

      {/* Las pestañas quedan montadas: si alguien cambia a la mitad, no pierde lo que ya llenó. */}
      <div data-tab="laboratorio" className={tab === "laboratorio" ? "" : "hidden"}><Laboratorio /></div>
      <div data-tab="produccion" className={tab === "produccion" ? "" : "hidden"}><Produccion /></div>
      <div data-tab="materia" className={tab === "materia" ? "" : "hidden"}><MateriaPrima /></div>
      <div data-tab="inventario" className={tab === "inventario" ? "" : "hidden"}>{tab === "inventario" && <Inventario />}</div>
      <div data-tab="config" className={tab === "config" ? "" : "hidden"}><Configuracion /></div>
    </div>
  );
}
