"use client";

import { useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";

import { Aviso, Boton, Campo } from "@/components/ui";
import { apiCliente } from "@/lib/api/cliente";
import { mensajeDeError } from "@/lib/api/errores";
import type { Paciente } from "@/lib/api/tipos";

export function FormularioMisDatos({ paciente }: { paciente: Paciente }) {
  const router = useRouter();
  const aviso = useRef<HTMLDivElement>(null);
  const [nombre, setNombre] = useState(paciente.nombre);
  const [apellidos, setApellidos] = useState(paciente.apellidos);
  const [nacimiento, setNacimiento] = useState(paciente.fecha_nacimiento ?? "");
  const [sexo, setSexo] = useState(paciente.sexo ?? "");
  const [telefono, setTelefono] = useState(paciente.telefono ?? "");
  const [error, setError] = useState<string | null>(null);
  const [exito, setExito] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  async function enviar(evento: FormEvent<HTMLFormElement>): Promise<void> {
    evento.preventDefault();
    if (enviando) return;
    setEnviando(true);
    setError(null);
    setExito(null);
    try {
      await apiCliente<Paciente>("/api/v1/pacientes/me", {
        method: "PATCH",
        body: JSON.stringify({
          nombre,
          apellidos,
          fecha_nacimiento: nacimiento || null,
          sexo: sexo || null,
          telefono: telefono || null,
        }),
      });
      setExito("Tus datos se guardaron.");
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
      <Campo id="mis-datos-nombre" etiqueta="Nombre" value={nombre} onChange={(e) => setNombre(e.target.value)} autoComplete="given-name" requerido />
      <Campo id="mis-datos-apellidos" etiqueta="Apellidos" value={apellidos} onChange={(e) => setApellidos(e.target.value)} autoComplete="family-name" requerido />
      <Campo id="mis-datos-nacimiento" etiqueta="Fecha de nacimiento" type="date" value={nacimiento} onChange={(e) => setNacimiento(e.target.value)} />
      <label className="campo">
        <span className="campo__etiqueta">Sexo</span>
        <select className="selector" value={sexo} onChange={(e) => setSexo(e.target.value)}>
          <option value="">Sin especificar</option>
          <option value="femenino">Femenino</option>
          <option value="masculino">Masculino</option>
          <option value="otro">Otro</option>
        </select>
      </label>
      <Campo id="mis-datos-telefono" etiqueta="Teléfono" type="tel" value={telefono} onChange={(e) => setTelefono(e.target.value)} autoComplete="tel" />
      <Campo id="mis-datos-correo" etiqueta="Correo" type="email" value={paciente.correo} readOnly ayuda="El correo se gestiona por separado." />
      {error ? <div ref={aviso} tabIndex={-1}><Aviso tono="peligro" titulo="No pudimos guardar">{error}</Aviso></div> : null}
      {exito ? <Aviso tono="exito" titulo="Datos actualizados">{exito}</Aviso> : null}
      <div className="formulario__acciones"><Boton type="submit" cargando={enviando}>Guardar datos</Boton></div>
    </form>
  );
}
