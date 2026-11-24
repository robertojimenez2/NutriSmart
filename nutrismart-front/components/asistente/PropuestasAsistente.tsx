"use client";

import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";

import {
  Aviso,
  Boton,
  CampoArea,
  Dialogo,
  EstadoVacio,
} from "@/components/ui";
import { apiCliente } from "@/lib/api/cliente";
import { mensajeDeError } from "@/lib/api/errores";
import type {
  EstadoPropuesta,
  Paciente,
  PaginaPropuestas,
  Propuesta,
  PropuestaResumen,
} from "@/lib/api/tipos";

const FECHA = new Intl.DateTimeFormat("es-MX", {
  dateStyle: "medium",
  timeStyle: "short",
});

const ETIQUETA: Record<EstadoPropuesta, string> = {
  pendiente: "Pendiente",
  procesando: "Procesando",
  aceptada: "Aceptada",
  rechazada: "Rechazada",
};

const TONO: Record<EstadoPropuesta, string> = {
  pendiente: "advertencia",
  procesando: "info",
  aceptada: "exito",
  rechazada: "peligro",
};

type Filtro = EstadoPropuesta | "todas";
type Decision = "aceptar" | "rechazar" | null;

function resumen(propuesta: Propuesta): PropuestaResumen {
  return {
    id: propuesta.id,
    conversacion_id: propuesta.conversacion_id,
    paciente_id: propuesta.paciente_id,
    titulo: propuesta.titulo,
    resumen: propuesta.resumen,
    estado: propuesta.estado,
    menu_id: propuesta.menu_id,
    totales: propuesta.totales,
    creado_en: propuesta.creado_en,
    actualizado_en: propuesta.actualizado_en,
    decidido_en: propuesta.decidido_en,
  };
}

function numero(valor: unknown): number | null {
  return typeof valor === "number" ? valor : null;
}

