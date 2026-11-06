import type { Metadata } from "next";

import { MarcoAcceso } from "@/components/acceso/MarcoAcceso";
import { FormularioRegistro } from "./FormularioRegistro";

export const metadata: Metadata = {
  title: "Solicitar cuenta de nutriólogo",
};

export default function RegistroNutriologoPage() {
  return (
    <MarcoAcceso
      titulo="Solicitar cuenta de nutriólogo"
      descripcion="Cuéntanos quién eres. Administración revisa cada solicitud antes de habilitar el acceso a expedientes y menús."
    >
      <FormularioRegistro />
    </MarcoAcceso>
  );
}
