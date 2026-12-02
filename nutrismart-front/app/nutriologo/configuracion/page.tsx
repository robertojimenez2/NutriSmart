import type { Metadata } from "next";
import Link from "next/link";

import { PerfilNutriologo } from "@/components/perfil/PerfilNutriologo";
import { InsigniaEstado, SelectorTema } from "@/components/ui";
import { apiServidor } from "@/lib/api/servidor";
import type {
  NutriologoPerfil,
  PaginaSolicitudesCambio,
} from "@/lib/api/tipos";

export const metadata: Metadata = {
  title: "Configuración",
};

export default async function ConfiguracionPage() {
  const [perfil, solicitudes] = await Promise.all([
    apiServidor<NutriologoPerfil>("/api/v1/nutriologo/perfil"),
    apiServidor<PaginaSolicitudesCambio>(
      "/api/v1/nutriologo/solicitudes-cambio",
    ),
  ]);

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Cuenta</p>
          <h1 className="t-h1">Configuración</h1>
        </div>
        <InsigniaEstado estado={perfil.estado} />
      </div>

      <div className="pagina__rejilla">
        <section className="panel" aria-labelledby="apariencia-titulo">
          <div className="panel__cabecera">
            <h2 className="t-h2" id="apariencia-titulo">
              Apariencia
            </h2>
            <p className="t-pequeno">
              El tema se guarda en este navegador y no cambia tus datos de
              cuenta.
            </p>
          </div>
          <div className="panel__cuerpo">
            <SelectorTema />
          </div>
        </section>

        <section className="panel" aria-labelledby="accesos-titulo">
          <div className="panel__cabecera">
            <h2 className="t-h2" id="accesos-titulo">
              Seguridad y privacidad
            </h2>
            <p className="t-pequeno">
              La contraseña y el aviso de privacidad se administran en su propia
              pantalla.
            </p>
          </div>
          <div className="panel__cuerpo">
            <dl className="datos-lista">
              <div className="dato">
                <dt>Correo</dt>
                <dd>{perfil.correo}</dd>
              </div>
              <div className="dato">
                <dt>Rol</dt>
                <dd>Nutriólogo</dd>
              </div>
            </dl>
            <div className="formulario__acciones">
              <Link className="boton boton--secundario" href="/perfil/seguridad">
                Cambiar contraseña
              </Link>
              <Link className="boton boton--terciario" href="/perfil/privacidad">
                Ver privacidad
              </Link>
            </div>
          </div>
        </section>
      </div>

      <PerfilNutriologo
        perfil={perfil}
        solicitudes={solicitudes.items}
        ocultarCabecera
      />
    </div>
  );
}
