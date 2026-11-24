import Link from "next/link";

import { FormularioLaboratorio } from "@/components/nutriologo/FormularioLaboratorio";
import { Aviso } from "@/components/ui";
import { apiServidor } from "@/lib/api/servidor";
import type { Analito, Laboratorio, Pagina } from "@/lib/api/tipos";

export default async function LaboratoriosPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const [labs, analitos] = await Promise.all([
    apiServidor<Pagina<Laboratorio>>(
      `/api/v1/pacientes/${id}/laboratorios?size=50` as never,
    ),
    apiServidor<Pagina<Analito>>("/api/v1/analitos?size=100" as never),
  ]);
  const fechaInicial = new Intl.DateTimeFormat("en-CA", {
    timeZone: "America/Mexico_City",
  }).format(new Date());

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Paciente</p>
          <h1 className="t-h1">Laboratorios</h1>
        </div>
      </div>

      <section className="panel">
        <div className="panel__cabecera">
          <h2 className="t-h2">Nuevo estudio</h2>
          <p className="t-pequeno">
            Registra solo resultados capturados; los faltantes no se convierten
            en cero.
          </p>
        </div>
        <div className="panel__cuerpo">
          <FormularioLaboratorio
            pacienteId={id}
            analitos={analitos.items}
            fechaInicial={fechaInicial}
          />
        </div>
      </section>

      <section className="panel">
        <div className="panel__cabecera">
          <h2 className="t-h2">Estudios capturados</h2>
        </div>
        <div className="panel__cuerpo">
          {labs.items.length === 0 ? (
            <Aviso tono="info">Todavía no hay estudios de laboratorio.</Aviso>
          ) : (
            <ul className="lista-solicitudes">
              {labs.items.map((lab) => (
                <li key={lab.id}>
                  <span>
                    <Link
                      href={`/nutriologo/pacientes/${id}/laboratorios/${lab.id}`}
                    >
                      <strong>{lab.fecha}</strong>
                    </Link>
                    {lab.notas ? ` · ${lab.notas}` : ""}
                  </span>
                  <span className="t-pequeno">
                    Capturado{" "}
                    {new Intl.DateTimeFormat("es-MX", {
                      dateStyle: "medium",
                    }).format(new Date(lab.creado_en))}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </section>
    </div>
  );
}
