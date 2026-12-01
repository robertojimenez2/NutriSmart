import type { ReactNode } from "react";

import { NavegacionLateral } from "@/components/navegacion/NavegacionLateral";
import { BarraSesion } from "@/components/sesion/BarraSesion";
import { obtenerExpiracionSesion, requerirRol } from "@/lib/auth/session";

export const instant = false;

export default async function Layout({ children }: { children: ReactNode }) {
  const usuario = await requerirRol("paciente");
  const expiraSesion = await obtenerExpiracionSesion();

  return (
    <div className="zona">
      <BarraSesion usuario={usuario} expiraSesion={expiraSesion} />
      <div className="zona__cuerpo">
        <NavegacionLateral zona="paciente" />
        <div className="zona__contenido">{children}</div>
      </div>
    </div>
  );
}
