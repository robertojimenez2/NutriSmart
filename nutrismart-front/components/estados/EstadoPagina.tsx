import type { ReactNode } from "react";

import { Icono, type NombreIcono } from "@/components/ui";

type Props = {
  icono?: NombreIcono;
  titulo: string;
  children?: ReactNode;
  acciones?: ReactNode;
};

export function EstadoPagina({
  icono = "info",
  titulo,
  children,
  acciones,
}: Props) {
  return (
    <div className="estado-pagina">
      <div className="estado-pagina__icono">
        <Icono nombre={icono} tamano={32} />
      </div>
      <h1 className="t-h1">{titulo}</h1>
      {children ? <div className="t-cuerpo">{children}</div> : null}
      {acciones ? (
        <div className="estado-pagina__acciones">{acciones}</div>
      ) : null}
    </div>
  );
}
