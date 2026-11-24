"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";

import { Aviso, Boton, Campo } from "@/components/ui";
import { iniciarSesion } from "@/lib/api/auth";
import { ErrorApi, mensajeDeError } from "@/lib/api/errores";
import { destinoSeguro } from "@/lib/auth/constantes";

export function FormularioLogin() {
  const router = useRouter();
  const parametros = useSearchParams();
  const redirigir = destinoSeguro(parametros.get("redirigir"));
  const sesionExpirada = parametros.get("motivo") === "sesion-expirada";
  const aviso = useRef<HTMLDivElement>(null);
  const [correo, setCorreo] = useState("");
  const [contrasena, setContrasena] = useState("");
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

  useEffect(() => {
    if (error) aviso.current?.focus();
  }, [error]);

  async function enviar(evento: FormEvent<HTMLFormElement>): Promise<void> {
    evento.preventDefault();
    if (enviando || espera > 0) return;

    setEnviando(true);
    setError(null);
    try {
      const sesion = await iniciarSesion({ correo, contrasena });
      router.replace(redirigir === "/" ? sesion.destino : redirigir);
      router.refresh();
    } catch (fallo) {
      if (fallo instanceof ErrorApi && fallo.estado === 429) {
        setError(null);
        setEspera(fallo.reintentarEn ?? 60);
      } else {
        setError(mensajeDeError(fallo));
      }
      setEnviando(false);
    }
  }

  return (
    <form className="acceso__formulario" onSubmit={enviar}>
      {sesionExpirada ? (
        <Aviso tono="info" titulo="Sesión finalizada">
          Tu sesión terminó después de cuatro horas. Inicia sesión para continuar.
        </Aviso>
      ) : null}
      <Campo
        id="login-correo"
        etiqueta="Correo electrónico"
        type="email"
        value={correo}
        onChange={(evento) => setCorreo(evento.target.value)}
        autoComplete="email"
        inputMode="email"
        autoCapitalize="none"
        spellCheck={false}
        placeholder="nombre@correo.mx"
        requerido
      />
      <Campo
        id="login-contrasena"
        etiqueta="Contraseña"
        type="password"
        value={contrasena}
        onChange={(evento) => setContrasena(evento.target.value)}
        autoComplete="current-password"
        requerido
      />

      {error ? (
        <div ref={aviso} tabIndex={-1}>
          <Aviso tono="peligro" titulo="No pudimos iniciar sesión">
            {error}
          </Aviso>
        </div>
      ) : null}

      {espera > 0 ? (
        <Aviso tono="advertencia" titulo="Demasiados intentos">
          Podrás intentarlo de nuevo en {espera} {espera === 1 ? "segundo" : "segundos"}.
        </Aviso>
      ) : null}

      <Boton
        type="submit"
        anchoCompleto
        cargando={enviando}
        disabled={espera > 0}
      >
        {espera > 0 ? `Espera ${espera} s` : "Entrar"}
      </Boton>

      <p className="acceso__pie">
        <Link href="/recuperar-contrasena">¿Olvidaste tu contraseña?</Link>
      </p>
      <p className="acceso__pie">
        ¿Aún no tienes cuenta?{" "}
        <Link href="/registro/nutriologo">Regístrate como nutriólogo</Link> o{" "}
        <Link href="/registro/paciente">canjea tu invitación</Link>.
      </p>
    </form>
  );
}
