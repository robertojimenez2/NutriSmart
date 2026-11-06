"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import Link from "next/link";

import { Aviso, Boton, Campo } from "@/components/ui";
import { apiCliente } from "@/lib/api/cliente";
import { ErrorApi, mensajeDeError } from "@/lib/api/errores";
import type { MensajeRecuperacionRespuesta } from "@/lib/api/tipos";

export function FormularioRecuperar() {
  const aviso = useRef<HTMLDivElement>(null);
  const [correo, setCorreo] = useState("");
  const [mensaje, setMensaje] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [espera, setEspera] = useState(0);
  const [enviando, setEnviando] = useState(false);

  useEffect(() => {
    if (espera <= 0) return;
    const temporizador = window.setInterval(() => {
      setEspera((segundos) => Math.max(0, segundos - 1));
    }, 1000);
    return () => window.clearInterval(temporizador);
  }, [espera]);

  async function enviar(evento: FormEvent<HTMLFormElement>): Promise<void> {
    evento.preventDefault();
    if (enviando || espera > 0) return;

    setEnviando(true);
    setError(null);
    try {
      const respuesta = await apiCliente<MensajeRecuperacionRespuesta>(
        "/api/v1/auth/recuperar-contrasena",
        { method: "POST", body: JSON.stringify({ correo }) },
      );
      setMensaje(respuesta.mensaje);
    } catch (fallo) {
      if (fallo instanceof ErrorApi && fallo.estado === 429) {
        setEspera(fallo.reintentarEn ?? 60);
      } else {
        setError(mensajeDeError(fallo));
      }
      aviso.current?.focus();
    } finally {
      setEnviando(false);
    }
  }

  if (mensaje) {
    return (
      <div className="acceso__formulario">
        <div ref={aviso} tabIndex={-1}>
          <Aviso tono="info" titulo="Revisa tu correo">
            {mensaje}
          </Aviso>
        </div>
        <Link className="boton boton--secundario boton--ancho" href="/login">
          Volver a iniciar sesión
        </Link>
      </div>
    );
  }

  return (
    <form className="acceso__formulario" onSubmit={enviar}>
      <Campo
        id="recuperar-correo"
        etiqueta="Correo electrónico"
        type="email"
        value={correo}
        onChange={(evento) => setCorreo(evento.target.value)}
        autoComplete="email"
        inputMode="email"
        autoCapitalize="none"
        spellCheck={false}
        ayuda="Enviaremos un enlace de un solo uso si la cuenta existe y está activa."
        requerido
      />

      {error ? (
        <div ref={aviso} tabIndex={-1}>
          <Aviso tono="peligro" titulo="No pudimos enviar el enlace">
            {error}
          </Aviso>
        </div>
      ) : null}

      {espera > 0 ? (
        <Aviso tono="advertencia" titulo="Demasiados intentos">
          Podrás intentarlo de nuevo en {espera}{" "}
          {espera === 1 ? "segundo" : "segundos"}.
        </Aviso>
      ) : null}

      <Boton
        type="submit"
        anchoCompleto
        cargando={enviando}
        disabled={espera > 0}
      >
        {espera > 0 ? `Espera ${espera} s` : "Enviar enlace"}
      </Boton>
      <p className="acceso__pie">
        <Link href="/login">Volver a iniciar sesión</Link>
      </p>
    </form>
  );
}
