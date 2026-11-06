import Link from "next/link";

import { Aviso } from "@/components/ui";
import { apiServidor } from "@/lib/api/servidor";
import type { Menu, NutriologoPerfil, Paciente, Pagina } from "@/lib/api/tipos";

export default async function InicioNutriologoPage() {
  const [perfil, pacientes, menus] = await Promise.all([
    apiServidor<NutriologoPerfil>("/api/v1/nutriologo/perfil"),
    apiServidor<Pagina<Paciente>>("/api/v1/pacientes?size=1" as never),
    apiServidor<Pagina<Menu>>("/api/v1/menus?size=1" as never),
  ]);

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Consulta</p>
          <h1 className="t-h1">Hola, {perfil.nombre}</h1>
        </div>
      </div>

      <div className="pagina__rejilla">
        <section className="panel">
          <div className="panel__cabecera"><h2 className="t-h2">Pacientes</h2></div>
          <div className="panel__cuerpo">
            <p className="t-display">{pacientes.total}</p>
            <Link className="boton boton--secundario" href="/nutriologo/pacientes">Ver pacientes</Link>
          </div>
        </section>
        <section className="panel">
          <div className="panel__cabecera"><h2 className="t-h2">Menús</h2></div>
          <div className="panel__cuerpo">
            <p className="t-display">{menus.total}</p>
            <Link className="boton boton--secundario" href="/nutriologo/menus">Ver menús</Link>
          </div>
        </section>
      </div>

      <Aviso tono="info" titulo="Siguiente paso">
        Invita a un paciente o revisa tus menús. Los cálculos y propuestas son
        apoyo a la decisión; la responsabilidad clínica es del nutriólogo.
      </Aviso>
    </div>
  );
}
