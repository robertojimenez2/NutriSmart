import Link from "next/link";

import { EditorComidaGuardada } from "@/components/nutriologo/EditorComidaGuardada";

export default function NuevaComidaPage() {
  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Comidas</p>
          <h1 className="t-h1">Nueva comida</h1>
        </div>
        <Link className="boton boton--terciario" href="/nutriologo/comidas">
          Volver
        </Link>
      </div>
      <section className="panel">
        <div className="panel__cabecera">
          <p className="t-pequeno">
            La comida quedará disponible para insertarla en cualquier menú.
          </p>
        </div>
        <div className="panel__cuerpo">
          <EditorComidaGuardada />
        </div>
      </section>
    </div>
  );
}
