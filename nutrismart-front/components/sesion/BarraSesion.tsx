"use client";

import { useEffect } from "react";

import type { Usuario } from "@/lib/api/tipos";
import { cerrarSesion } from "@/lib/api/auth";
import { BotonTema } from "@/components/ui";
import { BotonSalir } from "./BotonSalir";

const ETIQUETA_ROL: Record<Usuario["rol"], string> = {
  nutriologo: "Nutriólogo",
  paciente: "Paciente",
  admin: "Administración",
};

export function BarraSesion({
  usuario,
  expiraSesion,
}: {
  usuario: Usuario;
  expiraSesion: number;
}) {
  useEffect(() => {
    let redirigiendo = false;
    let temporizador: number | undefined;

    function finalizarSesion() {
      if (redirigiendo) return;
      redirigiendo = true;
      void cerrarSesion()
        .catch((error: unknown) => {
          console.error("No se pudo cerrar la sesión expirada.", error);
        })
        .finally(() => {
          window.location.replace("/login?motivo=sesion-expirada");
        });
    }

    function verificarExpiracion() {
      if (temporizador !== undefined) window.clearTimeout(temporizador);
      const restante = expiraSesion - Date.now();
      if (restante <= 0) {
        finalizarSesion();
        return;
      }
      temporizador = window.setTimeout(finalizarSesion, restante);
    }

    verificarExpiracion();
    window.addEventListener("focus", verificarExpiracion);
    document.addEventListener("visibilitychange", verificarExpiracion);

    return () => {
      if (temporizador !== undefined) window.clearTimeout(temporizador);
      window.removeEventListener("focus", verificarExpiracion);
      document.removeEventListener("visibilitychange", verificarExpiracion);
    };
  }, [expiraSesion]);

  return (
    <header className="sesion">
      <p className="sesion__identidad">
        <span className="sesion__marca">NutriSmart</span>
        <span className="sesion__rol">{ETIQUETA_ROL[usuario.rol]}</span>
        <span className="sesion__correo">{usuario.correo}</span>
      </p>
      <BotonSalir>
        <BotonTema />
      </BotonSalir>
    </header>
  );
}
