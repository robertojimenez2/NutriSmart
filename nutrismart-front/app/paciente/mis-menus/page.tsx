import Link from "next/link";

import { Aviso } from "@/components/ui";
import { apiServidor } from "@/lib/api/servidor";
import type { MenuPaciente, Pagina } from "@/lib/api/tipos";

function etiquetaTipo(menu: MenuPaciente): string {
  if (menu.tipo !== "ciclico") return menu.tipo;
  const ciclo = menu.ciclo_dias ? ` de ${menu.ciclo_dias} días` : "";
  const actual = menu.dia_ciclo_actual
    ? ` · día ${menu.dia_ciclo_actual} del ciclo`
    : "";
  return `Cíclico${ciclo}${actual}`;
}

export default async function MisMenusPage({
  searchParams,
}: {
  searchParams: Promise<{ page?: string }>;
}) {
  const { page } = await searchParams;
  const actual = Math.max(1, Number(page) || 1);
  const datos = await apiServidor<Pagina<MenuPaciente>>(
    `/api/v1/pacientes/me/menus?page=${actual}&size=12` as never,
  );
  const paginas = Math.max(1, Math.ceil(datos.total / 12));

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Mi cuenta</p>
          <h1 className="t-h1">Mis menús</h1>
        </div>
      </div>
      {datos.items.length === 0 ? (
        <Aviso tono="info" titulo="Sin menús">
          Cuando tu nutriólogo te asigne un menú, aparecerá aquí como una copia
          fija de lo que recibiste.
        </Aviso>
      ) : (
        <div className="pagina__rejilla">
          {datos.items.map((menu) => (
            <Link className="panel panel--enlace" href={`/paciente/mis-menus/${menu.id}`} key={menu.id}>
              <div className="panel__cabecera">
                <h2 className="t-h2">{menu.nombre}</h2>
                <p className="t-pequeno">
                  {etiquetaTipo(menu)} · desde {menu.fecha_inicio}
                </p>
              </div>
              <div className="panel__cuerpo">
                <p className="t-pequeno">Asignado el {new Intl.DateTimeFormat("es-MX", { dateStyle: "medium" }).format(new Date(menu.asignado_en))}</p>
              </div>
            </Link>
          ))}
        </div>
      )}
      {paginas > 1 ? (
        <nav className="paginacion" aria-label="Paginación">
          {actual > 1 ? <Link className="boton boton--terciario" href={`?page=${actual - 1}`}>Anterior</Link> : null}
          <span className="t-pequeno">Página {actual} de {paginas}</span>
          {actual < paginas ? <Link className="boton boton--terciario" href={`?page=${actual + 1}`}>Siguiente</Link> : null}
        </nav>
      ) : null}
    </div>
  );
}
