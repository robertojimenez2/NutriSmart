import { PanelInicio } from "@/components/nutriologo/PanelInicio";
import { apiServidor } from "@/lib/api/servidor";
import type {
  ComidaGuardada,
  Menu,
  NutriologoPerfil,
  Paciente,
  Pagina,
  PaginaPropuestas,
} from "@/lib/api/tipos";

export default async function InicioNutriologoPage() {
  const [perfil, pacientes, menus, comidas, propuestas] = await Promise.all([
    apiServidor<NutriologoPerfil>("/api/v1/nutriologo/perfil"),
    apiServidor<Pagina<Paciente>>("/api/v1/pacientes?size=100" as never),
    apiServidor<Pagina<Menu>>("/api/v1/menus?size=5" as never),
    apiServidor<Pagina<ComidaGuardada>>("/api/v1/comidas?size=1" as never),
    apiServidor<PaginaPropuestas>(
      "/api/v1/asistente/propuestas?estado=pendiente&size=5" as never,
    ),
  ]);

  return (
    <PanelInicio
      perfil={perfil}
      pacientes={pacientes}
      menus={menus}
      comidasTotal={comidas.total}
      propuestas={propuestas}
    />
  );
}
