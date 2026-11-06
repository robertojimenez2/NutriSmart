import Link from "next/link";

import { ListaAlimentos } from "@/components/nutriologo/ListaAlimentos";
import { apiServidor } from "@/lib/api/servidor";
import type { Alimento, Pagina } from "@/lib/api/tipos";

export default async function CatalogoPage({
  searchParams,
}: {
  searchParams: Promise<{ q?: string; grupo?: string; alcance?: string; page?: string }>;
}) {
  const { q, grupo, alcance = "global", page } = await searchParams;
  const actual = Math.max(1, Number(page) || 1);
  const consulta = new URLSearchParams({
    page: String(actual),
    size: "12",
    alcance,
  });
  if (q) consulta.set("q", q);
  if (grupo) consulta.set("grupo", grupo);
  const [datos, grupos] = await Promise.all([
    apiServidor<Pagina<Alimento>>(`/api/v1/alimentos?${consulta}` as never),
    apiServidor<string[]>("/api/v1/alimentos/grupos"),
  ]);
  const paginas = Math.max(1, Math.ceil(datos.total / 12));
  const sufijo = `${q ? `&q=${encodeURIComponent(q)}` : ""}${grupo ? `&grupo=${encodeURIComponent(grupo)}` : ""}&alcance=${alcance}`;

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Alimentos</p>
          <h1 className="t-h1">Catálogo</h1>
        </div>
        <Link className="boton boton--secundario" href="/nutriologo/alimentos/mis-alimentos">
          Mis alimentos
        </Link>
      </div>

      <form className="filtros" method="get">
        <label className="campo">
          <span className="campo__etiqueta">Buscar</span>
          <input className="entrada" name="q" defaultValue={q ?? ""} placeholder="Nombre del alimento" />
        </label>
        <label className="campo">
          <span className="campo__etiqueta">Grupo</span>
          <select className="selector" name="grupo" defaultValue={grupo ?? ""}>
            <option value="">Todos</option>
            {grupos.map((nombre) => (
              <option key={nombre} value={nombre}>{nombre}</option>
            ))}
          </select>
        </label>
        <input type="hidden" name="alcance" value={alcance} />
        <button className="boton boton--secundario" type="submit">Filtrar</button>
      </form>

      <ListaAlimentos datos={datos} />

      {paginas > 1 ? (
        <nav className="paginacion" aria-label="Paginación">
          {actual > 1 ? <Link className="boton boton--terciario" href={`?page=${actual - 1}${sufijo}`}>Anterior</Link> : null}
          <span className="t-pequeno">Página {actual} de {paginas}</span>
          {actual < paginas ? <Link className="boton boton--terciario" href={`?page=${actual + 1}${sufijo}`}>Siguiente</Link> : null}
        </nav>
      ) : null}
    </div>
  );
}
