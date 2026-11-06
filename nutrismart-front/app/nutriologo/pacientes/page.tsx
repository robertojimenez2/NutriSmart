import Link from "next/link";

import { Aviso } from "@/components/ui";
import { apiServidor } from "@/lib/api/servidor";
import type { PaginaPacientes } from "@/lib/api/tipos";

const TAMANO = 12;

export default async function PacientesPage({
  searchParams,
}: {
  searchParams: Promise<{ page?: string; q?: string }>;
}) {
  const { page, q } = await searchParams;
  const actual = Math.max(1, Number(page) || 1);
  const consulta = new URLSearchParams({
    page: String(actual),
    size: String(TAMANO),
  });
  if (q) consulta.set("busqueda", q);
  const datos = await apiServidor<PaginaPacientes>(
    `/api/v1/pacientes?${consulta}` as never,
  );
  const paginas = Math.max(1, Math.ceil(datos.total / TAMANO));
  const sufijo = q ? `&q=${encodeURIComponent(q)}` : "";

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Consulta</p>
          <h1 className="t-h1">Pacientes</h1>
        </div>
        <Link className="boton" href="/nutriologo/pacientes/invitar">
          Invitar paciente
        </Link>
      </div>

      <form className="filtros" method="get">
        <label className="campo">
          <span className="campo__etiqueta">Buscar</span>
          <input
            className="entrada"
            name="q"
            defaultValue={q ?? ""}
            placeholder="Nombre o correo"
          />
        </label>
        <button className="boton boton--secundario" type="submit">
          Buscar
        </button>
      </form>

      {datos.items.length === 0 ? (
        <Aviso tono="info" titulo="Sin pacientes">
          {q
            ? "No hay pacientes que coincidan con la búsqueda."
            : "Todavía no tienes pacientes vinculados. Envía una invitación para empezar."}
        </Aviso>
      ) : (
        <div className="pagina__rejilla">
          {datos.items.map((paciente) => (
            <Link
              className="panel panel--enlace"
              href={`/nutriologo/pacientes/${paciente.id}`}
              key={paciente.id}
            >
              <div className="panel__cabecera">
                <h2 className="t-h2">
                  {paciente.nombre} {paciente.apellidos}
                </h2>
                <p className="t-pequeno">{paciente.correo}</p>
              </div>
              <div className="panel__cuerpo">
                <p className="t-pequeno">
                  Vínculo: {paciente.estado_vinculo}. Alta:{" "}
                  {new Intl.DateTimeFormat("es-MX", {
                    dateStyle: "medium",
                  }).format(new Date(paciente.creado_en))}
                </p>
              </div>
            </Link>
          ))}
        </div>
      )}

      {paginas > 1 ? (
        <nav className="paginacion" aria-label="Paginación">
          {actual > 1 ? (
            <Link className="boton boton--terciario" href={`?page=${actual - 1}${sufijo}`}>
              Anterior
            </Link>
          ) : null}
          <span className="t-pequeno">Página {actual} de {paginas}</span>
          {actual < paginas ? (
            <Link className="boton boton--terciario" href={`?page=${actual + 1}${sufijo}`}>
              Siguiente
            </Link>
          ) : null}
        </nav>
      ) : null}
    </div>
  );
}
