import Link from "next/link";
import type { ReactNode } from "react";

import { BarraSesion } from "@/components/sesion/BarraSesion";
import { requerirAutenticado } from "@/lib/auth/session";

export default async function Layout({ children }: { children: ReactNode }) {
  const usuario = await requerirAutenticado();

  return (
    <div className="zona">
      <BarraSesion usuario={usuario} />
      <div className="zona__cuerpo">
        <nav className="zona__nav" aria-label="Menú de perfil">
          <ul>
            <li><Link href="/perfil/datos">Datos</Link></li>
            <li><Link href="/perfil/seguridad">Seguridad</Link></li>
            <li><Link href="/perfil/privacidad">Privacidad</Link></li>
          </ul>
        </nav>
        <div className="zona__contenido">{children}</div>
      </div>
    </div>
  );
}
