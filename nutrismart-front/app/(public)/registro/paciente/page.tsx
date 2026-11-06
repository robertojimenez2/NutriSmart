import type { Metadata } from "next";
import Link from "next/link";

import { MarcoAcceso } from "@/components/acceso/MarcoAcceso";
import { Aviso } from "@/components/ui";
import { ErrorApi, mensajeDeError } from "@/lib/api/errores";
import { apiServidor } from "@/lib/api/servidor";
import type { InvitacionValidada } from "@/lib/api/tipos";
import { FormularioRegistroPaciente } from "./FormularioRegistroPaciente";

export const metadata: Metadata = { title: "Crear cuenta de paciente" };

export default async function RegistroPacientePage({
  searchParams,
}: {
  searchParams: Promise<{ token?: string }>;
}) {
  const { token } = await searchParams;

  if (!token) {
    return (
      <MarcoAcceso
        titulo="Invitación requerida"
        descripcion="Tu nutriólogo debe enviarte una invitación para crear la cuenta."
      >
        <div className="acceso__formulario">
          <Aviso tono="peligro" titulo="Falta el token">
            Abre el enlace completo que recibiste por correo.
          </Aviso>
          <Link className="boton boton--secundario boton--ancho" href="/login">
            Volver a iniciar sesión
          </Link>
        </div>
      </MarcoAcceso>
    );
  }

  let invitacion: InvitacionValidada;
  try {
    invitacion = await apiServidor<InvitacionValidada>(
      `/api/v1/invitaciones/validar/${encodeURIComponent(token)}` as never,
    );
  } catch (fallo) {
    return (
      <MarcoAcceso
        titulo="Invitación no válida"
        descripcion="El enlace puede haber expirado o ya haberse usado."
      >
        <div className="acceso__formulario">
          <Aviso tono="peligro" titulo="No podemos usar esta invitación">
            {fallo instanceof ErrorApi && (fallo.estado === 404 || fallo.estado === 410)
              ? "Pide a tu nutriólogo que envíe una nueva invitación."
              : mensajeDeError(fallo)}
          </Aviso>
          <Link className="boton boton--secundario boton--ancho" href="/login">
            Volver a iniciar sesión
          </Link>
        </div>
      </MarcoAcceso>
    );
  }

  return (
    <MarcoAcceso
      titulo="Crea tu cuenta"
      descripcion={`Invitación de ${invitacion.nutriologo_nombre}. Al entrar podrás aceptar el vínculo y el aviso de privacidad.`}
    >
      <FormularioRegistroPaciente token={token} correo={invitacion.correo} />
    </MarcoAcceso>
  );
}
