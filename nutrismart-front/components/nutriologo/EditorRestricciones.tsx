"use client";

import { useId, useRef, useState } from "react";
import { useRouter } from "next/navigation";

import {
  Aviso,
  Boton,
  Campo,
  CampoArea,
  CampoSelector,
  Casilla,
  Dialogo,
} from "@/components/ui";
import { apiCliente } from "@/lib/api/cliente";
import { mensajeDeError } from "@/lib/api/errores";
import type {
  Nutrimento,
  RestriccionCrear,
  RestriccionPaciente,
} from "@/lib/api/tipos";
import { ETIQUETAS, UNIDADES } from "@/lib/nutrientes";

const NUTRIMENTOS = Object.keys(ETIQUETAS) as Nutrimento[];

type Formulario = {
  nutrimento: Nutrimento | "";
  minimo: string;
  maximo: string;
  estricta: boolean;
  nota: string;
};

const VACIO: Formulario = {
  nutrimento: "",
  minimo: "",
  maximo: "",
  estricta: false,
  nota: "",
};

function numero(valor: string): number | null {
  const limpio = valor.trim();
  return limpio === "" ? null : Number(limpio);
}

function formatearLimite(
  valor: number | null,
  nutrimento: Nutrimento,
): string {
  if (valor === null) return "Sin límite";
  const texto = new Intl.NumberFormat("es-MX", {
    maximumFractionDigits: 2,
  }).format(valor);
  const unidad = UNIDADES[nutrimento];
  return unidad ? `${texto} ${unidad}` : texto;
}

function ordenar(restricciones: RestriccionPaciente[]): RestriccionPaciente[] {
  return [...restricciones].sort((a, b) =>
    ETIQUETAS[a.nutrimento].localeCompare(ETIQUETAS[b.nutrimento], "es"),
  );
}

