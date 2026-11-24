import Link from "next/link";

import { AsistenteChat } from "@/components/asistente/AsistenteChat";
import { apiServidor } from "@/lib/api/servidor";
import type {
  Paciente,
  Pagina,
  PaginaConversaciones,
} from "@/lib/api/tipos";

export default async function ChatAsistentePage() {
  const [conversaciones, pacientes] = await Promise.all([
    apiServidor<PaginaConversaciones>(
      "/api/v1/asistente/conversaciones?size=50" as never,
    ),
    apiServidor<Pagina<Paciente>>("/api/v1/pacientes?size=100" as never),
  ]);

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Asistente</p>
          <h1 className="t-h1">Chat de apoyo</h1>
        </div>
        <div className="formulario__acciones">
          <Link
            className="boton boton--secundario"
            href="/nutriologo/asistente/propuestas"
          >
            Propuestas
          </Link>
          <Link
            className="boton boton--terciario"
            href="/nutriologo/asistente/memoria"
          >
            Memoria
          </Link>
        </div>
      </div>

      <AsistenteChat
        iniciales={conversaciones}
        pacientes={pacientes.items.filter(
          (paciente) => paciente.estado_vinculo === "activo",
        )}
      />
    </div>
  );
}
