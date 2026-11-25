"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";

import { Aviso, Boton, Campo, CampoArea, CampoSelector, EstadoVacio } from "@/components/ui";
import { apiCliente } from "@/lib/api/cliente";
import { mensajeDeError } from "@/lib/api/errores";
import { formatearNumero } from "@/lib/formato";
import type {
  Conversacion,
  ConversacionResumen,
  EnvioMensaje,
  Paciente,
  PaginaConversaciones,
  Propuesta,
} from "@/lib/api/tipos";

const FECHA = new Intl.DateTimeFormat("es-MX", {
  dateStyle: "medium",
  timeStyle: "short",
});

function resumen(conversacion: Conversacion): ConversacionResumen {
  const ultimo = conversacion.mensajes.at(-1);
  return {
    id: conversacion.id,
    titulo: conversacion.titulo,
    paciente_id: conversacion.paciente_id,
    mensajes_count: conversacion.mensajes.length,
    ultimo_mensaje: ultimo?.contenido.slice(0, 160) ?? null,
    creado_en: conversacion.creado_en,
    actualizado_en: conversacion.actualizado_en,
  };
}

const ESTADO_PROPUESTA = {
  pendiente: "Pendiente de revisión",
  procesando: "Procesando",
  aceptada: "Aceptada",
  rechazada: "Rechazada",
} as const;

const TONO_PROPUESTA = {
  pendiente: "advertencia",
  procesando: "info",
  aceptada: "exito",
  rechazada: "peligro",
} as const;

