import type { Metadata } from "next";
import Link from "next/link";

import { Aviso } from "@/components/ui";
import { requerirAutenticado } from "@/lib/auth/session";

export const metadata: Metadata = {
  title: "Privacidad",
};

export default async function PrivacidadPage() {
  const usuario = await requerirAutenticado();

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Perfil</p>
          <h1 className="t-h1">Privacidad</h1>
        </div>
      </div>

      <Aviso tono="clinico">
        NutriSmart trata datos de salud sensibles. No compartas expedientes ni
        capturas fuera de los canales de tu consultorio.
      </Aviso>

      <section className="panel" aria-labelledby="cuenta-privacidad">
        <div className="panel__cabecera">
          <h2 className="t-h2" id="cuenta-privacidad">
            Tu cuenta
          </h2>
        </div>
        <div className="panel__cuerpo">
          <dl className="datos-lista">
            <div className="dato">
              <dt>Correo</dt>
              <dd>{usuario.correo}</dd>
            </div>
            <div className="dato">
              <dt>Rol</dt>
              <dd>{usuario.rol}</dd>
            </div>
            <div className="dato">
              <dt>Estado</dt>
              <dd>{usuario.estado}</dd>
            </div>
          </dl>
          {usuario.rol === "paciente" ? (
            <p className="t-pequeno">
              El aviso vigente y tus consentimientos están en{" "}
              <Link href="/paciente/mi-nutriologo">Mi nutriólogo</Link>.
            </p>
          ) : (
            <p className="t-pequeno">
              El aviso de privacidad se presenta en el flujo de consentimiento
              del paciente. Esta pantalla no sustituye ese aviso.
            </p>
          )}
        </div>
      </section>
    </div>
  );
}
