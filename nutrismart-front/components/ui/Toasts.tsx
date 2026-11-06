"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { Icono, type NombreIcono } from "./Icono";

export type TonoToast = "info" | "exito" | "advertencia" | "peligro";

type Entrada = {
  id: number;
  titulo: string;
  descripcion?: string;
  tono: TonoToast;
};

type Contexto = {
  mostrarToast: (entrada: Omit<Entrada, "id">) => void;
};

const ContextoToasts = createContext<Contexto | null>(null);

const iconoPorTono: Record<TonoToast, NombreIcono> = {
  info: "info",
  exito: "exito",
  advertencia: "advertencia",
  peligro: "peligro",
};

export function ProveedorToasts({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Entrada[]>([]);
  const siguienteId = useRef(0);
  const temporizadores = useRef<number[]>([]);

  const quitar = useCallback((id: number) => {
    setToasts((actuales) => actuales.filter((toast) => toast.id !== id));
  }, []);

  const mostrarToast = useCallback(
    (entrada: Omit<Entrada, "id">) => {
      siguienteId.current += 1;
      const id = siguienteId.current;
      setToasts((actuales) => [...actuales, { ...entrada, id }]);

      const temporizador = window.setTimeout(() => quitar(id), 6000);
      temporizadores.current.push(temporizador);
    },
    [quitar],
  );

  useEffect(() => {
    const pendientes = temporizadores.current;
    return () => {
      pendientes.forEach((temporizador) => window.clearTimeout(temporizador));
    };
  }, []);

  const valor = useMemo(() => ({ mostrarToast }), [mostrarToast]);

  return (
    <ContextoToasts.Provider value={valor}>
      {children}
      <div className="toasts">
        {toasts.map((toast) => (
          <div
            key={toast.id}
            className={`toast toast--${toast.tono}`}
            role={toast.tono === "peligro" ? "alert" : "status"}
          >
            <Icono nombre={iconoPorTono[toast.tono]} tamano={18} />
            <div className="toast__cuerpo">
              <p className="toast__titulo">{toast.titulo}</p>
              {toast.descripcion ? (
                <p className="toast__descripcion">{toast.descripcion}</p>
              ) : null}
            </div>
            <button
              type="button"
              className="toast__cerrar"
              aria-label="Cerrar aviso"
              onClick={() => quitar(toast.id)}
            >
              <span aria-hidden="true">×</span>
            </button>
          </div>
        ))}
      </div>
    </ContextoToasts.Provider>
  );
}

export function useToasts() {
  const contexto = useContext(ContextoToasts);
  if (!contexto) {
    throw new Error("useToasts debe usarse dentro de ProveedorToasts");
  }
  return contexto;
}
