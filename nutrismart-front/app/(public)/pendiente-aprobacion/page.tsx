import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";

import { BarraSesion } from "@/components/sesion/BarraSesion";
import { Aviso } from "@/components/ui";
import { INICIO_POR_ROL } from "@/lib/auth/constantes";
import {
  obtenerExpiracionSesion,
  obtenerSesion,
} from "@/lib/auth/session";

export const metadata: Metadata = {
  title: "Estado de tu cuenta",
};

export default async function PendienteAprobacionPage() {
  const { usuario, inactiva } = await obtenerSesion();
  if (!usuario) redirect("/login");
  const expiraSesion = await obtenerExpiracionSesion();

  if (!inactiva && usuario.estado === "activo") {
    redirect(INICIO_POR_ROL[usuario.rol] ?? "/");
  }

  const contenido = {
    pendiente: {
      tono: "info" as const,
      titulo: "Tu solicitud está en revisión",
      texto:
        "Administración revisa los datos de tu solicitud. Podrás entrar cuando la cuenta sea aprobada; no necesitas enviarla otra vez.",
    },
    rechazado: {
      tono: "peligro" as const,
      titulo: "Tu solicitud no fue aprobada",
      texto:
        "La cuenta no está habilitada para operar. Si crees que se trata de un error, contacta a administración con el correo de tu solicitud.",
    },
    suspendido: {
      tono: "peligro" as const,
      titulo: "Tu cuenta está suspendida",
      texto:
        "Mientras la suspensión esté activa no puedes consultar pacientes, menús ni datos clínicos. Contacta a administración para revisar tu caso.",
    },
    activo: {
      tono: "info" as const,
      titulo: "Cuenta activa",
      texto: "Tu cuenta puede operar.",
    },
  }[usuario.estado];

  return (
    <div className="zona">
      <BarraSesion usuario={usuario} expiraSesion={expiraSesion} />
      <main className="estado-pagina">
        <p className="t-micro">Cuenta</p>
        <h1 className="t-h1">{contenido.titulo}</h1>
        <Aviso tono={contenido.tono}>{contenido.texto}</Aviso>
        <p className="t-pequeno">
          Correo de la cuenta: <strong>{usuario.correo}</strong>
        </p>
        <div className="estado-pagina__acciones">
          <Link className="boton boton--secundario" href="/login">
            Volver al inicio de sesión
          </Link>
        </div>
      </main>
    </div>
  );
}
