"use client";

import { useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";

import { Aviso, Boton, Campo } from "@/components/ui";
import { apiCliente } from "@/lib/api/cliente";
import { mensajeDeError } from "@/lib/api/errores";

type Props = { id: string };

export function AccionesSolicitud({ id }: Props) {
  const router = useRouter();
  const aviso = useRef<HTMLDivElement>(null);
  const [rechazando, setRechazando] = useState(false);
  const [motivo, setMotivo] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  async function aprobar(): Promise<void> {
    if (enviando) return;
    setEnviando(true);
    setError(null);
    try {
      await apiCliente<void>(`/api/v1/admin/nutriologos/${id}/aprobar` as never, {
        method: "POST",
      });
      router.refresh();
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
      setEnviando(false);
    }
  }

  async function rechazar(evento: FormEvent<HTMLFormElement>): Promise<void> {
    evento.preventDefault();
    if (enviando) return;
    setEnviando(true);
    setError(null);
    try {
      await apiCliente<void>(
        `/api/v1/admin/nutriologos/${id}/rechazar` as never,
        { method: "POST", body: JSON.stringify({ motivo }) },
      );
      router.refresh();
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
      setEnviando(false);
    }
  }

  return (
    <div className="formulario">
      <div className="formulario__acciones">
        <Boton tamano="pequeno" cargando={enviando} onClick={aprobar}>
          Aprobar
        </Boton>
        <Boton
          tamano="pequeno"
          variante="secundario"
          onClick={() => setRechazando((valor) => !valor)}
        >
          {rechazando ? "Cancelar rechazo" : "Rechazar"}
        </Boton>
      </div>
      {rechazando ? (
        <form className="formulario" onSubmit={rechazar}>
          <Campo
            id={`motivo-${id}`}
            etiqueta="Motivo del rechazo"
            value={motivo}
            onChange={(evento) => setMotivo(evento.target.value)}
            ayuda="El nutriólogo verá este motivo."
            requerido
          />
          <Boton type="submit" variante="peligro" tamano="pequeno" cargando={enviando}>
            Confirmar rechazo
          </Boton>
        </form>
      ) : null}
      {error ? (
        <div ref={aviso} tabIndex={-1}>
          <Aviso tono="peligro" titulo="No se pudo completar la acción">
            {error}
          </Aviso>
        </div>
      ) : null}
    </div>
  );
}
