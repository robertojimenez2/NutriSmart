"use client";

import { useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";

import {
  Aviso,
  Boton,
  Campo,
  ResumenErrores,
  useToasts,
  type ErrorFormulario,
} from "@/components/ui";
import { apiCliente } from "@/lib/api/cliente";
import { mensajeDeError } from "@/lib/api/errores";
import type { Analito } from "@/lib/api/tipos";

type Fila = { analito_id: string; valor: string };

export function FormularioLaboratorio({
  pacienteId,
  analitos,
  fechaInicial,
}: {
  pacienteId: string;
  analitos: Analito[];
  fechaInicial: string;
}) {
  const router = useRouter();
  const aviso = useRef<HTMLDivElement>(null);
  const { mostrarToast } = useToasts();
  const [fecha, setFecha] = useState(fechaInicial);
  const [notas, setNotas] = useState("");
  const [filas, setFilas] = useState<Fila[]>([
    { analito_id: analitos[0]?.id ?? "", valor: "" },
  ]);
  const [error, setError] = useState<string | null>(null);
  const [exito, setExito] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);
  const [intentoEnviar, setIntentoEnviar] = useState(false);

  const errores = validarFormulario(fecha, filas, intentoEnviar);
  const resumenErrores: ErrorFormulario[] = Object.entries(errores).flatMap(
    ([id, mensaje]) => (mensaje ? [{ id, mensaje }] : []),
  );

  function cambiarFila(indice: number, campo: keyof Fila, valor: string) {
    setFilas((actuales) =>
      actuales.map((fila, i) => (i === indice ? { ...fila, [campo]: valor } : fila)),
    );
  }

  async function enviar(evento: FormEvent<HTMLFormElement>): Promise<void> {
    evento.preventDefault();
    if (enviando) return;
    setIntentoEnviar(true);
    const erroresValidacion = validarFormulario(fecha, filas, true);
    if (Object.keys(erroresValidacion).length > 0) {
      window.requestAnimationFrame(() =>
        document.getElementById("laboratorio-resumen-errores")?.focus(),
      );
      return;
    }
    setEnviando(true);
    setError(null);
    setExito(null);
    try {
      await apiCliente(`/api/v1/pacientes/${pacienteId}/laboratorios` as never, {
        method: "POST",
        body: JSON.stringify({
          fecha,
          notas: notas || null,
          resultados: filas
            .filter((fila) => fila.analito_id && fila.valor !== "")
            .map((fila) => ({
              analito_id: fila.analito_id,
              valor: Number(fila.valor),
            })),
        }),
      });
      setExito("Estudio guardado. La referencia la evalúa el servidor.");
      mostrarToast({
        tono: "exito",
        titulo: "Estudio guardado",
        descripcion: "Los resultados quedaron registrados.",
      });
      setNotas("");
      setFilas([{ analito_id: analitos[0]?.id ?? "", valor: "" }]);
      setIntentoEnviar(false);
      router.refresh();
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
    } finally {
      setEnviando(false);
    }
  }

  if (analitos.length === 0) {
    return <Aviso tono="advertencia">No hay analitos activos configurados.</Aviso>;
  }

  function cancelar(): void {
    setFecha(fechaInicial);
    setNotas("");
    setFilas([{ analito_id: analitos[0]?.id ?? "", valor: "" }]);
    setError(null);
    setExito(null);
    setIntentoEnviar(false);
  }

  return (
    <form className="formulario" noValidate onSubmit={enviar}>
      <ResumenErrores
        id="laboratorio-resumen-errores"
        errores={resumenErrores}
      />
      <Campo
        id="laboratorio-fecha"
        etiqueta="Fecha del estudio"
        type="date"
        value={fecha}
        onChange={(evento) => setFecha(evento.target.value)}
        error={errores["laboratorio-fecha"]}
        requerido
      />
      <Campo
        id="laboratorio-notas"
        etiqueta="Notas"
        value={notas}
        onChange={(evento) => setNotas(evento.target.value)}
      />
      <fieldset
        className="formulario"
        id="laboratorio-resultados"
        aria-invalid={
          errores["laboratorio-resultados"] ? true : undefined
        }
        aria-describedby={
          errores["laboratorio-resultados"]
            ? "laboratorio-resultados-error"
            : undefined
        }
      >
        <legend className="campo__etiqueta">Resultados</legend>
        {errores["laboratorio-resultados"] ? (
          <p className="campo__error" id="laboratorio-resultados-error">
            {errores["laboratorio-resultados"]}
          </p>
        ) : null}
        {filas.map((fila, indice) => (
          <div className="pagina__rejilla" key={indice}>
            <label className="campo">
              <span className="campo__etiqueta">Analito</span>
              <select
                id={`laboratorio-analito-${indice}`}
                className="selector"
                value={fila.analito_id}
                onChange={(evento) =>
                  cambiarFila(indice, "analito_id", evento.target.value)
                }
                required
                aria-invalid={
                  errores[`laboratorio-analito-${indice}`] ? true : undefined
                }
                aria-describedby={
                  errores[`laboratorio-analito-${indice}`]
                    ? `laboratorio-analito-${indice}-error`
                    : undefined
                }
              >
                {analitos.map((analito) => (
                  <option key={analito.id} value={analito.id}>
                    {analito.nombre} ({analito.unidad})
                  </option>
                ))}
              </select>
              {errores[`laboratorio-analito-${indice}`] ? (
                <p
                  className="campo__error"
                  id={`laboratorio-analito-${indice}-error`}
                >
                  {errores[`laboratorio-analito-${indice}`]}
                </p>
              ) : null}
            </label>
            <Campo
              id={`laboratorio-valor-${indice}`}
              etiqueta="Valor"
              type="number"
              inputMode="decimal"
              step="any"
              value={fila.valor}
              onChange={(evento) => cambiarFila(indice, "valor", evento.target.value)}
              error={errores[`laboratorio-valor-${indice}`]}
              requerido
            />
            {filas.length > 1 ? (
              <Boton
                type="button"
                variante="terciario"
                onClick={() =>
                  setFilas((actuales) => actuales.filter((_, i) => i !== indice))
                }
              >
                Quitar
              </Boton>
            ) : null}
          </div>
        ))}
        <Boton
          type="button"
          variante="secundario"
          tamano="pequeno"
          onClick={() =>
            setFilas((actuales) => [
              ...actuales,
              { analito_id: analitos[0]?.id ?? "", valor: "" },
            ])
          }
        >
          Agregar analito
        </Boton>
      </fieldset>

      {error ? (
        <div ref={aviso} tabIndex={-1}>
          <Aviso tono="peligro" titulo="No pudimos guardar el estudio">
            {error}
          </Aviso>
        </div>
      ) : null}
      {exito ? <Aviso tono="exito" titulo="Estudio guardado">{exito}</Aviso> : null}
      <div className="acciones-sticky laboratorio__acciones-sticky">
        <Boton
          type="button"
          variante="terciario"
          disabled={enviando}
          onClick={cancelar}
        >
          Cancelar
        </Boton>
        <Boton type="submit" cargando={enviando}>Guardar estudio</Boton>
      </div>
    </form>
  );
}

function validarFormulario(
  fecha: string,
  filas: Fila[],
  mostrar: boolean,
): Record<string, string> {
  if (!mostrar) return {};

  const errores: Record<string, string> = {};
  if (!fecha) errores["laboratorio-fecha"] = "Indica la fecha del estudio.";

  const capturados = filas.filter((fila) => fila.valor !== "");
  if (capturados.length === 0) {
    errores["laboratorio-resultados"] =
      "Agrega al menos un resultado de laboratorio.";
  }

  capturados.forEach((fila) => {
    const indice = filas.indexOf(fila);
    if (!fila.analito_id) {
      errores[`laboratorio-analito-${indice}`] = "Selecciona un analito.";
    }
    if (fila.valor === "") {
      errores[`laboratorio-valor-${indice}`] = "Ingresa el valor del analito.";
    } else if (!Number.isFinite(Number(fila.valor))) {
      errores[`laboratorio-valor-${indice}`] =
        "Ingresa un valor numérico válido.";
    }
  });

  return errores;
}
