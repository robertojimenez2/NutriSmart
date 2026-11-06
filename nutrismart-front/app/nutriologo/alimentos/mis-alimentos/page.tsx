import Link from "next/link";

import { FormularioAlimentoPropio } from "@/components/nutriologo/FormularioAlimentoPropio";
import { ListaAlimentos } from "@/components/nutriologo/ListaAlimentos";
import { Aviso } from "@/components/ui";
import { apiServidor } from "@/lib/api/servidor";
import type { Alimento, Pagina } from "@/lib/api/tipos";

export default async function MisAlimentosPage({
  searchParams,
}: {
  searchParams: Promise<{ q?: string; page?: string }>;
}) {
  const { q, page } = await searchParams;
  const actual = Math.max(1, Number(page) || 1);
  const consulta = new URLSearchParams({
    page: String(actual),
    size: "12",
    alcance: "propios",
  });
  if (q) consulta.set("q", q);
  const datos = await apiServidor<Pagina<Alimento>>(
    `/api/v1/alimentos?${consulta}` as never,
  );

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Alimentos</p>
          <h1 className="t-h1">Mis alimentos</h1>
        </div>
        <Link className="boton boton--secundario" href="/nutriologo/alimentos/catalogo">
          Catálogo global
        </Link>
      </div>
      <Aviso tono="info">
        Los alimentos propios se usan en tus menús sin modificar el catálogo
        global.
      </Aviso>

      <details className="panel">
        <summary className="panel__cabecera">
          <span className="t-h2">Nuevo alimento propio</span>
        </summary>
        <div className="panel__cuerpo">
          <FormularioAlimentoPropio />
        </div>
      </details>

      <ListaAlimentos datos={datos} />
    </div>
  );
}