export function EditorRestricciones({
  pacienteId,
  restriccionesIniciales,
}: {
  pacienteId: string;
  restriccionesIniciales: RestriccionPaciente[];
}) {
  const router = useRouter();
  const baseId = useId();
  const aviso = useRef<HTMLDivElement>(null);
  const [restricciones, setRestricciones] = useState(() =>
    ordenar(restriccionesIniciales),
  );
  const [formulario, setFormulario] = useState<Formulario>(VACIO);
  const [editando, setEditando] = useState<RestriccionPaciente | null>(null);
  const [porEliminar, setPorEliminar] = useState<RestriccionPaciente | null>(
    null,
  );
  const [dialogo, setDialogo] = useState(false);
  const [guardando, setGuardando] = useState(false);
  const [eliminando, setEliminando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [mensaje, setMensaje] = useState<string | null>(null);

  const unidad = formulario.nutrimento
    ? UNIDADES[formulario.nutrimento]
    : undefined;

  function abrirNueva(): void {
    setEditando(null);
    setFormulario(VACIO);
    setError(null);
    setDialogo(true);
  }

  function abrirEdicion(restriccion: RestriccionPaciente): void {
    setEditando(restriccion);
    setFormulario({
      nutrimento: restriccion.nutrimento,
      minimo: restriccion.minimo === null ? "" : String(restriccion.minimo),
      maximo: restriccion.maximo === null ? "" : String(restriccion.maximo),
      estricta: restriccion.estricta,
      nota: restriccion.nota ?? "",
    });
    setError(null);
    setDialogo(true);
  }

  function validar(): string | null {
    if (!formulario.nutrimento) return "Selecciona un nutrimento.";
    const minimo = numero(formulario.minimo);
    const maximo = numero(formulario.maximo);
    if (minimo === null && maximo === null) {
      return "Indica un mínimo, un máximo o ambos.";
    }
    if (
      (minimo !== null && (!Number.isFinite(minimo) || minimo < 0)) ||
      (maximo !== null && (!Number.isFinite(maximo) || maximo < 0))
    ) {
      return "Los límites deben ser números mayores o iguales que cero.";
    }
    if (minimo !== null && maximo !== null && minimo > maximo) {
      return "El mínimo no puede ser mayor que el máximo.";
    }
    return null;
  }

  async function guardar(): Promise<void> {
    if (guardando) return;
    const problema = validar();
    if (problema) {
      setError(problema);
      return;
    }
    setGuardando(true);
    setError(null);
    setMensaje(null);
    const cuerpo: RestriccionCrear = {
      nutrimento: formulario.nutrimento as Nutrimento,
      minimo: numero(formulario.minimo),
      maximo: numero(formulario.maximo),
      estricta: formulario.estricta,
      nota: formulario.nota.trim() || null,
    };
    try {
      if (editando) {
        const actualizada = await apiCliente<RestriccionPaciente>(
          `/api/v1/pacientes/${pacienteId}/restricciones/${editando.id}` as never,
          {
            method: "PATCH",
            body: JSON.stringify({
              minimo: cuerpo.minimo,
              maximo: cuerpo.maximo,
              estricta: cuerpo.estricta,
              nota: cuerpo.nota,
            }),
          },
        );
        setRestricciones((actual) =>
          ordenar(
            actual.map((restriccion) =>
              restriccion.id === actualizada.id ? actualizada : restriccion,
            ),
          ),
        );
        setMensaje("Restricción actualizada.");
      } else {
        const creada = await apiCliente<RestriccionPaciente>(
          `/api/v1/pacientes/${pacienteId}/restricciones` as never,
          {
            method: "POST",
            body: JSON.stringify(cuerpo),
          },
        );
        setRestricciones((actual) => ordenar([...actual, creada]));
        setMensaje("Restricción agregada.");
      }
      setDialogo(false);
      router.refresh();
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
    } finally {
      setGuardando(false);
    }
  }

  async function eliminar(): Promise<void> {
    if (!porEliminar || eliminando) return;
    setEliminando(true);
    setError(null);
    setMensaje(null);
    try {
      await apiCliente(
        `/api/v1/pacientes/${pacienteId}/restricciones/${porEliminar.id}` as never,
        { method: "DELETE" },
      );
      setRestricciones((actual) =>
        actual.filter((restriccion) => restriccion.id !== porEliminar.id),
      );
      setPorEliminar(null);
      setMensaje("Restricción eliminada.");
      router.refresh();
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
    } finally {
      setEliminando(false);
    }
  }

  return (
    <div className="formulario">
      <div className="formulario__acciones">
        <Boton onClick={abrirNueva}>Agregar restricción</Boton>
      </div>

      {error ? (
        <div ref={aviso} tabIndex={-1}>
          <Aviso tono="peligro" titulo="No pudimos guardar el cambio">
            {error}
          </Aviso>
        </div>
      ) : null}
      {mensaje ? (
        <Aviso tono="exito" titulo="Restricciones actualizadas">
          {mensaje}
        </Aviso>
      ) : null}

      {restricciones.length === 0 ? (
        <Aviso tono="info" titulo="Sin restricciones configuradas">
          Agrega los límites que definiste para este paciente. Sin restricciones,
          los menús no se bloquean.
        </Aviso>
      ) : (
        <div className="tabla-envoltura">
          <table className="tabla">
            <caption className="t-pequeno">
              Límites por nutrimento definidos para este paciente.
            </caption>
            <thead>
              <tr>
                <th scope="col">Nutrimento</th>
                <th scope="col">Mínimo</th>
                <th scope="col">Máximo</th>
                <th scope="col">Al asignar</th>
                <th scope="col">Nota</th>
                <th scope="col">Acciones</th>
              </tr>
            </thead>
            <tbody>
              {restricciones.map((restriccion) => (
                <tr key={restriccion.id}>
                  <th scope="row">{ETIQUETAS[restriccion.nutrimento]}</th>
                  <td>{formatearLimite(restriccion.minimo, restriccion.nutrimento)}</td>
                  <td>{formatearLimite(restriccion.maximo, restriccion.nutrimento)}</td>
                  <td>
                    {restriccion.estricta ? (
                      <span className="menu-chip menu-chip--advertencia">
                        Bloquea si no cumple
                      </span>
                    ) : (
                      <span className="menu-chip">Solo advierte</span>
                    )}
                  </td>
                  <td>{restriccion.nota ?? "Sin nota"}</td>
                  <td>
                    <div className="formulario__acciones">
                      <Boton
                        variante="secundario"
                        tamano="pequeno"
                        onClick={() => abrirEdicion(restriccion)}
                      >
                        Editar
                      </Boton>
                      <Boton
                        variante="peligro"
                        tamano="pequeno"
                        onClick={() => setPorEliminar(restriccion)}
                      >
                        Eliminar
                      </Boton>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <Dialogo
        abierto={dialogo}
        onCerrar={() => setDialogo(false)}
        titulo={editando ? "Editar restricción" : "Agregar restricción"}
        descripcion="Define únicamente los límites que tú indicaste para este paciente. El sistema no calcula metas clínicas."
        acciones={
          <>
            <Boton variante="secundario" onClick={() => setDialogo(false)}>
              Cancelar
            </Boton>
            <Boton cargando={guardando} onClick={() => void guardar()}>
              {editando ? "Guardar cambios" : "Agregar"}
            </Boton>
          </>
        }
      >
        <div className="formulario">
          {editando ? (
            <Campo
              id={`${baseId}-nutrimento`}
              etiqueta="Nutrimento"
              value={ETIQUETAS[editando.nutrimento]}
              disabled
            />
          ) : (
            <CampoSelector
              id={`${baseId}-nutrimento`}
              etiqueta="Nutrimento"
              marcador="Selecciona un nutrimento"
              value={formulario.nutrimento}
              onChange={(evento) =>
                setFormulario((actual) => ({
                  ...actual,
                  nutrimento: evento.target.value as Nutrimento | "",
                }))
              }
              opciones={NUTRIMENTOS.map((nutrimento) => ({
                valor: nutrimento,
                etiqueta: ETIQUETAS[nutrimento],
              }))}
              requerido
            />
          )}
          <div className="pagina__rejilla">
            <Campo
              id={`${baseId}-minimo`}
              etiqueta="Mínimo"
              type="number"
              inputMode="decimal"
              min="0"
              step="0.01"
              unidad={unidad}
              value={formulario.minimo}
              onChange={(evento) =>
                setFormulario((actual) => ({
                  ...actual,
                  minimo: evento.target.value,
                }))
              }
            />
            <Campo
              id={`${baseId}-maximo`}
              etiqueta="Máximo"
              type="number"
              inputMode="decimal"
              min="0"
              step="0.01"
              unidad={unidad}
              value={formulario.maximo}
              onChange={(evento) =>
                setFormulario((actual) => ({
                  ...actual,
                  maximo: evento.target.value,
                }))
              }
            />
          </div>
          <Casilla
            id={`${baseId}-estricta`}
            etiqueta="Restricción estricta"
            descripcion="Impide asignar el menú si se incumple o si falta el dato del nutrimento."
            checked={formulario.estricta}
            onChange={(evento) =>
              setFormulario((actual) => ({
                ...actual,
                estricta: evento.target.checked,
              }))
            }
          />
          <CampoArea
            id={`${baseId}-nota`}
            etiqueta="Nota"
            ayuda="Opcional. Puedes registrar el motivo o la indicación."
            maxLength={1000}
            value={formulario.nota}
            onChange={(evento) =>
              setFormulario((actual) => ({
                ...actual,
                nota: evento.target.value,
              }))
            }
          />
        </div>
      </Dialogo>

      <Dialogo
        abierto={porEliminar !== null}
        onCerrar={() => setPorEliminar(null)}
        titulo="Eliminar restricción"
        descripcion="Esta acción no se puede deshacer."
        acciones={
          <>
            <Boton variante="secundario" onClick={() => setPorEliminar(null)}>
              Cancelar
            </Boton>
            <Boton
              variante="peligro"
              cargando={eliminando}
              onClick={() => void eliminar()}
            >
              Eliminar
            </Boton>
          </>
        }
      >
        {porEliminar ? (
          <p>
            Se eliminará el límite de{" "}
            <strong>{ETIQUETAS[porEliminar.nutrimento]}</strong> para este
            paciente.
          </p>
        ) : null}
      </Dialogo>
    </div>
  );
}
