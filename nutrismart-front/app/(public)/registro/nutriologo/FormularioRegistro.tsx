"use client";

import { useRef, useState, type FormEvent } from "react";
import Link from "next/link";

import { Aviso, Boton, Campo } from "@/components/ui";
import { apiCliente } from "@/lib/api/cliente";
import { mensajeDeError } from "@/lib/api/errores";
import type {
  MensajeRegistroRespuesta,
  RegistroNutriologoRequest,
} from "@/lib/api/tipos";

type Campos = RegistroNutriologoRequest & { confirmar: string };

const inicial: Campos = {
  correo: "",
  contrasena: "",
  nombre: "",
  apellidos: "",
  cedula_profesional: "",
  telefono: "",
  confirmar: "",
};

export function FormularioRegistro() {
  const aviso = useRef<HTMLDivElement>(null);
  const [campos, setCampos] = useState<Campos>(inicial);
  const [error, setError] = useState<string | null>(null);
  const [mensaje, setMensaje] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  function cambiar(campo: keyof Campos, valor: string): void {
    setCampos((actual) => ({ ...actual, [campo]: valor }));
  }

  async function enviar(evento: FormEvent<HTMLFormElement>): Promise<void> {
    evento.preventDefault();
    if (enviando) return;

    if (campos.contrasena !== campos.confirmar) {
      setError("Las contraseñas no coinciden.");
      aviso.current?.focus();
      return;
    }

    setEnviando(true);
    setError(null);
    try {
      const respuesta = await apiCliente<MensajeRegistroRespuesta>(
        "/api/v1/auth/registro/nutriologo",
        {
          method: "POST",
          body: JSON.stringify({
            correo: campos.correo,
            contrasena: campos.contrasena,
            nombre: campos.nombre,
            apellidos: campos.apellidos,
            cedula_profesional: campos.cedula_profesional || null,
            telefono: campos.telefono || null,
          }),
        },
      );
      setMensaje(respuesta.mensaje);
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
    } finally {
      setEnviando(false);
    }
  }

  if (mensaje) {
    return (
      <div className="acceso__formulario">
        <div ref={aviso} tabIndex={-1}>
          <Aviso tono="exito" titulo="Solicitud recibida">
            {mensaje} Si tu solicitud puede procesarse, revisaremos la
            información y podrás entrar cuando la cuenta sea aprobada.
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
        id="registro-nombre"
        etiqueta="Nombre"
        value={campos.nombre}
        onChange={(evento) => cambiar("nombre", evento.target.value)}
        autoComplete="given-name"
        requerido
      />
      <Campo
        id="registro-apellidos"
        etiqueta="Apellidos"
        value={campos.apellidos}
        onChange={(evento) => cambiar("apellidos", evento.target.value)}
        autoComplete="family-name"
        requerido
      />
      <Campo
        id="registro-correo"
        etiqueta="Correo electrónico"
        type="email"
        value={campos.correo}
        onChange={(evento) => cambiar("correo", evento.target.value)}
        autoComplete="email"
        inputMode="email"
        autoCapitalize="none"
        spellCheck={false}
        requerido
      />
      <Campo
        id="registro-telefono"
        etiqueta="Teléfono"
        type="tel"
        value={campos.telefono ?? ""}
        onChange={(evento) => cambiar("telefono", evento.target.value)}
        autoComplete="tel"
        inputMode="tel"
        ayuda="Opcional. Se usa para contactarte sobre tu solicitud."
      />
      <Campo
        id="registro-cedula"
        etiqueta="Cédula profesional"
        value={campos.cedula_profesional ?? ""}
        onChange={(evento) =>
          cambiar("cedula_profesional", evento.target.value)
        }
        ayuda="Opcional en el registro. Si la agregas, administración la revisará."
      />
      <Campo
        id="registro-contrasena"
        etiqueta="Contraseña"
        type="password"
        value={campos.contrasena}
        onChange={(evento) => cambiar("contrasena", evento.target.value)}
        autoComplete="new-password"
        ayuda="Mínimo 8 caracteres, con al menos una letra y un número."
        requerido
      />
      <Campo
        id="registro-confirmar"
        etiqueta="Confirmar contraseña"
        type="password"
        value={campos.confirmar}
        onChange={(evento) => cambiar("confirmar", evento.target.value)}
        autoComplete="new-password"
        requerido
      />

      {error ? (
        <div ref={aviso} tabIndex={-1}>
          <Aviso tono="peligro" titulo="No pudimos enviar la solicitud">
            {error}
          </Aviso>
        </div>
      ) : null}

      <Boton type="submit" anchoCompleto cargando={enviando}>
        Enviar solicitud
      </Boton>
      <p className="acceso__pie">
        ¿Ya tienes cuenta? <Link href="/login">Inicia sesión</Link>.
      </p>
    </form>
  );
}
