import Link from "next/link";
import type { ReactNode } from "react";

import { BarraSesion } from "@/components/sesion/BarraSesion";
import { obtenerExpiracionSesion, requerirRol } from "@/lib/auth/session";

export const instant = false;

export default async function Layout({ children }: { children: ReactNode }) {
  const usuario = await requerirRol("admin");
  const expiraSesion = await obtenerExpiracionSesion();

  return (
    <div className="zona">
      <BarraSesion usuario={usuario} expiraSesion={expiraSesion} />
      <div className="zona__cuerpo">
        <nav className="zona__nav" aria-label="Menú del administrador">
          <ul>
            <li><Link href="/admin/solicitudes">Solicitudes</Link></li>
            <li><Link href="/admin/nutriologos">Nutriólogos</Link></li>
            <li><Link href="/admin/solicitudes-cambio">Cambios de datos</Link></li>
            <li><Link href="/admin/catalogo-global">Catálogo global</Link></li>
            <li><Link href="/perfil/datos">Perfil</Link></li>
          </ul>
        </nav>
        <div className="zona__contenido">{children}</div>
      </div>
    </div>
  );
}
