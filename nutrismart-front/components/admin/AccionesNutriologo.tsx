"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

import { Boton } from "@/components/ui";
import { apiCliente } from "@/lib/api/cliente";
import { mensajeDeError } from "@/lib/api/errores";

export function AccionesNutriologo({
  id,
  estado,
}: {
  id: string;
  estado: string;
}) {
  const router = useRouter();
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function cambiar(): Promise<void> {
    setEnviando(true);
    setError(null);
    try {
      const accion = estado === "activo" ? "suspender" : "reactivar";
      await apiCliente<void>(
        `/api/v1/admin/nutriologos/${id}/${accion}` as never,
        { method: "POST" },
      );
      router.refresh();
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      setEnviando(false);
    }
  }

  return (
    <div>
      <Boton
        tamano="pequeno"
        variante={estado === "activo" ? "peligro" : "secundario"}
        cargando={enviando}
        onClick={cambiar}
      >
        {estado === "activo" ? "Suspender" : "Reactivar"}
      </Boton>
      {error ? <p className="t-pequeno" role="alert">{error}</p> : null}
    </div>
  );
}
