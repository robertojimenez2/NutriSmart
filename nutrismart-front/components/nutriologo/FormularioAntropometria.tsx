"use client";

import { useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";

import { Aviso, Boton, Campo } from "@/components/ui";
import { apiCliente } from "@/lib/api/cliente";
import { mensajeDeError } from "@/lib/api/errores";

export function FormularioAntropometria({ pacienteId }: { pacienteId: string }) {
  const router = useRouter();
  const aviso = useRef<HTMLDivElement>(null);
  const [fecha, setFecha] = useState(() => new Date().toISOString().slice(0, 10));
  const [peso, setPeso] = useState("");
  const [talla, setTalla] = useState("");
  const [cintura, setCintura] = useState("");
  const [grasa, setGrasa] = useState("");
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
      await apiCliente(`/api/v1/pacientes/${pacienteId}/antropometria` as never, {
        method: "POST",
        body: JSON.stringify({
          fecha,
          peso_kg: Number(peso),
          talla_cm: Number(talla),
          cintura_cm: cintura ? Number(cintura) : null,
          grasa_pct: grasa ? Number(grasa) : null,
        }),
      });
      setExito("Registro agregado. El IMC lo calcula el servidor.");
      setPeso("");
      setTalla("");
      setCintura("");
      setGrasa("");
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
      <Campo
        id="antropometria-fecha"
        etiqueta="Fecha"
        type="date"
        value={fecha}
        onChange={(evento) => setFecha(evento.target.value)}
        requerido
      />
      <div className="pagina__rejilla">
        <Campo
          id="antropometria-peso"
          etiqueta="Peso (kg)"
          type="number"
          inputMode="decimal"
          min="1"
          step="0.1"
          value={peso}
          onChange={(evento) => setPeso(evento.target.value)}
          requerido
        />
        <Campo
          id="antropometria-talla"
          etiqueta="Talla (cm)"
          type="number"
          inputMode="decimal"
          min="30"
          step="0.1"
          value={talla}
          onChange={(evento) => setTalla(evento.target.value)}
          requerido
        />
        <Campo
          id="antropometria-cintura"
          etiqueta="Cintura (cm)"
          type="number"
          inputMode="decimal"
          min="1"
          step="0.1"
          value={cintura}
          onChange={(evento) => setCintura(evento.target.value)}
        />
        <Campo
          id="antropometria-grasa"
          etiqueta="Grasa corporal (%)"
          type="number"
          inputMode="decimal"
          min="0"
          max="100"
          step="0.1"
          value={grasa}
          onChange={(evento) => setGrasa(evento.target.value)}
        />
      </div>
      {error ? (
        <div ref={aviso} tabIndex={-1}>
          <Aviso tono="peligro" titulo="No pudimos guardar el registro">
            {error}
          </Aviso>
        </div>
      ) : null}
      {exito ? <Aviso tono="exito" titulo="Registro guardado">{exito}</Aviso> : null}
      <div className="formulario__acciones">
        <Boton type="submit" cargando={enviando}>Agregar registro</Boton>
      </div>
    </form>
  );
}
