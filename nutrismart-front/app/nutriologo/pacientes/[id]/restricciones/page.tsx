import { EditorRestricciones } from "@/components/nutriologo/EditorRestricciones";
import { Aviso } from "@/components/ui";
import { apiServidor } from "@/lib/api/servidor";
import type { RestriccionPaciente } from "@/lib/api/tipos";

export default async function RestriccionesPacientePage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const restricciones = await apiServidor<RestriccionPaciente[]>(
    `/api/v1/pacientes/${id}/restricciones` as never,
  );

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Paciente</p>
          <h1 className="t-h1">Restricciones nutrimentales</h1>
        </div>
      </div>

      <Aviso tono="info" titulo="Límites definidos por ti, sin recomendaciones automáticas">
        Configura el mínimo y el máximo de cada nutrimento que quieras vigilar.
        Las restricciones estrictas impiden asignar un menú cuando el total
        incumple el límite o no existe el dato; las no estrictas solo muestran
        la advertencia. El sistema no interpreta ni sugiere metas clínicas.
      </Aviso>

      <section className="panel">
        <div className="panel__cabecera">
          <h2 className="t-h2">Restricciones configuradas</h2>
          <p className="t-pequeno">
            La evaluación usa los totales efectivos del menú, incluidos los
            ajustes manuales.
          </p>
        </div>
        <div className="panel__cuerpo">
          <EditorRestricciones
            pacienteId={id}
            restriccionesIniciales={restricciones}
          />
        </div>
      </section>
    </div>
  );
}
