import Link from "next/link";

import { IconoNav } from "@/components/navegacion/iconos";
import { Aviso, EstadoVacio, InsigniaEstado } from "@/components/ui";
import type {
  Menu,
  NutriologoPerfil,
  Paciente,
  Pagina,
  PaginaPropuestas,
} from "@/lib/api/tipos";

import { TarjetaResumen } from "./TarjetaResumen";

type Props = {
  perfil: NutriologoPerfil;
  pacientes: Pagina<Paciente>;
  menus: Pagina<Menu>;
  comidasTotal: number;
  propuestas: PaginaPropuestas;
};

const formatoFechaCorta = new Intl.DateTimeFormat("es-MX", {
  day: "2-digit",
  month: "short",
});

function fechaCorta(valor: string): string {
  const fecha = new Date(valor);
  return Number.isNaN(fecha.getTime()) ? valor : formatoFechaCorta.format(fecha);
}

function iniciales(nombre: string, apellidos: string): string {
  const primera = nombre.trim().charAt(0);
  const segunda = apellidos.trim().charAt(0);
  return `${primera}${segunda}`.toUpperCase() || "?";
}

function etiquetaTipo(menu: Menu): string {
  if (menu.tipo === "ciclico") {
    const dias = menu.ciclo_dias ?? menu.estructura.dias.length;
    return `Cíclico de ${dias} días`;
  }
  return menu.tipo === "semanal" ? "Semanal" : "Diario";
}

