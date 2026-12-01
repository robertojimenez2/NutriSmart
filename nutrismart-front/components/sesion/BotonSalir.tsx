"use client";

import { useState, type ReactNode } from "react";
import { useRouter } from "next/navigation";

import { cerrarSesion } from "@/lib/api/auth";
import { mensajeDeError } from "@/lib/api/errores";
import { Boton } from "@/components/ui";

export function BotonSalir({ children }: { children?: ReactNode }) {
  const router = useRouter();
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function salir(): Promise<void> {
    setEnviando(true);
    setError(null);
    try {
      await cerrarSesion();
      router.replace("/login");
      router.refresh();
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      setEnviando(false);
    }
  }

  return (
    <div className="sesion__salir">
      {children}
      <Boton
        variante="terciario"
        tamano="pequeno"
        cargando={enviando}
        onClick={salir}
      >
        Cerrar sesión
      </Boton>
      {error ? (
        <p className="t-micro" role="alert">
          {error}
        </p>
      ) : null}
    </div>
  );
}