export function AsistenteChat({
  iniciales,
  pacientes,
}: {
  iniciales: PaginaConversaciones;
  pacientes: Paciente[];
}) {
  const [conversaciones, setConversaciones] = useState(iniciales.items);
  const [activa, setActiva] = useState<Conversacion | null>(null);
  const [propuesta, setPropuesta] = useState<Propuesta | null>(null);
  const [pacienteId, setPacienteId] = useState("");
  const [titulo, setTitulo] = useState("");
  const [mensaje, setMensaje] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [cargando, setCargando] = useState(false);
  const [enviando, setEnviando] = useState(false);
  const [creando, setCreando] = useState(false);
  const fin = useRef<HTMLDivElement>(null);

  useEffect(() => {
    fin.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [activa?.mensajes.length, enviando]);

  async function abrir(conversacionId: string): Promise<void> {
    setCargando(true);
    setError(null);
    setPropuesta(null);
    try {
      const conversacion = await apiCliente<Conversacion>(
        `/api/v1/asistente/conversaciones/${conversacionId}` as never,
      );
      setActiva(conversacion);
      setConversaciones((previas) => [
        resumen(conversacion),
        ...previas.filter((item) => item.id !== conversacion.id),
      ]);
      const ultimaPropuesta = conversacion.mensajes.at(-1)?.propuesta_id;
      if (ultimaPropuesta) {
        const detalle = await apiCliente<Propuesta>(
          `/api/v1/asistente/propuestas/${ultimaPropuesta}` as never,
        );
        setPropuesta(detalle);
      }
    } catch (fallo) {
      setError(mensajeDeError(fallo));
    } finally {
      setCargando(false);
    }
  }

  async function crear(evento: FormEvent<HTMLFormElement>): Promise<void> {
    evento.preventDefault();
    if (creando) return;
    setCreando(true);
    setError(null);
    try {
      const conversacion = await apiCliente<Conversacion>(
        "/api/v1/asistente/conversaciones" as never,
        {
          method: "POST",
          body: JSON.stringify({
            paciente_id: pacienteId || null,
            titulo: titulo.trim() || null,
          }),
        },
      );
      setActiva(conversacion);
      setPropuesta(null);
      setConversaciones((previas) => [resumen(conversacion), ...previas]);
      setTitulo("");
    } catch (fallo) {
      setError(mensajeDeError(fallo));
    } finally {
      setCreando(false);
    }
  }

  async function enviar(evento: FormEvent<HTMLFormElement>): Promise<void> {
    evento.preventDefault();
    if (!activa || enviando || !mensaje.trim()) return;
    setEnviando(true);
    setError(null);
    try {
      const resultado = await apiCliente<EnvioMensaje>(
        `/api/v1/asistente/conversaciones/${activa.id}/mensajes` as never,
        {
          method: "POST",
          body: JSON.stringify({ contenido: mensaje.trim() }),
        },
      );
      setActiva(resultado.conversacion);
      setConversaciones((previas) => [
        resumen(resultado.conversacion),
        ...previas.filter((item) => item.id !== resultado.conversacion.id),
      ]);
      setPropuesta(resultado.propuesta);
      setMensaje("");
    } catch (fallo) {
      setError(mensajeDeError(fallo));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div className="asistente-layout">
      <aside className="panel asistente-lateral" aria-label="Conversaciones">
        <div className="panel__cabecera">
          <h2 className="t-h2">Conversaciones</h2>
          <p className="t-pequeno">
            El asistente solo propone; ninguna propuesta se aplica sin tu
            decisión.
          </p>
        </div>
        <div className="panel__cuerpo">
          <form className="formulario" onSubmit={crear}>
            <CampoSelector
              id="asistente-paciente"
              etiqueta="Paciente de la conversación"
              ayuda="Opcional. Si lo eliges, el contexto clínico se envía anonimizado."
              marcador="Sin paciente"
              value={pacienteId}
              onChange={(evento) => setPacienteId(evento.target.value)}
              opciones={pacientes.map((paciente) => ({
                valor: paciente.id,
                etiqueta: `${paciente.nombre} ${paciente.apellidos}`,
              }))}
            />
            <Campo
              id="asistente-titulo"
              etiqueta="Título"
              maxLength={160}
              value={titulo}
              onChange={(evento) => setTitulo(evento.target.value)}
              placeholder="Ej. Menú para diabetes"
            />
            <Boton type="submit" variante="secundario" cargando={creando}>
              Nueva conversación
            </Boton>
          </form>

          {conversaciones.length === 0 ? (
            <p className="t-pequeno">Aún no hay conversaciones.</p>
          ) : (
            <ul className="lista-solicitudes">
              {conversaciones.map((conversacion) => (
                <li key={conversacion.id}>
                  <button
                    className={
                      activa?.id === conversacion.id
                        ? "boton boton--terciario boton--pequeno"
                        : "boton boton--secundario boton--pequeno"
                    }
                    type="button"
                    onClick={() => void abrir(conversacion.id)}
                  >
                    {conversacion.titulo}
                  </button>
                  <span className="t-pequeno">
                    {FECHA.format(new Date(conversacion.actualizado_en))}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </aside>

      <section className="panel asistente-principal" aria-label="Chat del asistente">
        <div className="panel__cabecera">
          <div>
            <h2 className="t-h2">{activa?.titulo ?? "Chat"}</h2>
            <p className="t-pequeno">
              {activa?.paciente_id
                ? "Contexto clínico anonimizado del paciente seleccionado."
                : "Conversación general sin datos clínicos de un paciente."}
            </p>
          </div>
          <Link
            className="boton boton--secundario boton--pequeno"
            href="/nutriologo/asistente/propuestas"
          >
            Revisar propuestas
          </Link>
        </div>

        <div className="panel__cuerpo">
          {error ? (
            <Aviso tono="peligro" titulo="No se pudo completar la acción">
              {error}
            </Aviso>
          ) : null}

          {!activa ? (
            <EstadoVacio
              titulo="Selecciona o crea una conversación"
              descripcion="Puedes pedir ideas de menús, ajustes o explicaciones. Las propuestas de menú quedan pendientes de tu aceptación."
            />
          ) : (
            <>
              <ol className="asistente-hilo" aria-live="polite">
                {activa.mensajes.length === 0 ? (
                  <li className="asistente-mensaje asistente-mensaje--asistente">
                    <p>
                      Describe el objetivo, el paciente y las preferencias. No
                      se aplicará ningún cambio automáticamente.
                    </p>
                  </li>
                ) : null}
                {activa.mensajes.map((item) => (
                  <li
                    className={`asistente-mensaje asistente-mensaje--${item.rol}`}
                    key={item.id}
                  >
                    <p className="t-micro">
                      {item.rol === "usuario" ? "Tú" : "Asistente"} ·{" "}
                      {FECHA.format(new Date(item.creado_en))}
                    </p>
                    <p>{item.contenido}</p>
                  </li>
                ))}
              </ol>
              <div ref={fin} />

              {propuesta ? (
                <Aviso
                  tono={TONO_PROPUESTA[propuesta.estado]}
                  titulo={`Propuesta: ${ESTADO_PROPUESTA[propuesta.estado]}`}
                >
                  <p>{propuesta.resumen}</p>
                  <p className="t-pequeno">
                    {propuesta.menu.nombre}
                    {typeof propuesta.totales?.energia_kcal === "number"
                      ? ` · ${formatearNumero(propuesta.totales.energia_kcal)} kcal`
                      : ""}
                  </p>
                  <div className="formulario__acciones">
                    <Link
                      className="boton boton--pequeno"
                      href={`/nutriologo/asistente/propuestas?propuesta=${propuesta.id}`}
                    >
                      Revisar y decidir
                    </Link>
                    {propuesta.menu_id ? (
                      <Link
                        className="boton boton--secundario boton--pequeno"
                        href={`/nutriologo/menus/${propuesta.menu_id}`}
                      >
                        Abrir menú creado
                      </Link>
                    ) : null}
                  </div>
                </Aviso>
              ) : null}

              <form className="formulario" onSubmit={enviar}>
                <CampoArea
                  id="asistente-mensaje"
                  etiqueta="Mensaje"
                  value={mensaje}
                  onChange={(evento) => setMensaje(evento.target.value)}
                  rows={4}
                  maxLength={8000}
                  requerido
                  ayuda="No escribas datos identificables si puedes evitarlo; el sistema los anonimiza antes de enviarlos."
                />
                <div className="formulario__acciones">
                  <Boton type="submit" cargando={enviando}>
                    Enviar mensaje
                  </Boton>
                  <span className="t-pequeno">{mensaje.length}/8000</span>
                </div>
              </form>
              {cargando ? <p className="t-pequeno">Cargando conversación…</p> : null}
            </>
          )}
        </div>
      </section>
    </div>
  );
}
