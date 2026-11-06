"use client";

import { useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";

import { Aviso, Boton, Campo } from "@/components/ui";
import { cerrarSesion } from "@/lib/api/auth";
import { apiCliente } from "@/lib/api/cliente";
import { mensajeDeError } from "@/lib/api/errores";

export function FormularioSeguridad() {
  const router = useRouter();
  const aviso = useRef<HTMLDivElement>(null);
  const [actual, setActual] = useState("");
  const [nueva, setNueva] = useState("");
  const [confirmar, setConfirmar] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [listo, setListo] = useState(false);
  const [enviando, setEnviando] = useState(false);

  async function enviar(evento: FormEvent<HTMLFormElement>): Promise<void> {
    evento.preventDefault();
    if (enviando) return;
    if (nueva !== confirmar) {
      setError("La nueva contraseña y su confirmación no coinciden.");
      aviso.current?.focus();
      return;
    }

    setEnviando(true);
    setError(null);
    try {
      await apiCliente("/api/v1/auth/me/contrasena", {
        method: "PUT",
        body: JSON.stringify({
          contrasena_actual: actual,
          contrasena_nueva: nueva,
        }),
      });
      setListo(true);
      try {
        await cerrarSesion();
      } catch {
        // La contraseña ya cambió; la salida local continúa.
      }
      router.replace("/login");
      router.refresh();
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
      setEnviando(false);
    }
  }

  return (
    <form className="formulario" onSubmit={enviar}>
      <Campo
        id="seguridad-actual"
        etiqueta="Contraseña actual"
        type="password"
        value={actual}
        onChange={(evento) => setActual(evento.target.value)}
        autoComplete="current-password"
        requerido
      />
      <Campo
        id="seguridad-nueva"
        etiqueta="Nueva contraseña"
        type="password"
        value={nueva}
        onChange={(evento) => setNueva(evento.target.value)}
        autoComplete="new-password"
        ayuda="Mínimo 8 caracteres, con al menos una letra y un número."
        requerido
      />
      <Campo
        id="seguridad-confirmar"
        etiqueta="Confirmar nueva contraseña"
        type="password"
        value={confirmar}
        onChange={(evento) => setConfirmar(evento.target.value)}
        autoComplete="new-password"
        requerido
      />

      {error ? (
        <div ref={aviso} tabIndex={-1}>
          <Aviso tono="peligro" titulo="No pudimos cambiar la contraseña">
            {error}
          </Aviso>
        </div>
      ) : null}

      {listo ? (
        <Aviso tono="exito" titulo="Contraseña actualizada">
          Vuelve a iniciar sesión con tu nueva contraseña.
        </Aviso>
      ) : null}

      <div className="formulario__acciones">
        <Boton type="submit" cargando={enviando}>
          Cambiar contraseña
        </Boton>
      </div>
    </form>
  );
}
