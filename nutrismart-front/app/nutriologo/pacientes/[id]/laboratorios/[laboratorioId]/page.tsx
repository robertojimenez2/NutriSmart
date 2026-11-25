import Link from "next/link";

import { Aviso, InsigniaEstado } from "@/components/ui";
import { apiServidor } from "@/lib/api/servidor";
import { formatearNumero } from "@/lib/formato";
import type {
  Laboratorio,
  LaboratorioDetalle,
  Pagina,
} from "@/lib/api/tipos";

function fechaLarga(fecha: string): string {
  return new Intl.DateTimeFormat("es-MX", {
    dateStyle: "long",
    timeZone: "UTC",
  }).format(new Date(`${fecha}T12:00:00Z`));
}

export default async function LaboratorioDetallePage({
  params,
}: {
  params: Promise<{ id: string; laboratorioId: string }>;
}) {
  const { id, laboratorioId } = await params;
  const [laboratorio, estudios] = await Promise.all([
    apiServidor<LaboratorioDetalle>(
      `/api/v1/pacientes/${id}/laboratorios/${laboratorioId}` as never,
    ),
    apiServidor<Pagina<Laboratorio>>(
      `/api/v1/pacientes/${id}/laboratorios?size=100` as never,
    ),
  ]);
  const cronologia = [...estudios.items].sort((a, b) =>
    b.fecha.localeCompare(a.fecha),
  );

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Laboratorio</p>
          <h1 className="t-h1">{fechaLarga(laboratorio.fecha)}</h1>
        </div>
        <Link
          className="boton boton--secundario"
          href={`/nutriologo/pacientes/${id}/laboratorios`}
        >
          Volver a laboratorios
        </Link>
      </div>

      {laboratorio.notas ? (
        <section className="panel">
          <div className="panel__cabecera">
            <h2 className="t-h2">Notas</h2>
          </div>
          <div className="panel__cuerpo">
            <p className="t-cuerpo">{laboratorio.notas}</p>
          </div>
        </section>
      ) : null}

      <section className="panel">
        <div className="panel__cabecera">
          <h2 className="t-h2">Resultados del estudio</h2>
          <p className="t-pequeno">
            Los valores fuera de referencia se muestran, no se rechazan.
          </p>
        </div>
        <div className="panel__cuerpo">
          <div className="tabla-marco">
            <div className="tabla-scroll">
              <table className="tabla">
                <thead>
                  <tr>
                    <th scope="col">Analito</th>
                    <th scope="col" className="der">
                      Valor
                    </th>
                    <th scope="col">Unidad</th>
                    <th scope="col">Referencia</th>
                  </tr>
                </thead>
                <tbody>
                  {laboratorio.resultados.map((resultado) => (
                    <tr key={resultado.analito_id}>
                      <th scope="row">
                        <span className="t-cuerpo">
                          {resultado.analito_nombre}
                        </span>
                        <span className="t-micro">{resultado.analito_clave}</span>
                      </th>
                      <td className="num">
                        {formatearNumero(resultado.valor)}
                      </td>
                      <td>{resultado.unidad}</td>
                      <td>
                        {resultado.fuera_de_referencia ? (
                          <InsigniaEstado estado="fuera_de_referencia" />
                        ) : (
                          <span className="t-pequeno">Dentro de referencia</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </section>

      <section className="panel">
        <div className="panel__cabecera">
          <h2 className="t-h2">Cronología del paciente</h2>
          <p className="t-pequeno">
            Estudios ordenados por fecha, del más reciente al más antiguo.
          </p>
        </div>
        <div className="panel__cuerpo">
          {cronologia.length === 0 ? (
            <Aviso tono="info">Sin estudios registrados.</Aviso>
          ) : (
            <ol className="lista-solicitudes">
              {cronologia.map((estudio) => {
                const actual = estudio.id === laboratorio.id;
                return (
                  <li key={estudio.id}>
                    <span>
                      <Link
                        href={`/nutriologo/pacientes/${id}/laboratorios/${estudio.id}`}
                      >
                        {actual ? (
                          <strong>{fechaLarga(estudio.fecha)}</strong>
                        ) : (
                          fechaLarga(estudio.fecha)
                        )}
                      </Link>
                      {actual ? " · Este estudio" : ""}
                    </span>
                    <span className="t-pequeno">
                      {estudio.notas || "Sin notas"}
                    </span>
                  </li>
                );
              })}
            </ol>
          )}
        </div>
      </section>
    </div>
  );
}
