"use client";

import { useId, useRef, useState, type KeyboardEvent } from "react";
import { useRouter } from "next/navigation";

import { Aviso, Boton, Campo, Dialogo } from "@/components/ui";
import { apiCliente } from "@/lib/api/cliente";
import { mensajeDeError } from "@/lib/api/errores";
import type { Alimento, ComidaGuardada, Pagina } from "@/lib/api/tipos";
import type { components } from "@/types/api";

import { SelectorFuente, type FuenteAlimento } from "./SelectorFuente";

type Platillo = components["schemas"]["Platillo"];

function nuevoPlatillo(numero: number): Platillo {
  return {
    nombre: `Platillo ${numero}`,
    ingredientes: [],
  };
}

function formatear(valor: number | null | undefined, decimales = 0): string {
  if (valor === null || valor === undefined) return "Sin dato";
  return new Intl.NumberFormat("es-MX", {
    minimumFractionDigits: decimales,
    maximumFractionDigits: decimales,
  }).format(valor);
}

export function EditorComidaGuardada({
  comidaInicial,
}: {
  comidaInicial?: ComidaGuardada;
}) {
  const router = useRouter();
  const baseId = useId();
  const aviso = useRef<HTMLDivElement>(null);
  const [nombre, setNombre] = useState(comidaInicial?.nombre ?? "");
  const [platillos, setPlatillos] = useState<Platillo[]>(() =>
    comidaInicial
      ? structuredClone(comidaInicial.platillos)
      : [nuevoPlatillo(1)],
  );
  const [destino, setDestino] = useState<number | null>(null);
  const [busqueda, setBusqueda] = useState("");
  const [fuente, setFuente] = useState<FuenteAlimento | null>(null);
  const [resultados, setResultados] = useState<Alimento[]>([]);
  const [buscando, setBuscando] = useState(false);
  const [guardando, setGuardando] = useState(false);
  const [eliminando, setEliminando] = useState(false);
  const [dialogoEliminar, setDialogoEliminar] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [mensaje, setMensaje] = useState<string | null>(null);

  const totalAlimentos = platillos.reduce(
    (total, platillo) => total + platillo.ingredientes.length,
    0,
  );

  function cambiarPlatillo(indice: number, cambios: Partial<Platillo>): void {
    setPlatillos((actual) =>
      actual.map((platillo, posicion) =>
        posicion === indice ? { ...platillo, ...cambios } : platillo,
      ),
    );
  }

  function agregarPlatillo(): void {
    setPlatillos((actual) => [...actual, nuevoPlatillo(actual.length + 1)]);
  }

  function quitarPlatillo(indice: number): void {
    setPlatillos((actual) => actual.filter((_, posicion) => posicion !== indice));
    setDestino(null);
  }

  function abrirBuscador(indice: number): void {
    setDestino(indice);
    setBusqueda("");
    setResultados([]);
    setError(null);
  }

  function cerrarBuscador(): void {
    setDestino(null);
    setBusqueda("");
    setResultados([]);
    setBuscando(false);
  }

  async function buscar(): Promise<void> {
    if (busqueda.trim().length < 2 || buscando) return;
    setBuscando(true);
    setError(null);
    try {
      const consulta = new URLSearchParams({ q: busqueda, size: "8" });
      if (fuente) consulta.set("fuente", fuente);
      const datos = await apiCliente<Pagina<Alimento>>(
        `/api/v1/alimentos?${consulta}` as never,
      );
      setResultados(datos.items);
      if (datos.items.length === 0) {
        setError("No encontramos alimentos con ese nombre.");
      }
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
    } finally {
      setBuscando(false);
    }
  }

  function agregarIngrediente(alimento: Alimento): void {
    if (destino === null) return;
    cambiarPlatillo(destino, {
      ingredientes: [
        ...platillos[destino].ingredientes,
        {
          alimento_id: alimento.id,
          nombre: alimento.nombre,
          peso_g: 100,
          nutrimentos_snapshot: null,
        },
      ],
    });
    cerrarBuscador();
  }

  function quitarIngrediente(platilloIndice: number, indice: number): void {
    cambiarPlatillo(platilloIndice, {
      ingredientes: platillos[platilloIndice].ingredientes.filter(
        (_, posicion) => posicion !== indice,
      ),
    });
  }

  function cambiarPeso(
    platilloIndice: number,
    indice: number,
    peso: number,
  ): void {
    cambiarPlatillo(platilloIndice, {
      ingredientes: platillos[platilloIndice].ingredientes.map(
        (ingrediente, posicion) =>
          posicion === indice ? { ...ingrediente, peso_g: peso } : ingrediente,
      ),
    });
  }

  function validar(): string | null {
    if (!nombre.trim()) return "Escribe un nombre para la comida.";
    if (platillos.length === 0) return "Agrega al menos un platillo.";
    if (platillos.some((platillo) => platillo.ingredientes.length === 0)) {
      return "Cada platillo necesita al menos un alimento.";
    }
    if (
      platillos.some((platillo) =>
        platillo.ingredientes.some(
          (ingrediente) => !(ingrediente.peso_g > 0),
        ),
      )
    ) {
      return "Todos los pesos deben ser mayores que cero.";
    }
    return null;
  }

  async function guardar(): Promise<void> {
    if (guardando) return;
    const problema = validar();
    if (problema) {
      setError(problema);
      aviso.current?.focus();
      return;
    }
    setGuardando(true);
    setError(null);
    setMensaje(null);
    const cuerpo = {
      nombre: nombre.trim(),
      platillos: platillos.map((platillo) => ({
        ...platillo,
        ingredientes: platillo.ingredientes.map((ingrediente) => ({
          ...ingrediente,
          nutrimentos_snapshot: null,
        })),
      })),
    };
    try {
      if (comidaInicial) {
        await apiCliente<ComidaGuardada>(
          `/api/v1/comidas/${comidaInicial.id}` as never,
          { method: "PATCH", body: JSON.stringify(cuerpo) },
        );
        setMensaje("Comida actualizada.");
        router.refresh();
      } else {
        const creada = await apiCliente<ComidaGuardada>(
          "/api/v1/comidas" as never,
          { method: "POST", body: JSON.stringify(cuerpo) },
        );
        router.push(`/nutriologo/comidas/${creada.id}`);
      }
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
    } finally {
      setGuardando(false);
    }
  }

  async function eliminar(): Promise<void> {
    if (!comidaInicial || eliminando) return;
    setEliminando(true);
    setError(null);
    try {
      await apiCliente(`/api/v1/comidas/${comidaInicial.id}` as never, {
        method: "DELETE",
      });
      router.push("/nutriologo/comidas");
      router.refresh();
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
      setEliminando(false);
      setDialogoEliminar(false);
    }
  }

  function manejarEnter(evento: KeyboardEvent<HTMLInputElement>): void {
    if (evento.key === "Enter") {
      evento.preventDefault();
      void buscar();
    }
    if (evento.key === "Escape") {
      evento.preventDefault();
      cerrarBuscador();
    }
  }

  return (
    <div className="formulario">
      <div ref={aviso} tabIndex={-1}>
        {error ? (
          <Aviso tono="peligro" titulo="No se pudo completar la acción">
            {error}
          </Aviso>
        ) : mensaje ? (
          <Aviso tono="exito" titulo="Listo">
            {mensaje}
          </Aviso>
        ) : null}
      </div>

      <Campo
        id={`${baseId}-nombre`}
        etiqueta="Nombre de la comida"
        ayuda="Ej. Desayuno estándar, Colación de fruta, Comida renal."
        value={nombre}
        onChange={(evento) => setNombre(evento.target.value)}
        requerido
      />

      <p className="t-pequeno">
        {platillos.length} {platillos.length === 1 ? "platillo" : "platillos"} ·{" "}
        {totalAlimentos} {totalAlimentos === 1 ? "alimento" : "alimentos"}
      </p>

      {platillos.map((platillo, indicePlatillo) => (
        <section className="panel" key={platillo.id ?? indicePlatillo}>
          <div className="panel__cabecera">
            <input
              className="menu-comida__nombre"
              value={platillo.nombre}
              onChange={(evento) =>
                cambiarPlatillo(indicePlatillo, { nombre: evento.target.value })
              }
              aria-label={`Nombre del platillo ${indicePlatillo + 1}`}
            />
            <Boton
              variante="terciario"
              tamano="pequeno"
              onClick={() => quitarPlatillo(indicePlatillo)}
              disabled={platillos.length <= 1}
            >
              Quitar platillo
            </Boton>
          </div>
          <div className="panel__cuerpo">
            {platillo.ingredientes.length > 0 ? (
              <div className="menu-tabla-scroll">
                <table className="menu-tabla">
                  <caption className="visualmente-oculto">
                    Alimentos de {platillo.nombre}
                  </caption>
                  <thead>
                    <tr>
                      <th scope="col">Alimento</th>
                      <th scope="col">Peso</th>
                      <th scope="col">
                        <span className="visualmente-oculto">Acciones</span>
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {platillo.ingredientes.map((ingrediente, indice) => (
                      <tr
                        key={`${ingrediente.alimento_id}-${indice}`}
                      >
                        <td>{ingrediente.nombre}</td>
                        <td>
                          <label className="menu-peso">
                            <span className="visualmente-oculto">
                              Peso (g) de {ingrediente.nombre}
                            </span>
                            <input
                              className="entrada"
                              type="number"
                              min="1"
                              max="5000"
                              step="1"
                              value={ingrediente.peso_g}
                              onChange={(evento) =>
                                cambiarPeso(
                                  indicePlatillo,
                                  indice,
                                  Number(evento.target.value),
                                )
                              }
                            />
                            <span
                              className="menu-peso__unidad"
                              aria-hidden="true"
                            >
                              g
                            </span>
                          </label>
                        </td>
                        <td className="menu-fila__acciones">
                          <button
                            type="button"
                            aria-label={`Quitar ${ingrediente.nombre}`}
                            onClick={() =>
                              quitarIngrediente(indicePlatillo, indice)
                            }
                          >
                            ×
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="menu-comida__vacia">
                Este platillo aún no tiene alimentos.
              </p>
            )}

            {destino === indicePlatillo ? (
              <div className="menu-buscador">
                <div className="menu-buscador__fuente">
                  <SelectorFuente
                    valor={fuente}
                    etiqueta="Buscar en"
                    onCambiar={(nueva) => {
                      setFuente(nueva);
                      setResultados([]);
                    }}
                  />
                </div>
                <label
                  className="menu-buscador__campo"
                  htmlFor={`${baseId}-buscar-${indicePlatillo}`}
                >
                  <span className="menu-buscador__etiqueta">
                    Agregar a {platillo.nombre}
                  </span>
                  <div className="menu-buscador__control">
                    <input
                      id={`${baseId}-buscar-${indicePlatillo}`}
                      className="menu-buscador__input"
                      autoFocus
                      autoComplete="off"
                      placeholder="Busca un alimento"
                      value={busqueda}
                      onChange={(evento) => setBusqueda(evento.target.value)}
                      onKeyDown={manejarEnter}
                    />
                    {buscando ? (
                      <span className="menu-buscador__estado">Buscando…</span>
                    ) : null}
                  </div>
                </label>
                {resultados.length > 0 ? (
                  <ul className="menu-resultados">
                    {resultados.map((alimento) => (
                      <li key={alimento.id}>
                        <button
                          type="button"
                          className="menu-enlace"
                          onClick={() => agregarIngrediente(alimento)}
                        >
                          {alimento.nombre}
                          <span className="menu-resultado__meta">
                            {" "}
                            · {formatear(alimento.macronutrientes.energia_kcal)}{" "}
                            kcal/100 g
                          </span>
                        </button>
                      </li>
                    ))}
                  </ul>
                ) : null}
                <div className="menu-buscador__ayuda">
                  <span>
                    <kbd>Enter</kbd> buscar
                  </span>
                  <button
                    type="button"
                    className="menu-enlace"
                    onClick={cerrarBuscador}
                  >
                    Cerrar
                  </button>
                </div>
              </div>
            ) : (
              <div className="menu-comida__pie">
                <button
                  type="button"
                  className="menu-enlace"
                  onClick={() => abrirBuscador(indicePlatillo)}
                >
                  + Agregar alimento
                </button>
              </div>
            )}
          </div>
        </section>
      ))}

      <div className="formulario__acciones">
        <Boton variante="secundario" onClick={agregarPlatillo}>
          Agregar platillo
        </Boton>
        <Boton cargando={guardando} onClick={() => void guardar()}>
          {comidaInicial ? "Guardar cambios" : "Guardar comida"}
        </Boton>
        {comidaInicial ? (
          <Boton
            variante="peligro"
            onClick={() => setDialogoEliminar(true)}
            disabled={eliminando}
          >
            Eliminar
          </Boton>
        ) : null}
      </div>

      <Dialogo
        abierto={dialogoEliminar}
        onCerrar={() => setDialogoEliminar(false)}
        titulo="Eliminar comida"
        descripcion="La comida dejará de aparecer en tu biblioteca. Los menús que ya la usan no cambian."
        acciones={
          <>
            <Boton
              variante="terciario"
              onClick={() => setDialogoEliminar(false)}
            >
              Cancelar
            </Boton>
            <Boton
              variante="peligro"
              cargando={eliminando}
              onClick={() => void eliminar()}
            >
              Eliminar comida
            </Boton>
          </>
        }
      >
        <p>
          ¿Eliminar <strong>{comidaInicial?.nombre}</strong> de tus comidas
          guardadas?
        </p>
      </Dialogo>
    </div>
  );
}
