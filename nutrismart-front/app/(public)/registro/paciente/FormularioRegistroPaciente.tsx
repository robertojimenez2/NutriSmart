"use client";

import { useRef, useState, type FormEvent } from "react";
import Link from "next/link";

import { Aviso, Boton, Campo } from "@/components/ui";
import { apiCliente } from "@/lib/api/cliente";
import { mensajeDeError } from "@/lib/api/errores";

export function FormularioRegistroPaciente({
  token,
  correo,
}: {
  token: string;
  correo: string;
}) {
  const aviso = useRef<HTMLDivElement>(null);
  const [nombre, setNombre] = useState("");
  const [apellidos, setApellidos] = useState("");
  const [fechaNacimiento, setFechaNacimiento] = useState("");
  const [sexo, setSexo] = useState("");
  const [telefono, setTelefono] = useState("");
  const [contrasena, setContrasena] = useState("");
  const [confirmar, setConfirmar] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [listo, setListo] = useState(false);
  const [enviando, setEnviando] = useState(false);

  async function enviar(evento: FormEvent<HTMLFormElement>): Promise<void> {
    evento.preventDefault();
    if (enviando) return;
    if (contrasena !== confirmar) {
      setError("Las contraseñas no coinciden.");
      aviso.current?.focus();
      return;
    }
    setEnviando(true);
    setError(null);
    try {
      await apiCliente("/api/v1/auth/registro/paciente", {
        method: "POST",
        body: JSON.stringify({
          token,
          contrasena,
          nombre,
          apellidos,
          fecha_nacimiento: fechaNacimiento || null,
          sexo: sexo || null,
          telefono: telefono || null,
        }),
      });
      setListo(true);
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
    } finally {
      setEnviando(false);
    }
  }

  if (listo) {
    return (
      <div className="acceso__formulario">
        <Aviso tono="exito" titulo="Cuenta creada">
          Tu cuenta para {correo} está lista. Inicia sesión para aceptar el
          vínculo con tu nutriólogo y el aviso de privacidad.
        </Aviso>
        <Link className="boton boton--ancho" href="/login">
          Iniciar sesión
        </Link>
      </div>
    );
  }

  return (
    <form className="acceso__formulario" onSubmit={enviar}>
      <Campo
        id="paciente-correo"
        etiqueta="Correo invitado"
        type="email"
        value={correo}
        readOnly
        ayuda="La invitación está ligada a este correo."
      />
      <Campo
        id="paciente-nombre"
        etiqueta="Nombre"
        value={nombre}
        onChange={(evento) => setNombre(evento.target.value)}
        autoComplete="given-name"
        requerido
      />
      <Campo
        id="paciente-apellidos"
        etiqueta="Apellidos"
        value={apellidos}
        onChange={(evento) => setApellidos(evento.target.value)}
        autoComplete="family-name"
        requerido
      />
      <Campo
        id="paciente-nacimiento"
        etiqueta="Fecha de nacimiento"
        type="date"
        value={fechaNacimiento}
        onChange={(evento) => setFechaNacimiento(evento.target.value)}
        ayuda="Necesaria para aceptar el vínculo clínico."
        requerido
      />
      <label className="campo">
        <span className="campo__etiqueta">Sexo</span>
        <select
          className="selector"
          value={sexo}
          onChange={(evento) => setSexo(evento.target.value)}
        >
          <option value="">Sin especificar</option>
          <option value="femenino">Femenino</option>
          <option value="masculino">Masculino</option>
          <option value="otro">Otro</option>
        </select>
      </label>
      <Campo
        id="paciente-telefono"
        etiqueta="Teléfono"
        type="tel"
        value={telefono}
        onChange={(evento) => setTelefono(evento.target.value)}
        autoComplete="tel"
      />
      <Campo
        id="paciente-contrasena"
        etiqueta="Contraseña"
        type="password"
        value={contrasena}
        onChange={(evento) => setContrasena(evento.target.value)}
        autoComplete="new-password"
        ayuda="Mínimo 8 caracteres, con al menos una letra y un número."
        requerido
      />
      <Campo
        id="paciente-confirmar"
        etiqueta="Confirmar contraseña"
        type="password"
        value={confirmar}
        onChange={(evento) => setConfirmar(evento.target.value)}
        autoComplete="new-password"
        requerido
      />
      {error ? (
        <div ref={aviso} tabIndex={-1}>
          <Aviso tono="peligro" titulo="No pudimos crear la cuenta">
            {error}
          </Aviso>
        </div>
      ) : null}
      <Boton type="submit" anchoCompleto cargando={enviando}>
        Crear cuenta
      </Boton>
    </form>
  );
}
