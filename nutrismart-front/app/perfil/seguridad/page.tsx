import type { Metadata } from "next";

import { FormularioSeguridad } from "./FormularioSeguridad";

export const metadata: Metadata = {
  title: "Seguridad",
};

export default function SeguridadPage() {
  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Perfil</p>
          <h1 className="t-h1">Seguridad</h1>
        </div>
      </div>
      <section className="panel" aria-labelledby="contrasena-titulo">
        <div className="panel__cabecera">
          <h2 className="t-h2" id="contrasena-titulo">
            Cambiar contraseña
          </h2>
          <p className="t-pequeno">
            Al guardar, cerramos las demás sesiones de tu cuenta. Tendrás que
            entrar de nuevo.
          </p>
        </div>
        <div className="panel__cuerpo">
          <FormularioSeguridad />
        </div>
      </section>
    </div>
  );
}
