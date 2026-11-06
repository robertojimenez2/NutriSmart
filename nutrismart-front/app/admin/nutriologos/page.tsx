import Link from "next/link";

import { AccionesNutriologo } from "@/components/admin/AccionesNutriologo";
import { Aviso, InsigniaEstado } from "@/components/ui";
import { apiServidor } from "@/lib/api/servidor";
import type { PaginaNutriologos } from "@/lib/api/tipos";

const TAMANO = 12;

export default async function NutriologosPage({
  searchParams,
}: {
  searchParams: Promise<{ page?: string; q?: string; estado?: string }>;
}) {
  const { page, q, estado } = await searchParams;
  const actual = Math.max(1, Number(page) || 1);
  const consulta = new URLSearchParams({
    page: String(actual),
    size: String(TAMANO),
  });
  if (q) consulta.set("busqueda", q);
  if (estado) consulta.set("estado", estado);
  const datos = await apiServidor<PaginaNutriologos>(
    `/api/v1/admin/nutriologos?${consulta}` as never,
  );
  const paginas = Math.max(1, Math.ceil(datos.total / TAMANO));
  const sufijo = `${q ? `&q=${encodeURIComponent(q)}` : ""}${estado ? `&estado=${estado}` : ""}`;

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Administración</p>
          <h1 className="t-h1">Nutriólogos</h1>
        </div>
        <p className="t-pequeno">{datos.total} cuentas</p>
      </div>

      <form className="filtros" method="get">
        <label className="campo">
          <span className="campo__etiqueta">Buscar</span>
          <input
            className="entrada"
            name="q"
            defaultValue={q ?? ""}
            placeholder="Nombre, correo o cédula"
          />
        </label>
        <label className="campo">
          <span className="campo__etiqueta">Estado</span>
          <select className="selector" name="estado" defaultValue={estado ?? ""}>
            <option value="">Todos</option>
            <option value="pendiente">Pendiente</option>
            <option value="activo">Activo</option>
            <option value="suspendido">Suspendido</option>
            <option value="rechazado">Rechazado</option>
          </select>
        </label>
        <button className="boton boton--secundario" type="submit">
          Filtrar
        </button>
      </form>

      {datos.items.length === 0 ? (
        <Aviso tono="info">No hay cuentas con esos filtros.</Aviso>
      ) : (
        <div className="pagina__rejilla">
          {datos.items.map((nutriologo) => (
            <section className="panel" key={nutriologo.id}>
              <div className="panel__cabecera">
                <div className="pagina__cabecera">
                  <div>
                    <h2 className="t-h2">
                      {nutriologo.nombre} {nutriologo.apellidos}
                    </h2>
                    <p className="t-pequeno">{nutriologo.correo}</p>
                  </div>
                  <InsigniaEstado estado={nutriologo.estado} />
                </div>
              </div>
              <div className="panel__cuerpo">
                <dl className="datos-lista">
                  <div className="dato">
                    <dt>Cédula</dt>
                    <dd>{nutriologo.cedula_profesional ?? "Sin registro"}</dd>
                  </div>
                  <div className="dato">
                    <dt>Teléfono</dt>
                    <dd>{nutriologo.telefono ?? "Sin registro"}</dd>
                  </div>
                </dl>
                {nutriologo.estado === "pendiente" ? (
                  <Link
                    className="boton boton--secundario boton--pequeno"
                    href="/admin/solicitudes"
                  >
                    Revisar solicitud
                  </Link>
                ) : nutriologo.estado === "activo" ||
                  nutriologo.estado === "suspendido" ? (
                  <AccionesNutriologo
                    id={nutriologo.id}
                    estado={nutriologo.estado}
                  />
                ) : null}
              </div>
            </section>
          ))}
        </div>
      )}

      {paginas > 1 ? (
        <nav className="paginacion" aria-label="Paginación">
          {actual > 1 ? (
            <Link
              className="boton boton--terciario"
              href={`?page=${actual - 1}${sufijo}`}
            >
              Anterior
            </Link>
          ) : null}
          <span className="t-pequeno">Página {actual} de {paginas}</span>
          {actual < paginas ? (
            <Link
              className="boton boton--terciario"
              href={`?page=${actual + 1}${sufijo}`}
            >
              Siguiente
            </Link>
          ) : null}
        </nav>
      ) : null}
    </div>
  );
}
