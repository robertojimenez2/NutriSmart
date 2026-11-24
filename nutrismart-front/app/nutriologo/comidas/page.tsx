import Link from "next/link";
import { connection } from "next/server";

import { Aviso } from "@/components/ui";
import { apiServidor } from "@/lib/api/servidor";
import type { ComidaGuardada, Pagina } from "@/lib/api/tipos";

export default async function ComidasPage({
  searchParams,
}: {
  searchParams: Promise<{ page?: string }>;
}) {
  await connection();
  const { page } = await searchParams;
  const actual = Math.max(1, Number(page) || 1);
  const datos = await apiServidor<Pagina<ComidaGuardada>>(
    `/api/v1/comidas?page=${actual}&size=12` as never,
  );
  const paginas = Math.max(1, Math.ceil(datos.total / 12));

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Planeación</p>
          <h1 className="t-h1">Mis comidas</h1>
        </div>
        <Link className="boton" href="/nutriologo/comidas/nueva">
          Nueva comida
        </Link>
      </div>
      <Aviso tono="info">
        Guarda comidas completas con sus platillos e ingredientes para
        reutilizarlas en tus menús sin capturarlas de nuevo.
      </Aviso>

      {datos.items.length === 0 ? (
        <Aviso tono="info" titulo="Sin comidas guardadas">
          Crea una comida desde cero o guarda una comida desde el editor de un
          menú.
        </Aviso>
      ) : (
        <div className="pagina__rejilla">
          {datos.items.map((comida) => {
            const alimentos = comida.platillos.reduce(
              (total, platillo) => total + platillo.ingredientes.length,
              0,
            );
            return (
              <Link
                className="panel panel--enlace"
                href={`/nutriologo/comidas/${comida.id}`}
                key={comida.id}
              >
                <div className="panel__cabecera">
                  <h2 className="t-h2">{comida.nombre}</h2>
                  <p className="t-pequeno">
                    {comida.platillos.length}{" "}
                    {comida.platillos.length === 1 ? "platillo" : "platillos"} ·{" "}
                    {alimentos} {alimentos === 1 ? "alimento" : "alimentos"}
                  </p>
                </div>
                <div className="panel__cuerpo">
                  <p className="t-pequeno">
                    Actualizada{" "}
                    {new Intl.DateTimeFormat("es-MX", {
                      dateStyle: "medium",
                    }).format(new Date(comida.actualizado_en))}
                  </p>
                </div>
              </Link>
            );
          })}
        </div>
      )}

      {paginas > 1 ? (
        <nav className="paginacion" aria-label="Paginación">
          {actual > 1 ? (
            <Link className="boton boton--terciario" href={`?page=${actual - 1}`}>
              Anterior
            </Link>
          ) : null}
          <span className="t-pequeno">
            Página {actual} de {paginas}
          </span>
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
