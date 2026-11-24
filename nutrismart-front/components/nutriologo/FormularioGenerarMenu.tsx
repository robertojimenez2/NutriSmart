"use client";

import Link from "next/link";
import { useRef, useState, type FormEvent } from "react";

import {
  Aviso,
  Boton,
  Campo,
  CampoArea,
  InsigniaEstado,
  ValorNutrimental,
} from "@/components/ui";
import { apiCliente } from "@/lib/api/cliente";
import { mensajeDeError } from "@/lib/api/errores";
import type {
  Alimento,
  MenuGenerado,
  Paciente,
  Pagina,
} from "@/lib/api/tipos";

import { SelectorFuente, type FuenteAlimento } from "./SelectorFuente";

type ComidaFormulario = {
  id: string;
  nombre: string;
  porcentaje: string;
};

const FILAS_OBJETIVO = [
  { clave: "energia_kcal", etiqueta: "Energía", unidad: "kcal", decimales: 0 },
  { clave: "proteina_g", etiqueta: "Proteína", unidad: "g", decimales: 1 },
  { clave: "lipidos_g", etiqueta: "Lípidos", unidad: "g", decimales: 1 },
  {
    clave: "hidratos_carbono_g",
    etiqueta: "Hidratos de carbono",
    unidad: "g",
    decimales: 1,
  },
] as const;

function formatear(valor: number, decimales = 0): string {
  return new Intl.NumberFormat("es-MX", {
    minimumFractionDigits: decimales,
    maximumFractionDigits: decimales,
  }).format(valor);
}

function numeroONulo(valor: string): number | null {
  return valor.trim() === "" ? null : Number(valor);
}

