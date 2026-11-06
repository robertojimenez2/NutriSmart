import { redirect } from "next/navigation";

import { PerfilNutriologo } from "@/components/perfil/PerfilNutriologo";
import { Aviso } from "@/components/ui";
import { apiServidor } from "@/lib/api/servidor";
import type {
  NutriologoPerfil,
  PaginaSolicitudesCambio,
} from "@/lib/api/tipos";
import { INICIO_POR_ROL } from "@/lib/auth/constantes";
import { requerirAutenticado } from "@/lib/auth/session";

export default async function DatosPage() {
  const usuario = await requerirAutenticado();

  if (usuario.rol === "paciente") {
    redirect("/paciente/mis-datos");
  }

  if (usuario.rol === "admin") {
    return (
      <div className="pagina">
        <div className="pagina__cabecera">
          <div>
            <p className="t-micro">Perfil</p>
            <h1 className="t-h1">Cuenta de administración</h1>
          </div>
        </div>
        <Aviso tono="info">
          La cuenta de administración no tiene perfil de contacto propio en esta
          fase. Sus tareas están en la zona de administración.
        </Aviso>
        <a className="boton boton--secundario" href={INICIO_POR_ROL.admin}>
          Ir a administración
        </a>
      </div>
    );
  }

  const perfil = await apiServidor<NutriologoPerfil>(
    "/api/v1/nutriologo/perfil",
  );
  const solicitudes = await apiServidor<PaginaSolicitudesCambio>(
    "/api/v1/nutriologo/solicitudes-cambio",
  );

  return (
    <PerfilNutriologo
      perfil={perfil}
      solicitudes={solicitudes.items}
    />
  );
}
