import Link from "next/link";

import { AccionesAlimentoGlobal } from "@/components/admin/EditorAlimentoGlobal";
import { FormularioAlimentoPropio } from "@/components/nutriologo/FormularioAlimentoPropio";
import { SelectorFuente } from "@/components/nutriologo/SelectorFuente";
import { Aviso } from "@/components/ui";
import { apiServidor } from "@/lib/api/servidor";
import type { Alimento, Pagina } from "@/lib/api/tipos";

function dato(valor: number | null | undefined, unidad: string): string {
  return valor === null || valor === undefined ? "Sin dato" : `${valor} ${unidad}`;
}

function etiquetaFuente(tipo: string): string {
  if (tipo === "usda" || tipo === "usda_fndds") return "USDA";
  if (tipo === "smae") return "SMAE";
  if (tipo === "bam") return "BAM";
  return "Manual";
}

export default async function CatalogoGlobalPage({
  searchParams,
}: {
  searchParams: Promise<{
    q?: string;
    fuente?: string;
    page?: string;
  }>;
}) {
  const { q, fuente, page } = await searchParams;
  const fuenteValida =
    fuente === "usda" || fuente === "smae" || fuente === "bam" ? fuente : null;
  const actual = Math.max(1, Number(page) || 1);
  const consulta = new URLSearchParams({
    page: String(actual),
    size: "12",
    alcance: "global",
  });
  if (q) consulta.set("q", q);
  if (fuenteValida) consulta.set("fuente", fuenteValida);
  const datos = await apiServidor<Pagina<Alimento>>(
    `/api/v1/alimentos?${consulta}` as never,
  );
  const paginas = Math.max(1, Math.ceil(datos.total / 12));
  const parametros = new URLSearchParams();
  if (q) parametros.set("q", q);
  if (fuenteValida) parametros.set("fuente", fuenteValida);
  const sufijo = parametros.toString() ? `&${parametros.toString()}` : "";

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Administración</p>
          <h1 className="t-h1">Catálogo global</h1>
          <p className="t-pequeno">
            Alimentos compartidos disponibles para todos los nutriólogos.
          </p>
        </div>
        <Link className="boton boton--secundario" href="/admin/solicitudes">
          Ir a solicitudes
        </Link>
      </div>

      <Aviso tono="info" titulo="Fuentes del catálogo">
        USDA y BAM son fuentes base. Las filas SMAE activas se validaron de forma
        automática con corrección heurística de decimales OCR; no se consideran
        validación clínica y deben revisarse contra el PDF del SMAE antes de
        usarse en un plan real.
      </Aviso>

      <SelectorFuente valor={fuenteValida} etiqueta="Filtrar por fuente" />

      <form className="filtros" method="get">
        <label className="campo">
          <span className="campo__etiqueta">Buscar en el catálogo global</span>
          <input
            className="entrada"
            name="q"
            defaultValue={q ?? ""}
            placeholder="Nombre del alimento"
          />
        </label>
        {fuenteValida ? <input type="hidden" name="fuente" value={fuenteValida} /> : null}
        <button className="boton boton--secundario" type="submit">
          Filtrar
        </button>
        {q || fuenteValida ? (
          <Link className="boton boton--terciario" href="/admin/catalogo-global">
            Limpiar
          </Link>
        ) : null}
      </form>

      <details className="panel">
        <summary className="panel__cabecera">
          <span className="t-h2">Agregar alimento global</span>
          <span className="t-pequeno">Se crea como fuente manual</span>
        </summary>
        <div className="panel__cuerpo">
          <FormularioAlimentoPropio global />
        </div>
      </details>

      <p className="t-pequeno">
        {datos.total} {datos.total === 1 ? "alimento" : "alimentos"} encontrados
        {fuenteValida ? ` en ${etiquetaFuente(fuenteValida)}` : ""}.
      </p>

      {datos.items.length === 0 ? (
        <Aviso tono="info">No hay alimentos que coincidan con los filtros.</Aviso>
      ) : (
        <div className="pagina__rejilla">
          {datos.items.map((alimento) => (
            <article className="panel" key={alimento.id}>
              <div className="panel__cabecera">
                <h2 className="t-h2">{alimento.nombre}</h2>
                <p className="t-pequeno">
                  {alimento.grupo_smae ?? alimento.categoria_usda ?? "Sin grupo"} ·{" "}
                  {etiquetaFuente(alimento.fuente.tipo)}
                  {alimento.fuente.dataset ? ` · ${alimento.fuente.dataset}` : ""}
                </p>
              </div>
              <div className="panel__cuerpo">
                <p className="t-pequeno">
                  Porción: {alimento.porcion.cantidad_sugerida ?? "Sin dato"}{" "}
                  {alimento.porcion.unidad}
                </p>
                <dl className="datos-lista">
                  <div className="dato">
                    <dt>Energía</dt>
                    <dd>{dato(alimento.macronutrientes.energia_kcal, "kcal")}</dd>
                  </div>
                  <div className="dato">
                    <dt>Proteína</dt>
                    <dd>{dato(alimento.macronutrientes.proteina_g, "g")}</dd>
                  </div>
                  <div className="dato">
                    <dt>Sodio</dt>
                    <dd>{dato(alimento.minerales.sodio_mg, "mg")}</dd>
                  </div>
                  <div className="dato">
                    <dt>Potasio</dt>
                    <dd>{dato(alimento.minerales.potasio_mg, "mg")}</dd>
                  </div>
                </dl>
                {alimento.extra?.muestra_prueba === true ? (
                  <p className="t-pequeno">
                    Muestra de prueba SMAE · requiere revisión clínica.
                  </p>
                ) : alimento.extra?.validacion_automatica === true ? (
                  <p className="t-pequeno">
                    Validación automática SMAE · requiere revisión clínica.
                  </p>
                ) : null}
                <AccionesAlimentoGlobal alimento={alimento} />
              </div>
            </article>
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
          <span className="t-pequeno">
            Página {actual} de {paginas}
          </span>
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
