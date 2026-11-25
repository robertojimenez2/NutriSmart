import { AccionesCambio } from "@/components/admin/AccionesCambio";
import { Aviso, InsigniaEstado } from "@/components/ui";
import { apiServidor } from "@/lib/api/servidor";
import { formatearValor } from "@/lib/formato";
import type { PaginaSolicitudesCambio } from "@/lib/api/tipos";

function textoDatos(datos: Record<string, unknown>): string {
  return Object.entries(datos)
    .map(([campo, valor]) => `${campo}: ${formatearValor(valor)}`)
    .join(" · ");
}

export default async function SolicitudesCambioPage() {
  const datos = await apiServidor<PaginaSolicitudesCambio>(
    "/api/v1/admin/solicitudes-cambio?estado=pendiente" as never,
  );

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Administración</p>
          <h1 className="t-h1">Cambios de datos</h1>
        </div>
        <p className="t-pequeno">{datos.total} solicitudes pendientes</p>
      </div>

      {datos.items.length === 0 ? (
        <Aviso tono="exito" titulo="Sin solicitudes">
          No hay cambios de datos esperando revisión.
        </Aviso>
      ) : (
        datos.items.map((solicitud) => (
          <section className="panel" key={solicitud.id}>
            <div className="panel__cabecera">
              <div className="pagina__cabecera">
                <h2 className="t-h2">Solicitud de cambio</h2>
                <InsigniaEstado estado="pendiente" />
              </div>
            </div>
            <div className="panel__cuerpo">
              <dl className="datos-lista">
                <div className="dato">
                  <dt>Datos pedidos</dt>
                  <dd>{textoDatos(solicitud.datos_solicitados)}</dd>
                </div>
                <div className="dato">
                  <dt>Nutriólogo</dt>
                  <dd>{solicitud.nutriologo_id}</dd>
                </div>
              </dl>
              <AccionesCambio id={solicitud.id} />
            </div>
          </section>
        ))
      )}
    </div>
  );
}
