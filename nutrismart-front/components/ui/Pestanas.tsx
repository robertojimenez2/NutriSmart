"use client";

import {
  useId,
  useRef,
  useState,
  type KeyboardEvent,
  type ReactNode,
} from "react";

export type Pestana = {
  id: string;
  etiqueta: string;
  contenido: ReactNode;
};

type Props = {
  etiqueta: string;
  pestanas: Pestana[];
  inicial?: string;
};

export function Pestanas({ etiqueta, pestanas, inicial }: Props) {
  const base = useId();
  const [activa, setActiva] = useState(inicial ?? pestanas[0]?.id ?? "");
  const botones = useRef<Record<string, HTMLButtonElement | null>>({});

  function alPresionarTecla(
    evento: KeyboardEvent<HTMLButtonElement>,
    indice: number,
  ) {
    const teclas = ["ArrowLeft", "ArrowRight", "Home", "End"];
    if (!teclas.includes(evento.key)) return;

    evento.preventDefault();
    let destino = indice;

    if (evento.key === "ArrowRight") {
      destino = (indice + 1) % pestanas.length;
    } else if (evento.key === "ArrowLeft") {
      destino = (indice - 1 + pestanas.length) % pestanas.length;
    } else if (evento.key === "Home") {
      destino = 0;
    } else if (evento.key === "End") {
      destino = pestanas.length - 1;
    }

    const pestana = pestanas[destino];
    if (!pestana) return;
    setActiva(pestana.id);
    botones.current[pestana.id]?.focus();
  }

  return (
    <div>
      <div className="pestanas" role="tablist" aria-label={etiqueta}>
        {pestanas.map((pestana, indice) => {
          const seleccionada = pestana.id === activa;
          return (
            <button
              key={pestana.id}
              ref={(nodo) => {
                botones.current[pestana.id] = nodo;
              }}
              type="button"
              role="tab"
              id={`${base}-tab-${pestana.id}`}
              aria-selected={seleccionada}
              aria-controls={`${base}-panel-${pestana.id}`}
              tabIndex={seleccionada ? 0 : -1}
              className="pestana"
              onClick={() => setActiva(pestana.id)}
              onKeyDown={(evento) => alPresionarTecla(evento, indice)}
            >
              {pestana.etiqueta}
            </button>
          );
        })}
      </div>
      {pestanas.map((pestana) => (
        <div
          key={pestana.id}
          role="tabpanel"
          id={`${base}-panel-${pestana.id}`}
          aria-labelledby={`${base}-tab-${pestana.id}`}
          className="pestana__panel"
          tabIndex={0}
          hidden={pestana.id !== activa}
        >
          {pestana.contenido}
        </div>
      ))}
    </div>
  );
}
