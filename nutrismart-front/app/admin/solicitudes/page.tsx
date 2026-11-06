import Link from "next/link";

import { AccionesSolicitud } from "@/components/admin/AccionesSolicitud";
import { Aviso, InsigniaEstado } from "@/components/ui";
import { apiServidor } from "@/lib/api/servidor";
import type { PaginaNutriologos } from "@/lib/api/tipos";

const TAMANO = 10;

function fecha(valor: string | null): string {
  if (!valor) return "Sin fecha";
  return new Intl.DateTimeFormat("es-MX", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(valor));
}

export default async function SolicitudesPage({
  searchParams,
}: {
  searchParams: Promise<{ page?: string }>;
}) {
  const { page } = await searchParams;
  const actual = Math.max(1, Number(page) || 1);
  const datos = await apiServidor<PaginaNutriologos>(
    `/api/v1/admin/solicitudes?page=${actual}&size=${TAMANO}` as never,
  );
  const paginas = Math.max(1, Math.ceil(datos.total / TAMANO));

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Administración</p>
          <h1 className="t-h1">Solicitudes de alta</h1>
        </div>
        <p className="t-pequeno">{datos.total} solicitudes pendientes</p>
      </div>

      {datos.items.length === 0 ? (
        <Aviso tono="exito" titulo="Sin solicitudes pendientes">
          No hay cuentas de nutriólogo esperando revisión.
        </Aviso>
      ) : (
        datos.items.map((solicitud) => (
          <section className="panel" key={solicitud.id}>
            <div className="panel__cabecera">
              <div className="pagina__cabecera">
                <div>
                  <h2 className="t-h2">
                    {solicitud.nombre} {solicitud.apellidos}
                  </h2>
                  <p className="t-pequeno">{solicitud.correo}</p>
                </div>
                <InsigniaEstado estado={solicitud.estado} />
              </div>
            </div>
            <div className="panel__cuerpo">
              <dl className="datos-lista">
                <div className="dato">
                  <dt>Cédula</dt>
                  <dd>{solicitud.cedula_profesional ?? "Sin registro"}</dd>
                </div>
                <div className="dato">
                  <dt>Teléfono</dt>
                  <dd>{solicitud.telefono ?? "Sin registro"}</dd>
                </div>
                <div className="dato">
                  <dt>Registro</dt>
                  <dd>{fecha(solicitud.creado_en)}</dd>
                </div>
              </dl>
              <AccionesSolicitud id={solicitud.id} />
            </div>
          </section>
        ))
      )}

      {paginas > 1 ? (
        <nav className="paginacion" aria-label="Paginación">
          {actual > 1 ? (
            <Link className="boton boton--terciario" href={`?page=${actual - 1}`}>
              Anterior
            </Link>
          ) : null}
          <span className="t-pequeno">Página {actual} de {paginas}</span>
          {actual < paginas ? (
            <Link className="boton boton--terciario" href={`?page=${actual + 1}`}>
              Siguiente
            </Link>
          ) : null}
        </nav>
      ) : null}
    </div>
  );
}
