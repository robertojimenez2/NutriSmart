"use client";

import { useEffect, useId, useRef, type ReactNode } from "react";
import { Boton } from "./Boton";

type Props = {
  abierto: boolean;
  onCerrar: () => void;
  titulo: string;
  descripcion?: string;
  children: ReactNode;
  acciones?: ReactNode;
};

export function Dialogo({
  abierto,
  onCerrar,
  titulo,
  descripcion,
  children,
  acciones,
}: Props) {
  const referencia = useRef<HTMLDialogElement>(null);
  const tituloId = useId();
  const descripcionId = useId();

  useEffect(() => {
    const dialogo = referencia.current;
    if (!dialogo) return;

    if (abierto && !dialogo.open) {
      dialogo.showModal();
    } else if (!abierto && dialogo.open) {
      dialogo.close();
    }
  }, [abierto]);

  useEffect(() => {
    const dialogo = referencia.current;
    if (!dialogo) return;

    const alCerrar = () => onCerrar();
    dialogo.addEventListener("close", alCerrar);
    return () => dialogo.removeEventListener("close", alCerrar);
  }, [onCerrar]);

  return (
    <dialog
      ref={referencia}
      className="dialogo"
      aria-labelledby={tituloId}
      aria-describedby={descripcion ? descripcionId : undefined}
      onCancel={(evento) => {
        evento.preventDefault();
        onCerrar();
      }}
      onClick={(evento) => {
        if (evento.target === referencia.current) onCerrar();
      }}
    >
      <div className="dialogo__cabecera">
        <h2 className="dialogo__titulo" id={tituloId}>
          {titulo}
        </h2>
        <Boton
          variante="terciario"
          tamano="pequeno"
          onClick={onCerrar}
          aria-label="Cerrar diálogo"
        >
          Cerrar
        </Boton>
      </div>
      {descripcion ? (
        <p className="dialogo__descripcion" id={descripcionId}>
          {descripcion}
        </p>
      ) : null}
      <div className="dialogo__cuerpo">{children}</div>
      {acciones ? <div className="dialogo__pie">{acciones}</div> : null}
    </dialog>
  );
}
