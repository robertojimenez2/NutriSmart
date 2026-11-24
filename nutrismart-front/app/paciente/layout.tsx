import Link from "next/link";
import type { ReactNode } from "react";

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
        <nav className="zona__nav" aria-label="Menú del paciente">
          <ul>
            <li>
              <Link href="/paciente/inicio">Inicio</Link>
            </li>
            <li>
              <Link href="/paciente/mis-menus">Mis menús</Link>
            </li>
            <li>
              <Link href="/paciente/mi-nutriologo">Mi nutriólogo</Link>
            </li>
            <li>
              <Link href="/paciente/mis-datos">Mis datos</Link>
            </li>
            {/* <li><Link href="/perfil/datos">Perfil</Link></li> */}
          </ul>
        </nav>
        <div className="zona__contenido">{children}</div>
      </div>
    </div>
  );
}
