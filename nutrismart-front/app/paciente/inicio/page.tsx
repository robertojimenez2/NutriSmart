import Link from "next/link";

import { Aviso, InsigniaEstado } from "@/components/ui";
import { apiServidor } from "@/lib/api/servidor";
import type { MenuPaciente, Paciente, Pagina, Vinculo } from "@/lib/api/tipos";

export default async function InicioPacientePage() {
  const [paciente, menus, vinculo] = await Promise.all([
    apiServidor<Paciente>("/api/v1/pacientes/me"),
    apiServidor<Pagina<MenuPaciente>>("/api/v1/pacientes/me/menus?size=3" as never),
    apiServidor<Vinculo>("/api/v1/pacientes/me/vinculo"),
  ]);

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Mi cuenta</p>
          <h1 className="t-h1">Hola, {paciente.nombre}</h1>
        </div>
        <InsigniaEstado estado={vinculo.estado_vinculo === "activo" ? "activo" : "pendiente"} />
      </div>

      {vinculo.estado_vinculo !== "activo" ? (
        <Aviso tono="advertencia" titulo="Vínculo pendiente">
          Revisa <Link href="/paciente/mi-nutriologo">Mi nutriólogo</Link> para
          aceptar el vínculo y el aviso de privacidad.
        </Aviso>
      ) : null}

      <section className="panel">
        <div className="panel__cabecera">
          <div className="pagina__cabecera">
            <h2 className="t-h2">Mis menús recientes</h2>
            <Link className="boton boton--terciario boton--pequeno" href="/paciente/mis-menus">
              Ver todos
            </Link>
          </div>
        </div>
        <div className="panel__cuerpo">
          {menus.items.length === 0 ? (
            <Aviso tono="info">Todavía no tienes menús asignados.</Aviso>
          ) : (
            <ul className="lista-solicitudes">
              {menus.items.map((menu) => (
                <li key={menu.id}>
                  <Link href={`/paciente/mis-menus/${menu.id}`}>{menu.nombre}</Link>
                  <span className="t-pequeno">
                    {menu.tipo === "ciclico" && menu.ciclo_dias
                      ? `Cíclico de ${menu.ciclo_dias} días · desde ${menu.fecha_inicio}`
                      : `Desde ${menu.fecha_inicio}`}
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
