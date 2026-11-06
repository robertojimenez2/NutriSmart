"use client";

import Link from "next/link";
import { useEffect } from "react";

import { Boton } from "@/components/ui";
import { EstadoPagina } from "./EstadoPagina";

type Props = {
  error: Error & { digest?: string };
  reset: () => void;
  inicio: string;
};

export function ErrorZona({ error, reset, inicio }: Props) {
  useEffect(() => {
    if (process.env.NODE_ENV !== "production") {
      console.error(error);
    }
  }, [error]);

  return (
    <EstadoPagina
      icono="peligro"
      titulo="Algo salió mal"
      acciones={
        <>
          <Boton onClick={reset}>Reintentar</Boton>
          <Link className="boton boton--terciario" href={inicio}>
            Volver al inicio
          </Link>
        </>
      }
    >
      <p>
        No pudimos cargar esta sección. Inténtalo de nuevo; si el problema
        continúa, revisa tu conexión.
      </p>
      {process.env.NODE_ENV !== "production" && error.message ? (
        <p className="estado-pagina__detalle">{error.message}</p>
      ) : null}
    </EstadoPagina>
  );
}
