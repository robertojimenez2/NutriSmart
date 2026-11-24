"use client";

import { useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";

import { Aviso, Boton, Campo } from "@/components/ui";
import { apiCliente } from "@/lib/api/cliente";
import { mensajeDeError } from "@/lib/api/errores";
import type { Menu, Paciente } from "@/lib/api/tipos";

export function AccionesMenu({
  menu,
  pacientes,
}: {
  menu: Menu;
  pacientes: Paciente[];
}) {
  const router = useRouter();
  const aviso = useRef<HTMLDivElement>(null);
  const [ocupado, setOcupado] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [exito, setExito] = useState<string | null>(null);
  const [pacienteId, setPacienteId] = useState(pacientes[0]?.id ?? "");
  const [fechaInicio, setFechaInicio] = useState(() =>
    new Date().toISOString().slice(0, 10),
  );

  async function calcular(): Promise<void> {
    setOcupado(true);
    setError(null);
    setExito(null);
    try {
      await apiCliente(`/api/v1/menus/${menu.id}/calcular` as never, {
        method: "POST",
      });
      setExito("Cálculo actualizado con la versión vigente del menú.");
      router.refresh();
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
    } finally {
      setOcupado(false);
    }
  }

  async function asignar(evento: FormEvent<HTMLFormElement>): Promise<void> {
    evento.preventDefault();
    setOcupado(true);
    setError(null);
    setExito(null);
    try {
      await apiCliente(`/api/v1/menus/${menu.id}/asignar` as never, {
        method: "POST",
        body: JSON.stringify({ paciente_id: pacienteId, fecha_inicio: fechaInicio }),
      });
      setExito("Menú asignado. El paciente recibe una copia fija.");
      router.refresh();
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
    } finally {
      setOcupado(false);
    }
  }

  return (
    <div className="formulario">
      <div className="formulario__acciones">
        <Boton cargando={ocupado} onClick={() => void calcular()}>
          Calcular menú
        </Boton>
        <span className="t-pequeno">
          {menu.calculado_version === menu.version
            ? "Cálculo vigente"
            : "Cálculo desactualizado"}
        </span>
      </div>

      {pacientes.length > 0 ? (
        <form className="formulario" onSubmit={asignar}>
          <h3 className="t-h3">Asignar a paciente</h3>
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
          <Campo
            id="menu-fecha-inicio"
            etiqueta="Fecha de inicio de la asignación"
            type="date"
            value={fechaInicio}
            onChange={(evento) => setFechaInicio(evento.target.value)}
            ayuda={
              menu.tipo === "ciclico"
                ? "El día 1 del ciclo se cuenta desde esta fecha para el paciente."
                : undefined
            }
            requerido
          />
          <div className="formulario__acciones">
            <Boton type="submit" variante="secundario" cargando={ocupado}>
              Asignar menú
            </Boton>
          </div>
        </form>
      ) : (
        <Aviso tono="advertencia">
          Necesitas al menos un paciente vinculado para asignar este menú.
        </Aviso>
      )}

      {error ? (
        <div ref={aviso} tabIndex={-1}>
          <Aviso tono="peligro" titulo="No se pudo completar la acción">
            {error}
          </Aviso>
        </div>
      ) : null}
      {exito ? <Aviso tono="exito" titulo="Listo">{exito}</Aviso> : null}
    </div>
  );
}
