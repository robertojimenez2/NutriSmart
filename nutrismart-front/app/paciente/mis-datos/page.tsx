import { FormularioMisDatos } from "@/components/paciente/FormularioMisDatos";
import { apiServidor } from "@/lib/api/servidor";
import type { Paciente } from "@/lib/api/tipos";

export default async function MisDatosPage() {
  const paciente = await apiServidor<Paciente>("/api/v1/pacientes/me");
  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Mi cuenta</p>
          <h1 className="t-h1">Mis datos</h1>
        </div>
      </div>
      <section className="panel">
        <div className="panel__cabecera">
          <p className="t-pequeno">
            Estos datos los usas tú y tu nutriólogo para tu atención. Mantenerlos
            al día mejora el seguimiento.
          </p>
        </div>
        <div className="panel__cuerpo"><FormularioMisDatos paciente={paciente} /></div>
      </section>
    </div>
  );
}
