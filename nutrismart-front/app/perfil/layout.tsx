import type { ReactNode } from "react";

import { NavegacionLateral } from "@/components/navegacion/NavegacionLateral";
import { BotonRegresar } from "@/components/perfil/BotonRegresar";
import { BarraSesion } from "@/components/sesion/BarraSesion";
import { INICIO_POR_ROL } from "@/lib/auth/constantes";
import {
  obtenerExpiracionSesion,
  requerirAutenticado,
} from "@/lib/auth/session";

export const instant = false;

export default async function Layout({ children }: { children: ReactNode }) {
  const usuario = await requerirAutenticado();
  const expiraSesion = await obtenerExpiracionSesion();

  return (
    <div className="zona">
      <BarraSesion usuario={usuario} expiraSesion={expiraSesion} />
      <div className="zona__cuerpo">
        <NavegacionLateral zona="perfil" />
        <div className="zona__contenido">
          <BotonRegresar fallbackHref={INICIO_POR_ROL[usuario.rol]} />
          {children}
        </div>
      </div>
    </div>
  );
}
