import Link from "next/link";

import { FormularioGenerarMenu } from "@/components/nutriologo/FormularioGenerarMenu";
import { apiServidor } from "@/lib/api/servidor";
import type { Paciente, Pagina } from "@/lib/api/tipos";

export default async function GenerarMenuPage() {
  const pacientes = await apiServidor<Pagina<Paciente>>(
    "/api/v1/pacientes?size=100" as never,
  );

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Menús</p>
          <h1 className="t-h1">Generar menú</h1>
        </div>
        <Link className="boton boton--terciario" href="/nutriologo/menus">
          Volver
        </Link>
      </div>
      <section className="panel">
        <div className="panel__cabecera">
          <p className="t-pequeno">
            El generador propone porciones a partir de tus alimentos candidatos
            y del objetivo diario. El menú se guarda calculado, no asignado, para
            que lo revises antes de indicarlo al paciente.
          </p>
        </div>
        <div className="panel__cuerpo">
          <FormularioGenerarMenu
            pacientes={pacientes.items.filter(
              (paciente) => paciente.estado_vinculo === "activo",
            )}
          />
        </div>
      </section>
    </div>
  );
}
