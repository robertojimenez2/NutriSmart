import Link from "next/link";

import { ExportarPlan } from "@/components/menus/ExportarPlan";
import { Aviso } from "@/components/ui";
import { apiServidor } from "@/lib/api/servidor";
import type { Menu, Pagina } from "@/lib/api/tipos";

function etiquetaTipo(menu: Menu): string {
  if (menu.tipo === "ciclico") {
    return menu.ciclo_dias
      ? `Cíclico de ${menu.ciclo_dias} días`
      : "Cíclico";
  }
  return menu.tipo === "semanal" ? "Semanal" : "Diario";
}

export default async function ExportarPage() {
  const datos = await apiServidor<Pagina<Menu>>(
    "/api/v1/menus?size=100" as never,
  );

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Archivos</p>
          <h1 className="t-h1">Exportar planes</h1>
        </div>
        <Link className="boton boton--secundario" href="/nutriologo/menus">
          Gestionar menús
        </Link>
      </div>

      <Aviso tono="info" titulo="PDF, Excel y CSV">
        Cada archivo incluye el plan de comidas, los cálculos por día y los
        totales del menú. Para imprimir el plan que ya recibió un paciente,
        abre sus menús asignados y descarga la copia entregada.
      </Aviso>

      {datos.items.length === 0 ? (
        <Aviso tono="info">
          Todavía no tienes menús para exportar. Crea uno en{" "}
          <Link href="/nutriologo/menus">Menús</Link>.
        </Aviso>
      ) : (
        <div className="pagina__rejilla">
          {datos.items.map((menu) => (
            <article className="panel" key={menu.id}>
              <div className="panel__cabecera">
                <h2 className="t-h2">{menu.nombre}</h2>
                <p className="t-pequeno">
                  {etiquetaTipo(menu)} · versión {menu.version} ·{" "}
                  {menu.estado === "calculado"
                    ? "Calculado"
                    : menu.estado === "borrador"
                      ? "Borrador"
                      : "Archivado"}
                </p>
              </div>
              <div className="panel__cuerpo">
                <ExportarPlan
                  urlBase={`/api/gateway/api/v1/menus/${menu.id}/exportar`}
                  nombre={menu.nombre}
                />
                <Link
                  className="boton boton--terciario"
                  href={`/nutriologo/menus/${menu.id}`}
                >
                  Abrir menú
                </Link>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
