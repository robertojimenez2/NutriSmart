import { Aviso } from "@/components/ui";
import { apiServidor } from "@/lib/api/servidor";
import type { AsignacionMenu, Pagina } from "@/lib/api/tipos";

export default async function MenusPacientePage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const datos = await apiServidor<Pagina<AsignacionMenu>>(
    `/api/v1/pacientes/${id}/menus?size=50` as never,
  );

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Paciente</p>
          <h1 className="t-h1">Menús asignados</h1>
        </div>
      </div>
      {datos.items.length === 0 ? (
        <Aviso tono="info">Este paciente todavía no tiene menús asignados.</Aviso>
      ) : (
        <div className="pagina__rejilla">
          {datos.items.map((asignacion) => (
            <article className="panel" key={asignacion.id}>
              <div className="panel__cabecera">
                <h2 className="t-h2">Desde {asignacion.fecha_inicio}</h2>
                <p className="t-pequeno">
                  {asignacion.fecha_fin ? `Hasta ${asignacion.fecha_fin}` : "Sin fecha de fin"}
                </p>
              </div>
              <div className="panel__cuerpo">
                <p className="t-pequeno">
                  Asignado {new Intl.DateTimeFormat("es-MX", { dateStyle: "medium" }).format(
                    new Date(asignacion.asignado_en),
                  )}
                </p>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
