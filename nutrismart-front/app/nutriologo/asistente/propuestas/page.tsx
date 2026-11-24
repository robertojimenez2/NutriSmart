import Link from "next/link";

import { PropuestasAsistente } from "@/components/asistente/PropuestasAsistente";
import { apiServidor } from "@/lib/api/servidor";
import type {
  Paciente,
  Pagina,
  PaginaPropuestas,
} from "@/lib/api/tipos";

export default async function PropuestasAsistentePage({
  searchParams,
}: {
  searchParams: Promise<{ propuesta?: string }>;
}) {
  const { propuesta } = await searchParams;
  const [propuestas, pacientes] = await Promise.all([
    apiServidor<PaginaPropuestas>(
      "/api/v1/asistente/propuestas?size=100" as never,
    ),
    apiServidor<Pagina<Paciente>>("/api/v1/pacientes?size=100" as never),
  ]);

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Asistente</p>
          <h1 className="t-h1">Propuestas pendientes</h1>
        </div>
        <div className="formulario__acciones">
          <Link className="boton" href="/nutriologo/asistente/chat">
            Volver al chat
          </Link>
          <Link
            className="boton boton--terciario"
            href="/nutriologo/asistente/memoria"
          >
            Memoria
          </Link>
        </div>
      </div>

      <PropuestasAsistente
        iniciales={propuestas}
        pacientes={pacientes.items}
        seleccionadaId={propuesta}
      />
    </div>
  );
}
