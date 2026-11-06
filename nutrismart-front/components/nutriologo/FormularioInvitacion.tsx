"use client";

import { useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";

import { Aviso, Boton, Campo } from "@/components/ui";
import { apiCliente } from "@/lib/api/cliente";
import { mensajeDeError } from "@/lib/api/errores";
import type { Invitacion } from "@/lib/api/tipos";

export function FormularioInvitacion() {
  const router = useRouter();
  const aviso = useRef<HTMLDivElement>(null);
  const [correo, setCorreo] = useState("");
  const [enlace, setEnlace] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  async function enviar(evento: FormEvent<HTMLFormElement>): Promise<void> {
    evento.preventDefault();
    if (enviando) return;
    setEnviando(true);
    setError(null);
    setEnlace(null);
    try {
      const invitacion = await apiCliente<Invitacion>("/api/v1/invitaciones", {
        method: "POST",
        body: JSON.stringify({ correo }),
      });
      if (invitacion.token) {
        setEnlace(`${window.location.origin}/registro/paciente?token=${encodeURIComponent(invitacion.token)}`);
      }
      setCorreo("");
      router.refresh();
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
    } finally {
      setEnviando(false);
    }
  }

  return (
    <form className="formulario" onSubmit={enviar}>
      <Campo
        id="invitacion-correo"
        etiqueta="Correo del paciente"
        type="email"
        value={correo}
        onChange={(evento) => setCorreo(evento.target.value)}
        autoComplete="email"
        inputMode="email"
        ayuda="Recibirá un enlace de un solo uso para crear su cuenta."
        requerido
      />
      {error ? (
        <div ref={aviso} tabIndex={-1}>
          <Aviso tono="peligro" titulo="No pudimos crear la invitación">
            {error}
          </Aviso>
        </div>
      ) : null}
      {enlace ? (
        <Aviso tono="exito" titulo="Invitación creada">
          <p>Comparte este enlace por el canal acordado:</p>
          <p className="t-pequeno" style={{ overflowWrap: "anywhere" }}>{enlace}</p>
        </Aviso>
      ) : null}
      <div className="formulario__acciones">
        <Boton type="submit" cargando={enviando}>Enviar invitación</Boton>
      </div>
    </form>
  );
}
