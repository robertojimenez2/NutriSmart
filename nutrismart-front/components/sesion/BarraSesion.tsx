import type { Usuario } from "@/lib/api/tipos";
import { BotonSalir } from "./BotonSalir";

const ETIQUETA_ROL: Record<Usuario["rol"], string> = {
  nutriologo: "Nutriólogo",
  paciente: "Paciente",
  admin: "Administración",
};

export function BarraSesion({ usuario }: { usuario: Usuario }) {
  return (
    <header className="sesion">
      <p className="sesion__identidad">
        <span className="sesion__marca">NutriSmart</span>
        <span className="sesion__rol">{ETIQUETA_ROL[usuario.rol]}</span>
        <span className="sesion__correo">{usuario.correo}</span>
      </p>
      <BotonSalir />
    </header>
  );
}
