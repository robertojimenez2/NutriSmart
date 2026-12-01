"use client";

import { useSyncExternalStore } from "react";

import { Icono } from "./Icono";

type Tema = "claro" | "oscuro";

const CLAVE_TEMA = "ns-tema";
const EVENTO_TEMA = "ns-tema-cambio";

function leerTema(): Tema {
  return document.documentElement.dataset.tema === "oscuro" ? "oscuro" : "claro";
}

function suscribir(alCambiar: () => void): () => void {
  function alCambiarOtraPestana(evento: StorageEvent): void {
    if (evento.key !== CLAVE_TEMA) return;
    document.documentElement.dataset.tema =
      evento.newValue === "oscuro" ? "oscuro" : "claro";
    alCambiar();
  }

  window.addEventListener(EVENTO_TEMA, alCambiar);
  window.addEventListener("storage", alCambiarOtraPestana);
  return () => {
    window.removeEventListener(EVENTO_TEMA, alCambiar);
    window.removeEventListener("storage", alCambiarOtraPestana);
  };
}

export function BotonTema() {
  const tema = useSyncExternalStore(suscribir, leerTema, () => "claro");

  function alternar(): void {
    const nuevo: Tema = tema === "oscuro" ? "claro" : "oscuro";
    document.documentElement.dataset.tema = nuevo;
    try {
      localStorage.setItem(CLAVE_TEMA, nuevo);
    } catch {
      // Sin persistencia: el tema sigue activo en esta sesión.
    }
    window.dispatchEvent(new Event(EVENTO_TEMA));
  }

  return (
    <button
      type="button"
      className="boton-tema"
      onClick={alternar}
      aria-label={
        tema === "oscuro" ? "Cambiar a tema claro" : "Cambiar a tema oscuro"
      }
      title={tema === "oscuro" ? "Tema claro" : "Tema oscuro"}
    >
      <span className="boton-tema__icono boton-tema__icono--sol">
        <Icono nombre="sol" tamano={18} />
      </span>
      <span className="boton-tema__icono boton-tema__icono--luna">
        <Icono nombre="luna" tamano={18} />
      </span>
    </button>
  );
}
