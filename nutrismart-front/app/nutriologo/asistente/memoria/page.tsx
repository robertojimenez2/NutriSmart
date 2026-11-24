import Link from "next/link";

import { MemoriaAsistente } from "@/components/asistente/MemoriaAsistente";
import { apiServidor } from "@/lib/api/servidor";
import type { Paciente, Pagina, PaginaMemoria } from "@/lib/api/tipos";

export default async function MemoriaAsistentePage() {
  const [memoria, pacientes] = await Promise.all([
    apiServidor<PaginaMemoria>("/api/v1/asistente/memoria?size=100" as never),
    apiServidor<Pagina<Paciente>>("/api/v1/pacientes?size=100" as never),
  ]);

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Asistente</p>
          <h1 className="t-h1">Memoria revisable</h1>
        </div>
        <div className="formulario__acciones">
          <Link className="boton" href="/nutriologo/asistente/chat">
            Volver al chat
          </Link>
          <Link
            className="boton boton--secundario"
            href="/nutriologo/asistente/propuestas"
          >
            Propuestas
          </Link>
        </div>
      </div>
      <MemoriaAsistente
        iniciales={memoria}
        pacientes={pacientes.items.filter(
          (paciente) => paciente.estado_vinculo === "activo",
        )}
      />
    </div>
  );
}
