import { FormularioInvitacion } from "@/components/nutriologo/FormularioInvitacion";
import { Aviso, InsigniaEstado } from "@/components/ui";
import { apiServidor } from "@/lib/api/servidor";
import type { Invitacion, Pagina } from "@/lib/api/tipos";

export default async function InvitarPacientePage() {
  const datos = await apiServidor<Pagina<Invitacion>>(
    "/api/v1/invitaciones?size=20" as never,
  );

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Pacientes</p>
          <h1 className="t-h1">Invitar paciente</h1>
        </div>
      </div>

      <section className="panel">
        <div className="panel__cabecera">
          <h2 className="t-h2">Nueva invitación</h2>
          <p className="t-pequeno">
            La invitación no vincula al paciente hasta que él la acepte.
          </p>
        </div>
        <div className="panel__cuerpo">
          <FormularioInvitacion />
        </div>
      </section>

      <section className="panel">
        <div className="panel__cabecera">
          <h2 className="t-h2">Invitaciones recientes</h2>
        </div>
        <div className="panel__cuerpo">
          {datos.items.length === 0 ? (
            <Aviso tono="info">Todavía no has enviado invitaciones.</Aviso>
          ) : (
            <ul className="lista-solicitudes">
              {datos.items.map((invitacion) => (
                <li key={invitacion.id}>
                  <span>{invitacion.correo}</span>
                  <InsigniaEstado
                    estado={
                      invitacion.estado === "aceptada"
                        ? "activo"
                        : invitacion.estado === "pendiente"
                          ? "pendiente"
                          : invitacion.estado === "expirada"
                            ? "suspendido"
                            : "revocado"
                    }
                  />
                  <span className="t-pequeno">
                    Expira {new Intl.DateTimeFormat("es-MX", { dateStyle: "medium" }).format(new Date(invitacion.expira_en))}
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
