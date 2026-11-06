import type { Metadata } from "next";

import { MarcoAcceso } from "@/components/acceso/MarcoAcceso";
import { FormularioRecuperar } from "./FormularioRecuperar";

export const metadata: Metadata = {
  title: "Recuperar contraseña",
};

export default function RecuperarContrasenaPage() {
  return (
    <MarcoAcceso
      titulo="Recuperar contraseña"
      descripcion="Escribe el correo de tu cuenta. Por seguridad, la respuesta es la misma exista o no una cuenta con ese correo."
    >
      <FormularioRecuperar />
    </MarcoAcceso>
  );
}
