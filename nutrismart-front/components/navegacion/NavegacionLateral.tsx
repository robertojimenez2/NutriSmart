"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  useEffect,
  useRef,
  useState,
  useSyncExternalStore,
} from "react";

import { ETIQUETA_ZONA, GRUPOS_NAV, type ZonaNav } from "./config";
import { IconoNav } from "./iconos";

const CLAVE_COLAPSO = "ns-nav-colapsada";
const EVENTO_COLAPSO = "ns-nav-colapso";

function esActivo(pathname: string, href: string): boolean {
  return pathname === href || pathname.startsWith(`${href}/`);
}

function suscribirColapso(devolver: () => void) {
  window.addEventListener("storage", devolver);
  window.addEventListener(EVENTO_COLAPSO, devolver);
  return () => {
    window.removeEventListener("storage", devolver);
    window.removeEventListener(EVENTO_COLAPSO, devolver);
  };
}

function leerColapso(): boolean {
  try {
    return window.localStorage.getItem(CLAVE_COLAPSO) === "1";
  } catch {
    return false;
  }
}

function leerColapsoServidor(): boolean {
  return false;
}

export function NavegacionLateral({ zona }: { zona: ZonaNav }) {
  const pathname = usePathname();
  const colapsada = useSyncExternalStore(
    suscribirColapso,
    leerColapso,
    leerColapsoServidor,
  );
  const [abierta, setAbierta] = useState(false);
  const referenciaCerrar = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!abierta) return;

    referenciaCerrar.current?.focus();

    const overflowPrevio = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    function alPresionarTecla(evento: KeyboardEvent) {
      if (evento.key === "Escape") setAbierta(false);
    }

    document.addEventListener("keydown", alPresionarTecla);
    return () => {
      document.body.style.overflow = overflowPrevio;
      document.removeEventListener("keydown", alPresionarTecla);
    };
  }, [abierta]);

  function alternarColapso() {
    const siguiente = !colapsada;
    try {
      window.localStorage.setItem(CLAVE_COLAPSO, siguiente ? "1" : "0");
    } catch {
      // Sin persistencia disponible.
    }
    window.dispatchEvent(new Event(EVENTO_COLAPSO));
  }

  const etiqueta = ETIQUETA_ZONA[zona];
  const grupos = GRUPOS_NAV[zona];

  return (
    <>
      <button
        className="nav-movil-boton"
        type="button"
        onClick={() => setAbierta(true)}
        aria-expanded={abierta}
        aria-controls="nav-lateral"
      >
        <IconoNav nombre="menu" />
        <span>Menú</span>
      </button>

      <div
        className={`nav-velo${abierta ? " nav-velo--visible" : ""}`}
        onClick={() => setAbierta(false)}
        aria-hidden="true"
      />

      <aside
        id="nav-lateral"
        className={`navegacion${colapsada ? " navegacion--colapsada" : ""}${
          abierta ? " navegacion--abierta" : ""
        }`}
      >
        <div className="navegacion__cabecera">
          <span className="navegacion__marca">NutriSmart</span>
          <button
            ref={referenciaCerrar}
            className="navegacion__cerrar"
            type="button"
            onClick={() => setAbierta(false)}
            aria-label="Cerrar menú"
          >
            <IconoNav nombre="cerrar" />
          </button>
        </div>

        <nav className="nav-principal" aria-label={etiqueta}>
          {grupos.map((grupo) => (
            <div className="nav-grupo" key={grupo.titulo}>
              <p className="nav-grupo__titulo">{grupo.titulo}</p>
              <ul>
                {grupo.items.map((item) => {
                  const activo = esActivo(pathname, item.href);
                  return (
                    <li key={item.href}>
                      <Link
                        className="nav-enlace"
                        href={item.href}
                        aria-current={activo ? "page" : undefined}
                        title={item.etiqueta}
                        onClick={() => setAbierta(false)}
                      >
                        <IconoNav
                          nombre={item.icono}
                          className="nav-enlace__icono"
                        />
                        <span className="nav-enlace__texto">
                          {item.etiqueta}
                        </span>
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </div>
          ))}
        </nav>

        <div className="navegacion__pie">
          <button
            className="navegacion__colapsar"
            type="button"
            onClick={alternarColapso}
            aria-label={colapsada ? "Expandir menú" : "Contraer menú"}
            aria-pressed={colapsada}
            title={colapsada ? "Expandir menú" : "Contraer menú"}
          >
            <IconoNav nombre={colapsada ? "expandir" : "contraer"} />
            <span>Contraer</span>
          </button>
        </div>
      </aside>
    </>
  );
}
