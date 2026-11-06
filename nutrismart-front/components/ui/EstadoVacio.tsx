import type { ReactNode } from "react";

type Props = {
  titulo: string;
  descripcion: string;
  accion?: ReactNode;
  className?: string;
};

export function EstadoVacio({
  titulo,
  descripcion,
  accion,
  className = "",
}: Props) {
  return (
    <div className={`estado-vacio ${className}`.trim()}>
      <h3 className="estado-vacio__titulo">{titulo}</h3>
      <p className="estado-vacio__descripcion">{descripcion}</p>
      {accion}
    </div>
  );
}
