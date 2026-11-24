"use client";

import { useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";

import { Aviso, Boton, Campo } from "@/components/ui";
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
  const [fecha, setFecha] = useState(fechaInicial);
  const [notas, setNotas] = useState("");
  const [filas, setFilas] = useState<Fila[]>([
    { analito_id: analitos[0]?.id ?? "", valor: "" },
  ]);
  const [error, setError] = useState<string | null>(null);
  const [exito, setExito] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  function cambiarFila(indice: number, campo: keyof Fila, valor: string) {
    setFilas((actuales) =>
      actuales.map((fila, i) => (i === indice ? { ...fila, [campo]: valor } : fila)),
    );
  }

  async function enviar(evento: FormEvent<HTMLFormElement>): Promise<void> {
    evento.preventDefault();
    if (enviando) return;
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
      setNotas("");
      setFilas([{ analito_id: analitos[0]?.id ?? "", valor: "" }]);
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

  return (
    <form className="formulario" onSubmit={enviar}>
      <Campo
        id="laboratorio-fecha"
        etiqueta="Fecha del estudio"
        type="date"
        value={fecha}
        onChange={(evento) => setFecha(evento.target.value)}
        requerido
      />
      <Campo
        id="laboratorio-notas"
        etiqueta="Notas"
        value={notas}
        onChange={(evento) => setNotas(evento.target.value)}
      />
      <fieldset className="formulario">
        <legend className="campo__etiqueta">Resultados</legend>
        {filas.map((fila, indice) => (
          <div className="pagina__rejilla" key={indice}>
            <label className="campo">
              <span className="campo__etiqueta">Analito</span>
              <select
                className="selector"
                value={fila.analito_id}
                onChange={(evento) =>
                  cambiarFila(indice, "analito_id", evento.target.value)
                }
                required
              >
                {analitos.map((analito) => (
                  <option key={analito.id} value={analito.id}>
                    {analito.nombre} ({analito.unidad})
                  </option>
                ))}
              </select>
            </label>
            <Campo
              id={`laboratorio-valor-${indice}`}
              etiqueta="Valor"
              type="number"
              inputMode="decimal"
              step="any"
              value={fila.valor}
              onChange={(evento) => cambiarFila(indice, "valor", evento.target.value)}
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
      <div className="formulario__acciones">
        <Boton type="submit" cargando={enviando}>Guardar estudio</Boton>
      </div>
    </form>
  );
}
