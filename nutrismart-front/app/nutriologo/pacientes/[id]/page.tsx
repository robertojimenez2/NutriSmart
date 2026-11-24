import Link from "next/link";

import { Aviso, InsigniaEstado } from "@/components/ui";
import { apiServidor } from "@/lib/api/servidor";
import type { Paciente } from "@/lib/api/tipos";

function dato(valor: string | null): string {
  return valor ?? "Sin dato";
}

export default async function ResumenPacientePage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const paciente = await apiServidor<Paciente>(
    `/api/v1/pacientes/${id}` as never,
  );

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Paciente</p>
          <h1 className="t-h1">
            {paciente.nombre} {paciente.apellidos}
          </h1>
        </div>
        <InsigniaEstado
          estado={
            paciente.estado_vinculo === "activo"
              ? "activo"
              : paciente.estado_vinculo === "revocado"
                ? "revocado"
                : "pendiente"
          }
        />
      </div>

      <div className="pagina__rejilla">
        <section className="panel">
          <div className="panel__cabecera">
            <h2 className="t-h2">Datos generales</h2>
          </div>
          <div className="panel__cuerpo">
            <dl className="datos-lista">
              <div className="dato"><dt>Correo</dt><dd>{paciente.correo}</dd></div>
              <div className="dato"><dt>Nacimiento</dt><dd>{dato(paciente.fecha_nacimiento)}</dd></div>
              <div className="dato"><dt>Sexo</dt><dd>{dato(paciente.sexo)}</dd></div>
              <div className="dato"><dt>Teléfono</dt><dd>{dato(paciente.telefono)}</dd></div>
            </dl>
          </div>
        </section>
        <section className="panel">
          <div className="panel__cabecera">
            <h2 className="t-h2">Accesos rápidos</h2>
          </div>
          <div className="panel__cuerpo formulario__acciones">
            <Link className="boton boton--secundario" href={`/nutriologo/pacientes/${id}/datos`}>
              Antropometría
            </Link>
            <Link className="boton boton--secundario" href={`/nutriologo/pacientes/${id}/laboratorios`}>
              Laboratorios
            </Link>
            <Link className="boton boton--secundario" href={`/nutriologo/pacientes/${id}/menus`}>
              Menús asignados
            </Link>
            <Link className="boton boton--secundario" href={`/nutriologo/pacientes/${id}/evolucion`}>
              Evolución
            </Link>
            <Link className="boton boton--secundario" href={`/nutriologo/pacientes/${id}/restricciones`}>
              Restricciones
            </Link>
          </div>
        </section>
      </div>

      {paciente.estado_vinculo !== "activo" ? (
        <Aviso tono="advertencia" titulo="Vínculo no activo">
          El paciente debe aceptar la invitación para que el vínculo esté
          activo. No se muestran datos clínicos nuevos mientras tanto.
        </Aviso>
      ) : null}
    </div>
  );
}
