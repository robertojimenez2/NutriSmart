import Link from "next/link";
import type { ReactNode } from "react";

import { BarraSesion } from "@/components/sesion/BarraSesion";
import { obtenerExpiracionSesion, requerirRol } from "@/lib/auth/session";

export const instant = false;

export default async function Layout({ children }: { children: ReactNode }) {
  const usuario = await requerirRol("nutriologo");
  const expiraSesion = await obtenerExpiracionSesion();

  return (
    <div className="zona">
      <BarraSesion usuario={usuario} expiraSesion={expiraSesion} />
      <div className="zona__cuerpo">
        <nav className="zona__nav" aria-label="Menú del nutriólogo">
          <ul>
            <li><Link href="/nutriologo/inicio">Inicio</Link></li>
            <li><Link href="/nutriologo/pacientes">Pacientes</Link></li>
            <li><Link href="/nutriologo/menus">Menús</Link></li>
            <li><Link href="/nutriologo/comidas">Comidas</Link></li>
            <li><Link href="/nutriologo/alimentos/catalogo">Alimentos</Link></li>
            <li><Link href="/nutriologo/asistente/chat">Asistente</Link></li>
            <li><Link href="/nutriologo/asistente/propuestas">Propuestas</Link></li>
            <li><Link href="/nutriologo/asistente/memoria">Memoria</Link></li>
            <li><Link href="/nutriologo/archivos/exportar">Exportar</Link></li>
            <li><Link href="/nutriologo/archivos/importar">Importar</Link></li>
            <li><Link href="/nutriologo/configuracion">Configuración</Link></li>
            <li><Link href="/perfil/datos">Perfil</Link></li>
          </ul>
        </nav>
        <div className="zona__contenido">{children}</div>
      </div>
    </div>
  );
}
