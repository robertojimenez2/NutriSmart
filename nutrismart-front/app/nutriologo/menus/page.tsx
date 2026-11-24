import Link from "next/link";

import { Aviso, InsigniaEstado } from "@/components/ui";
import { apiServidor } from "@/lib/api/servidor";
import type { Menu, Pagina } from "@/lib/api/tipos";

function etiquetaTipo(menu: Menu): string {
  if (menu.tipo === "ciclico") {
    const dias = menu.ciclo_dias ?? menu.estructura.dias.length;
    return `Cíclico de ${dias} días`;
  }
  return menu.tipo === "semanal" ? "Semanal" : "Diario";
}

export default async function MenusPage({
  searchParams,
}: {
  searchParams: Promise<{ page?: string }>;
}) {
  const { page } = await searchParams;
  const actual = Math.max(1, Number(page) || 1);
  const datos = await apiServidor<Pagina<Menu>>(
    `/api/v1/menus?page=${actual}&size=10` as never,
  );
  const paginas = Math.max(1, Math.ceil(datos.total / 12));

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Planeación</p>
          <h1 className="t-h1">Menús</h1>
        </div>
        <div className="formulario__acciones">
          <Link className="boton" href="/nutriologo/menus/generar">
            Generar menú
          </Link>
          <Link
            className="boton boton--secundario"
            href="/nutriologo/menus/nuevo"
          >
            Nuevo menú
          </Link>
        </div>
      </div>

      {datos.items.length === 0 ? (
        <Aviso tono="info" titulo="Sin menús">
          Crea el primer menú para empezar a agregar comidas y calcularlo.
        </Aviso>
      ) : (
        <div className="pagina__rejilla">
          {datos.items.map((menu) => (
            <Link
              className="panel panel--enlace"
              href={`/nutriologo/menus/${menu.id}`}
              key={menu.id}
            >
              <div className="panel__cabecera">
                <div className="pagina__cabecera">
                  <h2 className="t-h2">{menu.nombre}</h2>
                  <InsigniaEstado estado={menu.estado} />
                </div>
                <p className="t-pequeno">
                  {etiquetaTipo(menu)} · versión {menu.version}
                </p>
              </div>
              <div className="panel__cuerpo">
                <p className="t-pequeno">
                  {menu.descripcion ?? "Sin descripción"}
                </p>
                <p className="t-pequeno">
                  {menu.calculado_version === menu.version
                    ? "Cálculo vigente"
                    : "Sin cálculo vigente"}
                  {menu.ajustado ? " · con ajustes manuales" : ""}
                </p>
              </div>
            </Link>
          ))}
        </div>
      )}

      {paginas > 1 ? (
        <nav className="paginacion" aria-label="Paginación">
          {actual > 1 ? (
            <Link
              className="boton boton--terciario"
              href={`?page=${actual - 1}`}
            >
              Anterior
            </Link>
          ) : null}
          <span className="t-pequeno">
            Página {actual} de {paginas}
          </span>
          {actual < paginas ? (
            <Link
              className="boton boton--terciario"
              href={`?page=${actual + 1}`}
            >
              Siguiente
            </Link>
          ) : null}
        </nav>
      ) : null}
    </div>
  );
}
