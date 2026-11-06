import { FormularioAntropometria } from "@/components/nutriologo/FormularioAntropometria";
import { Aviso } from "@/components/ui";
import { apiServidor } from "@/lib/api/servidor";
import type { Antropometria, Pagina } from "@/lib/api/tipos";

function numero(valor: number | null, unidad: string): string {
  if (valor === null) return "Sin dato";
  return `${valor} ${unidad}`;
}

export default async function DatosPacientePage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const datos = await apiServidor<Pagina<Antropometria>>(
    `/api/v1/pacientes/${id}/antropometria?size=50` as never,
  );

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Paciente</p>
          <h1 className="t-h1">Antropometría</h1>
        </div>
      </div>

      <section className="panel">
        <div className="panel__cabecera">
          <h2 className="t-h2">Nuevo registro</h2>
          <p className="t-pequeno">
            Peso y talla son obligatorios. El IMC mostrado proviene del servidor.
          </p>
        </div>
        <div className="panel__cuerpo">
          <FormularioAntropometria pacienteId={id} />
        </div>
      </section>

      <section className="panel">
        <div className="panel__cabecera">
          <h2 className="t-h2">Historial</h2>
        </div>
        <div className="panel__cuerpo">
          {datos.items.length === 0 ? (
            <Aviso tono="info">Todavía no hay registros antropométricos.</Aviso>
          ) : (
            <div className="tabla-envoltura">
              <table className="tabla">
                <caption className="t-pequeno">Registros más recientes primero</caption>
                <thead>
                  <tr>
                    <th scope="col">Fecha</th>
                    <th scope="col">Peso</th>
                    <th scope="col">Talla</th>
                    <th scope="col">IMC</th>
                    <th scope="col">Cintura</th>
                    <th scope="col">Grasa</th>
                  </tr>
                </thead>
                <tbody>
                  {datos.items.map((registro) => (
                    <tr key={registro.id}>
                      <th scope="row">{registro.fecha}</th>
                      <td>{numero(registro.peso_kg, "kg")}</td>
                      <td>{numero(registro.talla_cm, "cm")}</td>
                      <td>{numero(registro.imc, "kg/m²")}</td>
                      <td>{numero(registro.cintura_cm, "cm")}</td>
                      <td>{numero(registro.grasa_pct, "%")}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
