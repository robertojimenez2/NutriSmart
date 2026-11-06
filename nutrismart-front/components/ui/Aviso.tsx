import type { ReactNode } from "react";
import { Icono, type NombreIcono } from "./Icono";

type Tono = "info" | "exito" | "advertencia" | "peligro" | "clinico";

type Props = {
  tono?: Tono;
  titulo?: string;
  children: ReactNode;
};

const iconoPorTono: Record<Tono, NombreIcono> = {
  info: "info",
  exito: "exito",
  advertencia: "advertencia",
  peligro: "peligro",
  clinico: "info",
};

export function Aviso({ tono = "info", titulo, children }: Props) {
  return (
    <div
      className={`aviso aviso--${tono}`}
      role={tono === "peligro" ? "alert" : undefined}
    >
      <Icono nombre={iconoPorTono[tono]} tamano={18} />
      <div className="aviso__cuerpo">
        {titulo ? <p className="aviso__titulo">{titulo}</p> : null}
        <div className="aviso__texto">{children}</div>
      </div>
    </div>
  );
}
