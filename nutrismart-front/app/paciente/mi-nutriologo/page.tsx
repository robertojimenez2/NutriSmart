import { AceptarVinculo, RevocarVinculo } from "@/components/paciente/AccionesVinculo";
import { Aviso, InsigniaEstado } from "@/components/ui";
import { apiServidor } from "@/lib/api/servidor";
import type { AvisoPrivacidad, Consentimiento, Vinculo } from "@/lib/api/tipos";

export default async function MiNutriologoPage() {
  const [vinculo, aviso, consentimientos] = await Promise.all([
    apiServidor<Vinculo>("/api/v1/pacientes/me/vinculo"),
    apiServidor<AvisoPrivacidad>("/api/v1/pacientes/me/consentimientos/aviso-vigente"),
    apiServidor<Consentimiento[]>("/api/v1/pacientes/me/consentimientos"),
  ]);

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Mi cuenta</p>
          <h1 className="t-h1">Mi nutriólogo</h1>
        </div>
        <InsigniaEstado
          estado={
            vinculo.estado_vinculo === "activo"
              ? "activo"
              : vinculo.estado_vinculo === "pendiente"
                ? "pendiente"
                : vinculo.estado_vinculo === "revocado"
                  ? "revocado"
                  : "pendiente"
          }
        />
      </div>

      <section className="panel">
        <div className="panel__cabecera">
          <h2 className="t-h2">Vínculo</h2>
        </div>
        <div className="panel__cuerpo">
          <p>
            {vinculo.nutriologo_nombre
              ? `Nutriólogo: ${vinculo.nutriologo_nombre}`
              : "Todavía no hay un nutriólogo vinculado."}
          </p>
          {vinculo.estado_vinculo === "pendiente" && vinculo.nutriologo_nombre ? (
            <AceptarVinculo avisoVersion={aviso.version} nutriologo={vinculo.nutriologo_nombre} />
          ) : null}
          {vinculo.estado_vinculo === "activo" ? <RevocarVinculo /> : null}
          {vinculo.estado_vinculo === "revocado" ? (
            <Aviso tono="advertencia">
              Revocaste el vínculo. Si quieres volver, pide a tu nutriólogo una
              nueva invitación.
            </Aviso>
          ) : null}
        </div>
      </section>

      <section className="panel">
        <div className="panel__cabecera">
          <h2 className="t-h2">Aviso de privacidad vigente</h2>
          <p className="t-pequeno">Versión {aviso.version}</p>
        </div>
        <div className="panel__cuerpo">
          <div style={{ whiteSpace: "pre-wrap" }}>{aviso.texto}</div>
          <p className="t-micro">SHA-256: {aviso.sha256}</p>
        </div>
      </section>

      <section className="panel">
        <div className="panel__cabecera">
          <h2 className="t-h2">Consentimientos</h2>
        </div>
        <div className="panel__cuerpo">
          {consentimientos.length === 0 ? (
            <Aviso tono="info">Aún no has aceptado un aviso de privacidad.</Aviso>
          ) : (
            <ul className="lista-solicitudes">
              {consentimientos.map((consentimiento) => (
                <li key={consentimiento.id}>
                  <span>Aviso {consentimiento.aviso_version}</span>
                  <InsigniaEstado estado={consentimiento.revocado_en ? "revocado" : "activo"} />
                  <span className="t-pequeno">
                    {consentimiento.revocado_en ? "Revocado" : "Aceptado"}{" "}
                    {new Intl.DateTimeFormat("es-MX", { dateStyle: "medium" }).format(
                      new Date(consentimiento.revocado_en ?? consentimiento.aceptado_en),
                    )}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </section>
    </div>
  );
}
