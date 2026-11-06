import Link from "next/link";

import { FormularioMenuNuevo } from "@/components/nutriologo/FormularioMenuNuevo";

export default function NuevoMenuPage() {
  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Menús</p>
          <h1 className="t-h1">Nuevo menú</h1>
        </div>
        <Link className="boton boton--terciario" href="/nutriologo/menus">
          Volver
        </Link>
      </div>
      <section className="panel">
        <div className="panel__cabecera">
          <p className="t-pequeno">
            El menú se crea como borrador. El cálculo se ejecuta cuando lo pidas
            desde el detalle.
          </p>
        </div>
        <div className="panel__cuerpo">
          <FormularioMenuNuevo />
        </div>
      </section>
    </div>
  );
}
