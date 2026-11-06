import type { Metadata } from "next";
import { Suspense } from "react";

import { MarcoAcceso } from "@/components/acceso/MarcoAcceso";
import { Esqueleto } from "@/components/ui";
import { FormularioRestablecer } from "./FormularioRestablecer";

export const metadata: Metadata = {
  title: "Restablecer contraseña",
};

export default function RestablecerContrasenaPage() {
  return (
    <MarcoAcceso
      titulo="Restablecer contraseña"
      descripcion="Elige una contraseña nueva para tu cuenta. El enlace se usa una sola vez y se limpia de la dirección al abrirlo."
    >
      <Suspense
        fallback={
          <div className="acceso__formulario" aria-busy="true">
            <Esqueleto forma="fila" />
            <Esqueleto forma="fila" />
            <Esqueleto forma="fila" alto="44px" />
          </div>
        }
      >
        <FormularioRestablecer />
      </Suspense>
    </MarcoAcceso>
  );
}
