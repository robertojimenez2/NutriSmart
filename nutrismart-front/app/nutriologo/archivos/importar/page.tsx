import Link from "next/link";

import { ImportadorMenus } from "@/components/importaciones/ImportadorMenus";
import { Aviso } from "@/components/ui";
import { apiServidor } from "@/lib/api/servidor";
import type { PaginaImportaciones } from "@/lib/api/tipos";

export default async function ImportarPage() {
  const datos = await apiServidor<PaginaImportaciones>(
    "/api/v1/importaciones?size=10" as never,
  );

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Archivos</p>
          <h1 className="t-h1">Importar menús</h1>
        </div>
        <Link className="boton boton--secundario" href="/nutriologo/menus">
          Gestionar menús
        </Link>
      </div>

      <Aviso tono="info" titulo="Carga masiva con revisión">
        Cada fila se valida contra tu catálogo de alimentos. Si alguna fila
        tiene un error, no se crea ningún menú: corriges el archivo y lo vuelves
        a cargar. Los menús correctos se crean calculados y con el snapshot de
        nutrientes del momento.
      </Aviso>

      <ImportadorMenus iniciales={datos} />
    </div>
  );
}
