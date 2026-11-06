"use client";

import { useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";

import { Aviso, Boton, Campo } from "@/components/ui";
import { apiCliente } from "@/lib/api/cliente";
import { mensajeDeError } from "@/lib/api/errores";

export function AccionesCambio({ id }: { id: string }) {
  const router = useRouter();
  const aviso = useRef<HTMLDivElement>(null);
  const [rechazando, setRechazando] = useState(false);
  const [motivo, setMotivo] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  async function resolver(accion: "aprobar" | "rechazar", cuerpo?: object) {
    setEnviando(true);
    setError(null);
    try {
      await apiCliente<void>(
        `/api/v1/admin/solicitudes-cambio/${id}/${accion}` as never,
        {
          method: "POST",
          ...(cuerpo ? { body: JSON.stringify(cuerpo) } : {}),
        },
      );
      router.refresh();
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
      setEnviando(false);
    }
  }

  function rechazar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    void resolver("rechazar", { motivo });
  }

  return (
    <div className="formulario">
      <div className="formulario__acciones">
        <Boton
          tamano="pequeno"
          cargando={enviando}
          onClick={() => void resolver("aprobar")}
        >
          Aprobar
        </Boton>
        <Boton
          tamano="pequeno"
          variante="secundario"
          onClick={() => setRechazando((valor) => !valor)}
        >
          {rechazando ? "Cancelar" : "Rechazar"}
        </Boton>
      </div>
      {rechazando ? (
        <form className="formulario" onSubmit={rechazar}>
          <Campo
            id={`motivo-cambio-${id}`}
            etiqueta="Motivo del rechazo"
            value={motivo}
            onChange={(evento) => setMotivo(evento.target.value)}
            requerido
          />
          <Boton type="submit" variante="peligro" tamano="pequeno" cargando={enviando}>
            Confirmar rechazo
          </Boton>
        </form>
      ) : null}
      {error ? (
        <div ref={aviso} tabIndex={-1}>
          <Aviso tono="peligro" titulo="No se pudo resolver">
            {error}
          </Aviso>
        </div>
      ) : null}
    </div>
  );
}
