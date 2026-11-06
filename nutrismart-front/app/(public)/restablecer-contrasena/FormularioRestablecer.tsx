"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";

import { Aviso, Boton, Campo } from "@/components/ui";
import { apiCliente } from "@/lib/api/cliente";
import { ErrorApi, mensajeDeError } from "@/lib/api/errores";

export function FormularioRestablecer() {
  const router = useRouter();
  const parametros = useSearchParams();
  const aviso = useRef<HTMLDivElement>(null);
  const [token] = useState(() => parametros.get("token"));
  const [contrasena, setContrasena] = useState("");
  const [confirmar, setConfirmar] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [listo, setListo] = useState(false);
  const [espera, setEspera] = useState(0);
  const [enviando, setEnviando] = useState(false);

  useEffect(() => {
    if (parametros.get("token")) {
      router.replace("/restablecer-contrasena");
    }
  }, [parametros, router]);

  useEffect(() => {
    if (espera <= 0) return;
    const temporizador = window.setInterval(() => {
      setEspera((segundos) => Math.max(0, segundos - 1));
    }, 1000);
    return () => window.clearInterval(temporizador);
  }, [espera]);

  async function enviar(evento: FormEvent<HTMLFormElement>): Promise<void> {
    evento.preventDefault();
    if (enviando || espera > 0 || !token) return;

    if (contrasena !== confirmar) {
      setError("Las contraseñas no coinciden.");
      aviso.current?.focus();
      return;
    }

    setEnviando(true);
    setError(null);
    try {
      await apiCliente("/api/v1/auth/restablecer-contrasena", {
        method: "POST",
        body: JSON.stringify({ token, nueva_contrasena: contrasena }),
      });
      setListo(true);
    } catch (fallo) {
      if (fallo instanceof ErrorApi && fallo.estado === 429) {
        setEspera(fallo.reintentarEn ?? 60);
      } else {
        setError(
          fallo instanceof ErrorApi && fallo.estado === 422
            ? "El enlace no es válido, ya se usó o expiró. Solicita uno nuevo."
            : mensajeDeError(fallo),
        );
      }
      aviso.current?.focus();
    } finally {
      setEnviando(false);
    }
  }

  if (!token) {
    return (
      <div className="acceso__formulario">
        <Aviso tono="peligro" titulo="Enlace incompleto">
          Este enlace no incluye un token válido. Solicita uno nuevo desde la
          pantalla de recuperación.
        </Aviso>
        <Link
          className="boton boton--secundario boton--ancho"
          href="/recuperar-contrasena"
        >
          Solicitar otro enlace
        </Link>
      </div>
    );
  }

  if (listo) {
    return (
      <div className="acceso__formulario">
        <div ref={aviso} tabIndex={-1}>
          <Aviso tono="exito" titulo="Contraseña actualizada">
            Ya puedes iniciar sesión con tu nueva contraseña. Cerramos las
            sesiones anteriores por seguridad.
          </Aviso>
        </div>
        <Link className="boton boton--ancho" href="/login">
          Iniciar sesión
        </Link>
      </div>
    );
  }

  return (
    <form className="acceso__formulario" onSubmit={enviar}>
      <Campo
        id="restablecer-contrasena"
        etiqueta="Nueva contraseña"
        type="password"
        value={contrasena}
        onChange={(evento) => setContrasena(evento.target.value)}
        autoComplete="new-password"
        ayuda="Mínimo 8 caracteres, con al menos una letra y un número."
        requerido
      />
      <Campo
        id="restablecer-confirmar"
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
        {espera > 0 ? `Espera ${espera} s` : "Guardar nueva contraseña"}
      </Boton>
    </form>
  );
}
