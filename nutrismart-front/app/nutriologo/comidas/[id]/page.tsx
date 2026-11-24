import Link from "next/link";
import { connection } from "next/server";

import { EditorComidaGuardada } from "@/components/nutriologo/EditorComidaGuardada";
import { apiServidor } from "@/lib/api/servidor";
import type { ComidaGuardada } from "@/lib/api/tipos";

export default async function ComidaDetallePage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  await connection();
  const { id } = await params;
  const comida = await apiServidor<ComidaGuardada>(
    `/api/v1/comidas/${id}` as never,
  );

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Comida guardada</p>
          <h1 className="t-h1">{comida.nombre}</h1>
        </div>
        <Link className="boton boton--terciario" href="/nutriologo/comidas">
          Volver
        </Link>
      </div>
      <section className="panel">
        <div className="panel__cuerpo">
          <EditorComidaGuardada comidaInicial={comida} />
        </div>
      </section>
    </div>
  );
}
