"use client";

import { useState, type FormEvent } from "react";

import {
  Aviso,
  Boton,
  CampoArea,
  CampoSelector,
  Dialogo,
  EstadoVacio,
} from "@/components/ui";
import { apiCliente } from "@/lib/api/cliente";
import { mensajeDeError } from "@/lib/api/errores";
import type {
  MemoriaAsistente as Memoria,
  Paciente,
  PaginaMemoria,
} from "@/lib/api/tipos";

const FECHA = new Intl.DateTimeFormat("es-MX", {
  dateStyle: "medium",
  timeStyle: "short",
});

export function MemoriaAsistente({
  iniciales,
  pacientes,
}: {
  iniciales: PaginaMemoria;
  pacientes: Paciente[];
}) {
  const [items, setItems] = useState(iniciales.items);
  const [pacienteId, setPacienteId] = useState("");
  const [contenido, setContenido] = useState("");
  const [creando, setCreando] = useState(false);
  const [editandoId, setEditandoId] = useState<string | null>(null);
  const [edicion, setEdicion] = useState("");
  const [guardando, setGuardando] = useState(false);
  const [eliminando, setEliminando] = useState<Memoria | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);

  const nombres = new Map(
    pacientes.map((paciente) => [
      paciente.id,
      `${paciente.nombre} ${paciente.apellidos}`,
    ]),
  );

  async function crear(evento: FormEvent<HTMLFormElement>): Promise<void> {
    evento.preventDefault();
    if (creando || !contenido.trim()) return;
    setCreando(true);
    setError(null);
    setAviso(null);
    try {
      const creada = await apiCliente<Memoria>(
        "/api/v1/asistente/memoria" as never,
        {
          method: "POST",
          body: JSON.stringify({
            paciente_id: pacienteId || null,
            contenido: contenido.trim(),
          }),
        },
      );
      setItems((previos) => [creada, ...previos]);
      setContenido("");
      setAviso("Nota agregada a la memoria revisable.");
    } catch (fallo) {
      setError(mensajeDeError(fallo));
    } finally {
      setCreando(false);
    }
  }

  async function guardarEdicion(
    evento: FormEvent<HTMLFormElement>,
    item: Memoria,
  ): Promise<void> {
    evento.preventDefault();
    if (guardando || !edicion.trim()) return;
    setGuardando(true);
    setError(null);
    try {
      const actualizada = await apiCliente<Memoria>(
        `/api/v1/asistente/memoria/${item.id}` as never,
        {
          method: "PUT",
          body: JSON.stringify({ contenido: edicion.trim() }),
        },
      );
      setItems((previos) =>
        previos.map((nota) => (nota.id === actualizada.id ? actualizada : nota)),
      );
      setEditandoId(null);
      setEdicion("");
      setAviso("Nota actualizada.");
    } catch (fallo) {
      setError(mensajeDeError(fallo));
    } finally {
      setGuardando(false);
    }
  }

  async function eliminar(): Promise<void> {
    if (!eliminando) return;
    setGuardando(true);
    setError(null);
    try {
      await apiCliente<void>(
        `/api/v1/asistente/memoria/${eliminando.id}` as never,
        { method: "DELETE" },
      );
      setItems((previos) => previos.filter((nota) => nota.id !== eliminando.id));
      setEliminando(null);
      setAviso("Nota eliminada.");
    } catch (fallo) {
      setError(mensajeDeError(fallo));
    } finally {
      setGuardando(false);
    }
  }

  return (
    <>
      <Aviso tono="info" titulo="Tú controlas la memoria">
        Estas notas se incluyen en el contexto del asistente. Los nombres,
        correos y teléfonos del paciente se sustituyen por marcadores antes de
        guardarlos o enviarlos al proveedor.
      </Aviso>

      {error ? (
        <Aviso tono="peligro" titulo="No se pudo completar la acción">
          {error}
        </Aviso>
      ) : null}
      {aviso ? (
        <Aviso tono="exito" titulo="Memoria actualizada">
          {aviso}
        </Aviso>
      ) : null}

      <div className="asistente-layout asistente-layout--memoria">
        <section className="panel" aria-labelledby="memoria-nueva">
          <div className="panel__cabecera">
            <h2 className="t-h2" id="memoria-nueva">
              Nueva nota
            </h2>
          </div>
          <div className="panel__cuerpo">
            <form className="formulario" onSubmit={crear}>
              <CampoSelector
                id="memoria-paciente"
                etiqueta="Paciente"
                ayuda="Opcional. Usa notas generales para preferencias del consultorio."
                marcador="Sin paciente"
                value={pacienteId}
                onChange={(evento) => setPacienteId(evento.target.value)}
                opciones={pacientes.map((paciente) => ({
                  valor: paciente.id,
                  etiqueta: `${paciente.nombre} ${paciente.apellidos}`,
                }))}
              />
              <CampoArea
                id="memoria-contenido"
                etiqueta="Nota"
                value={contenido}
                onChange={(evento) => setContenido(evento.target.value)}
                rows={4}
                maxLength={4000}
                requerido
                ayuda="Ej. Prefiere desayunos salados y no consume lácteos."
              />
              <Boton type="submit" cargando={creando}>
                Agregar nota
              </Boton>
            </form>
          </div>
        </section>

        <section className="panel" aria-labelledby="memoria-lista">
          <div className="panel__cabecera">
            <h2 className="t-h2" id="memoria-lista">
              Notas guardadas
            </h2>
            <p className="t-pequeno">{items.length} notas visibles</p>
          </div>
          <div className="panel__cuerpo">
            {items.length === 0 ? (
              <EstadoVacio
                titulo="Sin notas"
                descripcion="Agrega preferencias o contexto útil para las siguientes conversaciones."
              />
            ) : (
              <ul className="asistente-memoria">
                {items.map((item) => (
                  <li className="asistente-memoria__item" key={item.id}>
                    <div className="asistente-memoria__cabecera">
                      <p className="t-pequeno">
                        {item.paciente_id
                          ? nombres.get(item.paciente_id) ?? "Paciente"
                          : "General"}{" "}
                        · {FECHA.format(new Date(item.actualizado_en))}
                      </p>
                    </div>
                    {editandoId === item.id ? (
                      <form
                        className="formulario"
                        onSubmit={(evento) => void guardarEdicion(evento, item)}
                      >
                        <CampoArea
                          id={`memoria-edicion-${item.id}`}
                          etiqueta="Editar nota"
                          value={edicion}
                          onChange={(evento) => setEdicion(evento.target.value)}
                          rows={3}
                          maxLength={4000}
                          requerido
                        />
                        <div className="formulario__acciones">
                          <Boton type="submit" cargando={guardando}>
                            Guardar
                          </Boton>
                          <Boton
                            variante="terciario"
                            onClick={() => {
                              setEditandoId(null);
                              setEdicion("");
                            }}
                          >
                            Cancelar
                          </Boton>
                        </div>
                      </form>
                    ) : (
                      <>
                        <p>{item.contenido}</p>
                        <div className="formulario__acciones">
                          <Boton
                            variante="secundario"
                            tamano="pequeno"
                            onClick={() => {
                              setEditandoId(item.id);
                              setEdicion(item.contenido);
                              setAviso(null);
                            }}
                          >
                            Editar
                          </Boton>
                          <Boton
                            variante="peligro"
                            tamano="pequeno"
                            onClick={() => setEliminando(item)}
                          >
                            Eliminar
                          </Boton>
                        </div>
                      </>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </div>
        </section>
      </div>

      <Dialogo
        abierto={eliminando !== null}
        onCerrar={() => {
          if (!guardando) setEliminando(null);
        }}
        titulo="Eliminar nota"
        descripcion="Esta nota dejará de usarse en el contexto del asistente."
      >
        <p>{eliminando?.contenido}</p>
        <div className="formulario__acciones">
          <Boton
            variante="peligro"
            cargando={guardando}
            onClick={() => void eliminar()}
          >
            Confirmar eliminación
          </Boton>
          <Boton
            variante="terciario"
            onClick={() => {
              if (!guardando) setEliminando(null);
            }}
          >
            Cancelar
          </Boton>
        </div>
      </Dialogo>
    </>
  );
}