export function FormularioGenerarMenu({ pacientes }: { pacientes: Paciente[] }) {
  const aviso = useRef<HTMLDivElement>(null);
  const resultadoRef = useRef<HTMLElement>(null);
  const [pacienteId, setPacienteId] = useState(pacientes[0]?.id ?? "");
  const [nombre, setNombre] = useState("Menú generado");
  const [descripcion, setDescripcion] = useState("");
  const [energia, setEnergia] = useState("2000");
  const [proteina, setProteina] = useState("");
  const [lipidos, setLipidos] = useState("");
  const [hidratos, setHidratos] = useState("");
  const [comidas, setComidas] = useState<ComidaFormulario[]>([
    { id: "desayuno", nombre: "Desayuno", porcentaje: "25" },
    { id: "comida", nombre: "Comida", porcentaje: "40" },
    { id: "cena", nombre: "Cena", porcentaje: "35" },
  ]);
  const [busqueda, setBusqueda] = useState("");
  const [fuente, setFuente] = useState<FuenteAlimento | null>(null);
  const [resultados, setResultados] = useState<Alimento[]>([]);
  const [alimentos, setAlimentos] = useState<Alimento[]>([]);
  const [porComida, setPorComida] = useState("3");
  const [pesoMin, setPesoMin] = useState("10");
  const [pesoMax, setPesoMax] = useState("500");
  const [buscando, setBuscando] = useState(false);
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [resultado, setResultado] = useState<MenuGenerado | null>(null);

  const sumaPorcentajes = comidas.reduce(
    (total, comida) => total + (Number(comida.porcentaje) || 0),
    0,
  );
  const macrosDefinidos = [proteina, lipidos, hidratos].filter(
    (valor) => valor.trim() !== "",
  ).length;

  async function buscar(): Promise<void> {
    if (!busqueda.trim() || buscando) return;
    setBuscando(true);
    setError(null);
    try {
      const consulta = new URLSearchParams({ q: busqueda.trim(), size: "8" });
      if (fuente) consulta.set("fuente", fuente);
      const datos = await apiCliente<Pagina<Alimento>>(
        `/api/v1/alimentos?${consulta}` as never,
      );
      setResultados(datos.items);
      if (datos.items.length === 0) {
        setError(
          "No encontramos alimentos con ese nombre en el catálogo ni en tus alimentos propios.",
        );
        aviso.current?.focus();
      }
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
    } finally {
      setBuscando(false);
    }
  }

  function agregarAlimento(alimento: Alimento): void {
    setAlimentos((actuales) =>
      actuales.some((item) => item.id === alimento.id)
        ? actuales
        : [...actuales, alimento],
    );
  }

  function quitarAlimento(id: string): void {
    setAlimentos((actuales) => actuales.filter((item) => item.id !== id));
  }

  function actualizarComida(
    id: string,
    campo: "nombre" | "porcentaje",
    valor: string,
  ): void {
    setComidas((actuales) =>
      actuales.map((comida) =>
        comida.id === id ? { ...comida, [campo]: valor } : comida,
      ),
    );
  }

  function agregarComida(): void {
    if (comidas.length >= 6) return;
    setComidas((actuales) => [
      ...actuales,
      {
        id: crypto.randomUUID(),
        nombre: `Comida ${actuales.length + 1}`,
        porcentaje: "0",
      },
    ]);
  }

  function quitarComida(id: string): void {
    if (comidas.length === 1) return;
    setComidas((actuales) => actuales.filter((comida) => comida.id !== id));
  }

  async function enviar(evento: FormEvent<HTMLFormElement>): Promise<void> {
    evento.preventDefault();
    if (enviando) return;
    if (!pacienteId) {
      setError("Selecciona un paciente con vínculo activo.");
      aviso.current?.focus();
      return;
    }
    if (alimentos.length < 2) {
      setError(
        "Agrega al menos dos alimentos candidatos con datos completos. El generador los combina y ajusta porciones.",
      );
      aviso.current?.focus();
      return;
    }
    if (comidas.some((comida) => !comida.nombre.trim())) {
      setError("Todas las comidas necesitan un nombre.");
      aviso.current?.focus();
      return;
    }
    if (Math.abs(sumaPorcentajes - 100) > 0.1) {
      setError("Los porcentajes de energía de las comidas deben sumar 100.");
      aviso.current?.focus();
      return;
    }
    if (macrosDefinidos !== 0 && macrosDefinidos !== 3) {
      setError(
        "Define proteína, lípidos e hidratos de carbono, o deja los tres vacíos.",
      );
      aviso.current?.focus();
      return;
    }
    if (Number(pesoMax) < Number(pesoMin)) {
      setError("El peso máximo no puede ser menor que el mínimo.");
      aviso.current?.focus();
      return;
    }

    setEnviando(true);
    setError(null);
    setResultado(null);
    try {
      const generado = await apiCliente<MenuGenerado>("/api/v1/menus/generar", {
        method: "POST",
        body: JSON.stringify({
          paciente_id: pacienteId,
          nombre,
          descripcion: descripcion.trim() || null,
          energia_kcal: Number(energia),
          proteina_g: numeroONulo(proteina),
          lipidos_g: numeroONulo(lipidos),
          hidratos_carbono_g: numeroONulo(hidratos),
          comidas: comidas.map((comida) => ({
            nombre: comida.nombre.trim(),
            porcentaje_energia: Number(comida.porcentaje),
          })),
          alimentos: alimentos.map((alimento) => alimento.id),
          alimentos_por_comida: Number(porComida),
          peso_min_g: Number(pesoMin),
          peso_max_g: Number(pesoMax),
        }),
      });
      setResultado(generado);
      requestAnimationFrame(() => resultadoRef.current?.focus());
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
    } finally {
      setEnviando(false);
    }
  }

  const evaluacion = resultado?.evaluacion_restricciones;
  const tonoEvaluacion = evaluacion?.bloqueada
    ? "peligro"
    : evaluacion?.cumple
      ? "exito"
      : "advertencia";
  const tituloEvaluacion = evaluacion?.bloqueada
    ? "Menú bloqueado por restricciones"
    : evaluacion?.cumple
      ? "Cumple las restricciones configuradas"
      : "Revisa las restricciones del paciente";

  return (
    <div className="formulario">
      {pacientes.length === 0 ? (
        <Aviso tono="advertencia" titulo="Sin pacientes activos">
          Necesitas un paciente con vínculo activo para generar un menú.
        </Aviso>
      ) : null}

      <form className="formulario" onSubmit={enviar}>
        <fieldset className="formulario">
          <legend className="campo__etiqueta">Paciente y objetivo</legend>
          <label className="campo">
            <span className="campo__etiqueta">Paciente</span>
            <select
              className="selector"
              value={pacienteId}
              onChange={(evento) => setPacienteId(evento.target.value)}
              required
            >
              {pacientes.map((paciente) => (
                <option key={paciente.id} value={paciente.id}>
                  {paciente.nombre} {paciente.apellidos}
                </option>
              ))}
            </select>
          </label>
          <div className="filtros">
            <Campo
              id="generar-nombre"
              etiqueta="Nombre del menú"
              value={nombre}
              onChange={(evento) => setNombre(evento.target.value)}
              requerido
            />
            <Campo
              id="generar-energia"
              etiqueta="Energía diaria"
              type="number"
              min="1"
              step="1"
              unidad="kcal"
              value={energia}
              onChange={(evento) => setEnergia(evento.target.value)}
              requerido
            />
          </div>
          <div className="filtros">
            <Campo
              id="generar-proteina"
              etiqueta="Proteína"
              type="number"
              min="0"
              step="0.1"
              unidad="g"
              value={proteina}
              onChange={(evento) => setProteina(evento.target.value)}
              ayuda="Opcional; si defines macros, completa los tres."
            />
            <Campo
              id="generar-lipidos"
              etiqueta="Lípidos"
              type="number"
              min="0"
              step="0.1"
              unidad="g"
              value={lipidos}
              onChange={(evento) => setLipidos(evento.target.value)}
            />
            <Campo
              id="generar-hidratos"
              etiqueta="Hidratos de carbono"
              type="number"
              min="0"
              step="0.1"
              unidad="g"
              value={hidratos}
              onChange={(evento) => setHidratos(evento.target.value)}
            />
          </div>
          <CampoArea
            id="generar-descripcion"
            etiqueta="Descripción"
            value={descripcion}
            onChange={(evento) => setDescripcion(evento.target.value)}
            rows={2}
          />
        </fieldset>

        <fieldset className="formulario">
          <legend className="campo__etiqueta">Distribución de comidas</legend>
          <p className="t-pequeno">
            Define cuántas comidas tendrá el día y qué porcentaje de la energía
            aporta cada una. Deben sumar 100%.
          </p>
          {comidas.map((comida, indice) => (
            <div className="filtros" key={comida.id}>
              <Campo
                id={`comida-${comida.id}-nombre`}
                etiqueta={`Comida ${indice + 1}`}
                value={comida.nombre}
                onChange={(evento) =>
                  actualizarComida(comida.id, "nombre", evento.target.value)
                }
                requerido
              />
              <Campo
                id={`comida-${comida.id}-porcentaje`}
                etiqueta="Energía"
                type="number"
                min="1"
                max="100"
                step="0.1"
                unidad="%"
                value={comida.porcentaje}
                onChange={(evento) =>
                  actualizarComida(
                    comida.id,
                    "porcentaje",
                    evento.target.value,
                  )
                }
                requerido
              />
              <Boton
                type="button"
                variante="terciario"
                tamano="pequeno"
                disabled={comidas.length === 1}
                onClick={() => quitarComida(comida.id)}
              >
                Quitar
              </Boton>
            </div>
          ))}
          <div className="formulario__acciones">
            <Boton
              type="button"
              variante="secundario"
              tamano="pequeno"
              disabled={comidas.length >= 6}
              onClick={agregarComida}
            >
              Agregar comida
            </Boton>
            <p className="t-pequeno" aria-live="polite">
              Total: {formatear(sumaPorcentajes, 1)}%
            </p>
          </div>
        </fieldset>

        <fieldset className="formulario">
          <legend className="campo__etiqueta">Alimentos candidatos</legend>
          <p className="t-pequeno">
            El generador solo combinará estos alimentos. Necesitas al menos dos
            con datos completos para la energía, los macros y las restricciones
            estrictas del paciente.
          </p>
          <SelectorFuente
            valor={fuente}
            etiqueta="Buscar en"
            onCambiar={(nueva) => {
              setFuente(nueva);
              setResultados([]);
            }}
          />
          <div className="formulario__acciones">
            <label className="campo">
              <span className="campo__etiqueta">Buscar alimento</span>
              <input
                className="entrada"
                value={busqueda}
                onChange={(evento) => setBusqueda(evento.target.value)}
                placeholder="Ej. avena"
              />
            </label>
            <Boton
              type="button"
              variante="secundario"
              cargando={buscando}
              onClick={() => void buscar()}
            >
              Buscar
            </Boton>
          </div>
          {resultados.length > 0 ? (
            <ul className="lista-solicitudes">
              {resultados.map((opcion) => {
                const agregado = alimentos.some(
                  (item) => item.id === opcion.id,
                );
                const energia = opcion.macronutrientes.energia_kcal;
                return (
                  <li key={opcion.id}>
                    <span>
                      {opcion.nombre}{" "}
                      <span className="t-pequeno">
                        (
                        {energia === null || energia === undefined
                          ? "Sin dato"
                          : `${formatear(energia)} kcal`}
                        /100 g)
                      </span>
                    </span>
                    <Boton
                      type="button"
                      tamano="pequeno"
                      variante={agregado ? "terciario" : "secundario"}
                      disabled={agregado}
                      onClick={() => agregarAlimento(opcion)}
                    >
                      {agregado ? "Agregado" : "Agregar"}
                    </Boton>
                  </li>
                );
              })}
            </ul>
          ) : null}
          {alimentos.length > 0 ? (
            <div>
              <p className="t-pequeno">
                {alimentos.length} alimento
                {alimentos.length === 1 ? "" : "s"} candidato
                {alimentos.length === 1 ? "" : "s"}
              </p>
              <ul className="lista-solicitudes">
                {alimentos.map((alimento) => (
                  <li key={alimento.id}>
                    <span>{alimento.nombre}</span>
                    <Boton
                      type="button"
                      variante="terciario"
                      tamano="pequeno"
                      onClick={() => quitarAlimento(alimento.id)}
                    >
                      Quitar
                    </Boton>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
        </fieldset>

        <fieldset className="formulario">
          <legend className="campo__etiqueta">Ajustes del generador</legend>
          <div className="filtros">
            <Campo
              id="generar-por-comida"
              etiqueta="Alimentos por comida"
              type="number"
              min="1"
              max="6"
              step="1"
              value={porComida}
              onChange={(evento) => setPorComida(evento.target.value)}
              requerido
            />
            <Campo
              id="generar-peso-min"
              etiqueta="Peso mínimo"
              type="number"
              min="1"
              step="1"
              unidad="g"
              value={pesoMin}
              onChange={(evento) => setPesoMin(evento.target.value)}
              requerido
            />
            <Campo
              id="generar-peso-max"
              etiqueta="Peso máximo"
              type="number"
              min="10"
              step="1"
              unidad="g"
              value={pesoMax}
              onChange={(evento) => setPesoMax(evento.target.value)}
              requerido
            />
          </div>
        </fieldset>

        {error ? (
          <div ref={aviso} tabIndex={-1}>
            <Aviso tono="peligro" titulo="No pudimos generar el menú">
              {error}
            </Aviso>
          </div>
        ) : null}
        <div className="formulario__acciones">
          <Boton
            type="submit"
            cargando={enviando}
            disabled={pacientes.length === 0 || alimentos.length < 2}
          >
            Generar menú
          </Boton>
        </div>
      </form>

      {resultado && evaluacion ? (
        <section
          className="panel"
          ref={resultadoRef}
          tabIndex={-1}
          aria-labelledby="resultado-generacion"
        >
          <div className="panel__cabecera">
            <div>
              <p className="t-micro">Resultado</p>
              <h2 className="t-h2" id="resultado-generacion">
                {resultado.menu.nombre}
              </h2>
            </div>
            <InsigniaEstado estado={resultado.menu.estado} />
          </div>
          <div className="panel__cuerpo formulario">
            <Aviso tono={tonoEvaluacion} titulo={tituloEvaluacion}>
              {evaluacion.restricciones.length === 0 ? (
                <p>
                  El paciente no tiene restricciones configuradas. El menú se
                  guardó como calculado.
                </p>
              ) : evaluacion.cumple ? (
                <p>
                  El menú cumple las restricciones configuradas y quedó guardado
                  para que lo revises.
                </p>
              ) : (
                <ul>
                  {evaluacion.restricciones.map((restriccion) => (
                    <li key={restriccion.restriccion_id}>
                      {restriccion.mensaje}
                    </li>
                  ))}
                </ul>
              )}
            </Aviso>

            <dl className="datos-lista">
              {FILAS_OBJETIVO.filter(
                (fila) => resultado.objetivo[fila.clave] !== null,
              ).map((fila) => (
                <div className="dato" key={fila.clave}>
                  <dt>{fila.etiqueta}</dt>
                  <dd>
                    <ValorNutrimental
                      valor={resultado.logrado[fila.clave] ?? null}
                      unidad={fila.unidad}
                      decimales={fila.decimales}
                    />{" "}
                    <span className="t-pequeno">
                      de{" "}
                      {formatear(
                        resultado.objetivo[fila.clave] ?? 0,
                        fila.decimales,
                      )}{" "}
                      {fila.unidad}
                    </span>
                  </dd>
                </div>
              ))}
            </dl>

            <div className="formulario__acciones">
              <Link
                className="boton"
                href={`/nutriologo/menus/${resultado.menu.id}`}
              >
                Abrir menú
              </Link>
              <Boton
                type="button"
                variante="secundario"
                onClick={() => setResultado(null)}
              >
                Generar otro
              </Boton>
            </div>
          </div>
        </section>
      ) : null}
    </div>
  );
}