export function PropuestasAsistente({
  iniciales,
  pacientes,
  seleccionadaId,
}: {
  iniciales: PaginaPropuestas;
  pacientes: Paciente[];
  seleccionadaId?: string;
}) {
  const [lista, setLista] = useState(iniciales.items);
  const [filtro, setFiltro] = useState<Filtro>("todas");
  const [detalle, setDetalle] = useState<Propuesta | null>(null);
  const [cargando, setCargando] = useState(Boolean(seleccionadaId));
  const [decision, setDecision] = useState<Decision>(null);
  const [motivo, setMotivo] = useState("");
  const [decidiendo, setDecidiendo] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);

  const nombres = new Map(
    pacientes.map((paciente) => [
      paciente.id,
      `${paciente.nombre} ${paciente.apellidos}`,
    ]),
  );

  useEffect(() => {
    if (!seleccionadaId) return;
    let vigente = true;
    async function cargar(): Promise<void> {
      try {
        const propuesta = await apiCliente<Propuesta>(
          `/api/v1/asistente/propuestas/${seleccionadaId}` as never,
        );
        if (vigente) setDetalle(propuesta);
      } catch (fallo) {
        if (vigente) setError(mensajeDeError(fallo));
      } finally {
        if (vigente) setCargando(false);
      }
    }
    void cargar();
    return () => {
      vigente = false;
    };
  }, [seleccionadaId]);

  async function abrir(propuestaId: string): Promise<void> {
    setCargando(true);
    setError(null);
    setAviso(null);
    try {
      const propuesta = await apiCliente<Propuesta>(
        `/api/v1/asistente/propuestas/${propuestaId}` as never,
      );
      setDetalle(propuesta);
    } catch (fallo) {
      setError(mensajeDeError(fallo));
    } finally {
      setCargando(false);
    }
  }

  async function decidir(evento: FormEvent<HTMLFormElement>): Promise<void> {
    evento.preventDefault();
    if (!detalle || !decision || decidiendo) return;
    setDecidiendo(true);
    setError(null);
    try {
      const actualizada = await apiCliente<Propuesta>(
        `/api/v1/asistente/propuestas/${detalle.id}/${decision}` as never,
        {
          method: "POST",
          body: JSON.stringify({
            motivo: motivo.trim() || null,
          }),
        },
      );
      setDetalle(actualizada);
      setLista((previas) => [
        resumen(actualizada),
        ...previas.filter((item) => item.id !== actualizada.id),
      ]);
      setAviso(
        decision === "aceptar"
          ? "Propuesta aceptada. El menú se creó en borrador para que lo revises."
          : "Propuesta rechazada. No se creó ningún menú.",
      );
      setDecision(null);
      setMotivo("");
    } catch (fallo) {
      setError(mensajeDeError(fallo));
    } finally {
      setDecidiendo(false);
    }
  }

  const visibles =
    filtro === "todas"
      ? lista
      : lista.filter((item) => item.estado === filtro);

  return (
    <div className="asistente-layout asistente-layout--propuestas">
      <aside className="panel asistente-lateral" aria-label="Propuestas">
        <div className="panel__cabecera">
          <h2 className="t-h2">Propuestas</h2>
          <p className="t-pequeno">
            El asistente no aplica cambios. Aceptar crea un menú en borrador.
          </p>
        </div>
        <div className="panel__cuerpo">
          <div className="formulario__acciones" role="group" aria-label="Filtrar por estado">
            {(["todas", "pendiente", "aceptada", "rechazada"] as Filtro[]).map(
              (opcion) => (
                <Boton
                  key={opcion}
                  variante={filtro === opcion ? "primario" : "terciario"}
                  tamano="pequeno"
                  aria-pressed={filtro === opcion}
                  onClick={() => setFiltro(opcion)}
                >
                  {opcion === "todas" ? "Todas" : ETIQUETA[opcion]}
                </Boton>
              ),
            )}
          </div>

          {visibles.length === 0 ? (
            <p className="t-pequeno">No hay propuestas con este filtro.</p>
          ) : (
            <ul className="asistente-propuestas">
              {visibles.map((propuesta) => (
                <li key={propuesta.id}>
                  <button
                    type="button"
                    className="asistente-propuesta-enlace"
                    onClick={() => void abrir(propuesta.id)}
                  >
                    <span className="t-h3">{propuesta.titulo}</span>
                    <span className={`insignia insignia--${TONO[propuesta.estado]}`}>
                      <span className="insignia__punto" aria-hidden="true" />
                      {ETIQUETA[propuesta.estado]}
                    </span>
                    <span className="t-pequeno">
                      {propuesta.paciente_id
                        ? nombres.get(propuesta.paciente_id) ?? "Paciente"
                        : "Sin paciente"}{" "}
                      · {FECHA.format(new Date(propuesta.creado_en))}
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      </aside>

      <section className="panel asistente-principal" aria-label="Detalle de la propuesta">
        <div className="panel__cabecera">
          <div>
            <h2 className="t-h2">{detalle?.titulo ?? "Detalle"}</h2>
            <p className="t-pequeno">
              Revisa el menú, sus totales y las restricciones antes de decidir.
            </p>
          </div>
          {detalle ? (
            <span className={`insignia insignia--${TONO[detalle.estado]}`}>
              <span className="insignia__punto" aria-hidden="true" />
              {ETIQUETA[detalle.estado]}
            </span>
          ) : null}
        </div>

        <div className="panel__cuerpo">
          {error ? (
            <Aviso tono="peligro" titulo="No se pudo completar la acción">
              {error}
            </Aviso>
          ) : null}
          {aviso ? (
            <Aviso tono="exito" titulo="Decisión registrada">
              {aviso}
            </Aviso>
          ) : null}

          {!detalle ? (
            <EstadoVacio
              titulo={cargando ? "Cargando propuesta…" : "Selecciona una propuesta"}
              descripcion="Aquí verás el menú propuesto, los totales calculados y las restricciones que deben revisarse."
            />
          ) : (
            <>
              <section aria-labelledby="propuesta-resumen">
                <h3 className="t-h3" id="propuesta-resumen">
                  Resumen
                </h3>
                <p>{detalle.resumen}</p>
                <dl className="dato">
                  <dt>Paciente</dt>
                  <dd>
                    {detalle.paciente_id
                      ? nombres.get(detalle.paciente_id) ?? "Paciente"
                      : "Sin paciente"}
                  </dd>
                  <dt>Menú</dt>
                  <dd>{detalle.menu.nombre}</dd>
                  <dt>Energía</dt>
                  <dd>
                    {numero(detalle.totales?.energia_kcal) !== null
                      ? `${Math.round(numero(detalle.totales?.energia_kcal) ?? 0)} kcal`
                      : "Sin cálculo"}
                  </dd>
                </dl>
              </section>

              {detalle.advertencias.length > 0 ? (
                <Aviso tono="advertencia" titulo="Advertencias del asistente">
                  <ul>
                    {detalle.advertencias.map((advertencia) => (
                      <li key={advertencia}>{advertencia}</li>
                    ))}
                  </ul>
                </Aviso>
              ) : null}

              {detalle.evaluacion_restricciones ? (
                <Aviso
                  tono={
                    detalle.evaluacion_restricciones.bloqueada
                      ? "peligro"
                      : "advertencia"
                  }
                  titulo={
                    detalle.evaluacion_restricciones.bloqueada
                      ? "Restricciones estrictas incumplidas"
                      : "Evaluación de restricciones"
                  }
                >
                  <p>
                    {detalle.evaluacion_restricciones.incumplidas} incumplidas ·{" "}
                    {detalle.evaluacion_restricciones.no_verificables} sin dato.
                    Aceptar solo crea un borrador; no asigna el menú.
                  </p>
                  <ul>
                    {detalle.evaluacion_restricciones.restricciones
                      .filter((item) => item.estado !== "cumple")
                      .map((item) => (
                        <li key={item.restriccion_id}>{item.mensaje}</li>
                      ))}
                  </ul>
                </Aviso>
              ) : null}

              <section aria-labelledby="propuesta-menu">
                <h3 className="t-h3" id="propuesta-menu">
                  {detalle.menu.nombre}
                </h3>
                {detalle.menu.descripcion ? (
                  <p className="t-pequeno">{detalle.menu.descripcion}</p>
                ) : null}
                <div className="asistente-dias">
                  {detalle.menu.estructura.dias.map((dia) => (
                    <article className="panel" key={dia.dia}>
                      <div className="panel__cabecera">
                        <h4 className="t-h3">Día {dia.dia}</h4>
                      </div>
                      <div className="panel__cuerpo">
                        {dia.comidas.map((comida) => (
                          <section key={comida.id}>
                            <h5 className="t-h3">{comida.nombre}</h5>
                            {comida.platillos.map((platillo) => (
                              <div key={platillo.id}>
                                <p>{platillo.nombre}</p>
                                <ul>
                                  {platillo.ingredientes.map((ingrediente) => (
                                    <li className="t-pequeno" key={ingrediente.alimento_id}>
                                      {ingrediente.nombre} · {ingrediente.peso_g} g
                                    </li>
                                  ))}
                                </ul>
                              </div>
                            ))}
                          </section>
                        ))}
                      </div>
                    </article>
                  ))}
                </div>
              </section>

              <div className="formulario__acciones">
                {detalle.estado === "pendiente" ? (
                  <>
                    <Boton onClick={() => setDecision("aceptar")}>
                      Aceptar propuesta
                    </Boton>
                    <Boton
                      variante="peligro"
                      onClick={() => setDecision("rechazar")}
                    >
                      Rechazar propuesta
                    </Boton>
                  </>
                ) : null}
                {detalle.menu_id ? (
                  <Link
                    className="boton boton--secundario"
                    href={`/nutriologo/menus/${detalle.menu_id}`}
                  >
                    Abrir menú en borrador
                  </Link>
                ) : null}
                <Link
                  className="boton boton--terciario"
                  href={`/nutriologo/asistente/chat`}
                >
                  Volver al chat
                </Link>
              </div>
            </>
          )}
        </div>
      </section>

      <Dialogo
        abierto={decision !== null}
        onCerrar={() => {
          if (!decidiendo) {
            setDecision(null);
            setMotivo("");
          }
        }}
        titulo={
          decision === "aceptar" ? "Aceptar propuesta" : "Rechazar propuesta"
        }
        descripcion={
          decision === "aceptar"
            ? "Se creará un menú en borrador. No se asignará ni calculará automáticamente."
            : "No se creará ningún menú. Puedes dejar un motivo para tu registro."
        }
      >
        <form className="formulario" onSubmit={decidir}>
          <CampoArea
            id="motivo-decision"
            etiqueta="Motivo (opcional)"
            value={motivo}
            onChange={(evento) => setMotivo(evento.target.value)}
            rows={3}
            maxLength={1000}
          />
          <div className="formulario__acciones">
            <Boton
              type="submit"
              variante={decision === "aceptar" ? "primario" : "peligro"}
              cargando={decidiendo}
            >
              {decision === "aceptar" ? "Confirmar aceptación" : "Confirmar rechazo"}
            </Boton>
            <Boton
              variante="terciario"
              onClick={() => {
                if (!decidiendo) {
                  setDecision(null);
                  setMotivo("");
                }
              }}
            >
              Cancelar
            </Boton>
          </div>
        </form>
      </Dialogo>
    </div>
  );
}
