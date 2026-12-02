"use client";

import { useEffect, useSyncExternalStore } from "react";

type Tema = "claro" | "oscuro" | "sistema";

const CLAVE_TEMA = "ns-tema";
const EVENTO_TEMA = "ns-tema-cambio";

const OPCIONES: { valor: Tema; etiqueta: string; descripcion: string }[] = [
  {
    valor: "claro",
    etiqueta: "Claro",
    descripcion: "Fondo claro en todas las pantallas.",
  },
  {
    valor: "oscuro",
    etiqueta: "Oscuro",
    descripcion: "Menos brillo para trabajar con poca luz.",
  },
  {
    valor: "sistema",
    etiqueta: "Automático",
    descripcion: "Sigue la preferencia de tu sistema operativo.",
  },
];

function leerTema(): Tema {
  try {
    const valor = localStorage.getItem(CLAVE_TEMA);
    if (valor === "claro" || valor === "oscuro" || valor === "sistema") {
      return valor;
    }
  } catch {
    // Sin acceso al almacenamiento: se usa la preferencia del sistema.
  }
  return "sistema";
}

function suscribir(alCambiar: () => void): () => void {
  function alCambiarAlmacenamiento(evento: StorageEvent): void {
    if (evento.key !== CLAVE_TEMA) return;
    alCambiar();
  }

  window.addEventListener(EVENTO_TEMA, alCambiar);
  window.addEventListener("storage", alCambiarAlmacenamiento);
  return () => {
    window.removeEventListener(EVENTO_TEMA, alCambiar);
    window.removeEventListener("storage", alCambiarAlmacenamiento);
  };
}

function aplicarTema(tema: Tema): void {
  const oscuro =
    tema === "oscuro" ||
    (tema === "sistema" &&
      window.matchMedia("(prefers-color-scheme: dark)").matches);
  document.documentElement.dataset.tema = oscuro ? "oscuro" : "claro";
}

export function SelectorTema() {
  const tema = useSyncExternalStore(suscribir, leerTema, () => "sistema");

  function cambiar(nuevo: Tema): void {
    aplicarTema(nuevo);
    try {
      localStorage.setItem(CLAVE_TEMA, nuevo);
    } catch {
      // Sin persistencia: el tema sigue activo en esta sesión.
    }
    window.dispatchEvent(new Event(EVENTO_TEMA));
  }

  useEffect(() => {
    if (tema !== "sistema") return;

    const consulta = window.matchMedia("(prefers-color-scheme: dark)");
    const alCambiar = () => {
      aplicarTema("sistema");
      window.dispatchEvent(new Event(EVENTO_TEMA));
    };
    consulta.addEventListener("change", alCambiar);
    return () => consulta.removeEventListener("change", alCambiar);
  }, [tema]);

  return (
    <fieldset className="campo tema-opciones">
      <legend className="campo__etiqueta">Tema de la interfaz</legend>
      {OPCIONES.map((opcion) => (
        <label
          key={opcion.valor}
          className="tema-opcion"
          htmlFor={`tema-${opcion.valor}`}
        >
          <input
            id={`tema-${opcion.valor}`}
            type="radio"
            name="tema"
            value={opcion.valor}
            checked={tema === opcion.valor}
            onChange={() => cambiar(opcion.valor)}
          />
          <span className="tema-opcion__texto">
            <span className="tema-opcion__etiqueta">{opcion.etiqueta}</span>
            <span className="tema-opcion__descripcion">
              {opcion.descripcion}
            </span>
          </span>
        </label>
      ))}
    </fieldset>
  );
}
