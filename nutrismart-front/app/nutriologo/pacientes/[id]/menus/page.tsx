import Link from "next/link";

import { ExportarPlan } from "@/components/menus/ExportarPlan";
import { Aviso } from "@/components/ui";
import { apiServidor } from "@/lib/api/servidor";
import type { AsignacionMenu, Pagina } from "@/lib/api/tipos";

function nombreMenu(snapshot: Record<string, unknown>): string {
  const nombre = snapshot.nombre;
  return typeof nombre === "string" && nombre.trim() ? nombre : "Menú sin nombre";
}

function tipoMenu(snapshot: Record<string, unknown>): string | null {
  const tipo = snapshot.tipo;
  if (tipo === "ciclico") {
    const ciclo = snapshot.ciclo_dias;
    return typeof ciclo === "number" ? `Cíclico de ${ciclo} días` : "Cíclico";
  }
  return typeof tipo === "string" ? tipo : null;
}

function versionMenu(snapshot: Record<string, unknown>): number | null {
  const version = snapshot.version;
  return typeof version === "number" ? version : null;
}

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
          {datos.items.map((asignacion) => {
            const tipo = tipoMenu(asignacion.snapshot);
            const version = versionMenu(asignacion.snapshot);
            return (
              <div key={asignacion.id}>
                <Link
                  className="panel panel--enlace"
                  href={`/nutriologo/menus/${asignacion.menu_id}`}
                >
                  <div className="panel__cabecera">
                    <h2 className="t-h2">{nombreMenu(asignacion.snapshot)}</h2>
                    <p className="t-pequeno">
                      {tipo ?? "Sin tipo"}
                      {version !== null ? ` · versión ${version}` : ""}
                    </p>
                  </div>
                  <div className="panel__cuerpo">
                    <p className="t-pequeno">
                      Desde {asignacion.fecha_inicio} ·{" "}
                      {asignacion.fecha_fin
                        ? `Hasta ${asignacion.fecha_fin}`
                        : "Sin fecha de fin"}
                    </p>
                    <p className="t-pequeno">
                      Asignado{" "}
                      {new Intl.DateTimeFormat("es-MX", {
                        dateStyle: "medium",
                      }).format(new Date(asignacion.asignado_en))}
                    </p>
                  </div>
                </Link>
                <ExportarPlan
                  urlBase={`/api/gateway/api/v1/pacientes/${id}/menus/${asignacion.id}/exportar`}
                  nombre={nombreMenu(asignacion.snapshot)}
                />
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