export function PanelInicio({
  perfil,
  pacientes,
  menus,
  comidasTotal,
  propuestas,
}: Props) {
  const pacientesRecientes = [...pacientes.items]
    .sort(
      (a, b) =>
        new Date(b.creado_en).getTime() - new Date(a.creado_en).getTime(),
    )
    .slice(0, 5);
  const menusRecientes = menus.items.slice(0, 5);
  const propuestasPendientes = propuestas.items.slice(0, 3);
  const sinPacientes = pacientes.total === 0;
  const sinMenus = menus.total === 0;
  const hayTareas =
    propuestas.total > 0 || sinPacientes || sinMenus;

  return (
    <div className="pagina pagina--ancha">
      <div className="pagina__cabecera dashboard-cabecera">
        <div>
          <p className="t-micro">Panel</p>
          <h1 className="t-h1">Hola, {perfil.nombre}</h1>
          <p className="t-pequeno">Resumen de tu consulta</p>
        </div>
        <div className="formulario__acciones dashboard-cabecera__acciones">
          <Link className="boton boton--secundario" href="/nutriologo/menus/generar">
            Generar menú
          </Link>
          <Link className="boton" href="/nutriologo/pacientes/invitar">
            Invitar paciente
          </Link>
        </div>
      </div>

      <section className="rejilla-kpi" aria-label="Resumen de la consulta">
        <TarjetaResumen
          icono="pacientes"
          etiqueta="Pacientes"
          valor={pacientes.total}
          detalle="con vínculo activo"
          href="/nutriologo/pacientes"
        />
        <TarjetaResumen
          icono="menus"
          etiqueta="Menús"
          valor={menus.total}
          detalle="en tu biblioteca"
          href="/nutriologo/menus"
        />
        <TarjetaResumen
          icono="comidas"
          etiqueta="Comidas"
          valor={comidasTotal}
          detalle="listas para reutilizar"
          href="/nutriologo/comidas"
        />
        <TarjetaResumen
          icono="propuestas"
          etiqueta="Propuestas"
          valor={propuestas.total}
          detalle={propuestas.total > 0 ? "por revisar" : "sin pendientes"}
          href="/nutriologo/asistente/propuestas"
          atencion={propuestas.total > 0}
        />
      </section>

      <div className="dashboard-grid">
        <div className="dashboard-col">
          <section className="panel">
            <div className="panel__cabecera">
              <div className="panel__titulo-fila">
                <h2 className="t-h2">Pacientes recientes</h2>
                <Link
                  className="boton boton--terciario boton--pequeno"
                  href="/nutriologo/pacientes"
                >
                  Ver todos
                </Link>
              </div>
            </div>
            <div className="panel__cuerpo">
              {pacientesRecientes.length === 0 ? (
                <EstadoVacio
                  titulo="Aún no tienes pacientes"
                  descripcion="Invita a tu primer paciente para comenzar a dar seguimiento."
                  accion={
                    <Link
                      className="boton"
                      href="/nutriologo/pacientes/invitar"
                    >
                      Invitar paciente
                    </Link>
                  }
                />
              ) : (
                <ul className="dashboard-lista">
                  {pacientesRecientes.map((paciente) => (
                    <li key={paciente.id}>
                      <Link
                        className="dashboard-fila"
                        href={`/nutriologo/pacientes/${paciente.id}`}
                      >
                        <span className="avatar-iniciales" aria-hidden="true">
                          {iniciales(paciente.nombre, paciente.apellidos)}
                        </span>
                        <span className="dashboard-fila__principal">
                          <span className="dashboard-fila__titulo">
                            {paciente.nombre} {paciente.apellidos}
                          </span>
                          <span className="dashboard-fila__meta">
                            {paciente.correo}
                          </span>
                        </span>
                        <span className="dashboard-fila__lado">
                          {fechaCorta(paciente.creado_en)}
                        </span>
                      </Link>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </section>

          <section className="panel">
            <div className="panel__cabecera">
              <div className="panel__titulo-fila">
                <h2 className="t-h2">Menús recientes</h2>
                <Link
                  className="boton boton--terciario boton--pequeno"
                  href="/nutriologo/menus"
                >
                  Ver todos
                </Link>
              </div>
            </div>
            <div className="panel__cuerpo">
              {menusRecientes.length === 0 ? (
                <EstadoVacio
                  titulo="Sin menús todavía"
                  descripcion="Crea un menú desde cero o genera uno a partir de las restricciones de un paciente."
                  accion={
                    <Link className="boton" href="/nutriologo/menus/nuevo">
                      Nuevo menú
                    </Link>
                  }
                />
              ) : (
                <ul className="dashboard-lista">
                  {menusRecientes.map((menu) => (
                    <li key={menu.id}>
                      <Link
                        className="dashboard-fila"
                        href={`/nutriologo/menus/${menu.id}`}
                      >
                        <span className="dashboard-fila__principal">
                          <span className="dashboard-fila__titulo">
                            {menu.nombre}
                          </span>
                          <span className="dashboard-fila__meta">
                            {etiquetaTipo(menu)} · {fechaCorta(menu.actualizado_en)}
                          </span>
                        </span>
                        <InsigniaEstado estado={menu.estado} />
                      </Link>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </section>
        </div>

        <div className="dashboard-col">
          <section className="panel">
            <div className="panel__cabecera">
              <h2 className="t-h2">Requieren tu atención</h2>
            </div>
            <div className="panel__cuerpo">
              {hayTareas ? (
                <ul className="dashboard-lista">
                  {propuestasPendientes.map((propuesta) => (
                    <li key={propuesta.id}>
                      <Link
                        className="dashboard-fila"
                        href={`/nutriologo/asistente/propuestas?propuesta=${propuesta.id}`}
                      >
                        <span className="dashboard-fila__principal">
                          <span className="dashboard-fila__titulo">
                            {propuesta.titulo}
                          </span>
                          <span className="dashboard-fila__meta">
                            {propuesta.resumen}
                          </span>
                        </span>
                        <span className="dashboard-fila__lado">
                          {fechaCorta(propuesta.creado_en)}
                        </span>
                      </Link>
                    </li>
                  ))}
                  {sinPacientes ? (
                    <li>
                      <Link
                        className="dashboard-fila"
                        href="/nutriologo/pacientes/invitar"
                      >
                        <span className="dashboard-fila__principal">
                          <span className="dashboard-fila__titulo">
                            Invita a tu primer paciente
                          </span>
                          <span className="dashboard-fila__meta">
                            Aún no tienes pacientes vinculados.
                          </span>
                        </span>
                        <span className="dashboard-fila__lado">Invitar</span>
                      </Link>
                    </li>
                  ) : null}
                  {sinMenus ? (
                    <li>
                      <Link
                        className="dashboard-fila"
                        href="/nutriologo/menus/nuevo"
                      >
                        <span className="dashboard-fila__principal">
                          <span className="dashboard-fila__titulo">
                            Crea tu primer menú
                          </span>
                          <span className="dashboard-fila__meta">
                            Todavía no hay menús en tu biblioteca.
                          </span>
                        </span>
                        <span className="dashboard-fila__lado">Crear</span>
                      </Link>
                    </li>
                  ) : null}
                </ul>
              ) : (
                <Aviso tono="exito" titulo="Todo al día">
                  No tienes propuestas pendientes ni tareas por resolver.
                </Aviso>
              )}
              {propuestas.total > propuestasPendientes.length ? (
                <Link
                  className="boton boton--terciario boton--pequeno dashboard-enlace-panel"
                  href="/nutriologo/asistente/propuestas"
                >
                  Ver todas las propuestas ({propuestas.total})
                </Link>
              ) : null}
            </div>
          </section>

          <section className="panel">
            <div className="panel__cabecera">
              <h2 className="t-h2">Accesos rápidos</h2>
            </div>
            <div className="panel__cuerpo">
              <div className="accesos-rapidos">
                <Link
                  className="acceso-rapido"
                  href="/nutriologo/pacientes/invitar"
                >
                  <IconoNav nombre="pacientes" tamano={18} />
                  <span>Invitar paciente</span>
                </Link>
                <Link
                  className="acceso-rapido"
                  href="/nutriologo/menus/nuevo"
                >
                  <IconoNav nombre="menus" tamano={18} />
                  <span>Nuevo menú</span>
                </Link>
                <Link
                  className="acceso-rapido"
                  href="/nutriologo/comidas/nueva"
                >
                  <IconoNav nombre="comidas" tamano={18} />
                  <span>Nueva comida</span>
                </Link>
                <Link
                  className="acceso-rapido"
                  href="/nutriologo/asistente/chat"
                >
                  <IconoNav nombre="chat" tamano={18} />
                  <span>Abrir asistente</span>
                </Link>
              </div>
            </div>
          </section>
        </div>
      </div>

      <Aviso tono="info" titulo="Apoyo a la decisión">
        Los cálculos y las propuestas del asistente son apoyo a la decisión; la
        responsabilidad clínica es del nutriólogo.
      </Aviso>
    </div>
  );
}
