"use client";

import { useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";

import { Aviso, Boton, Campo, InsigniaEstado } from "@/components/ui";
import { apiCliente } from "@/lib/api/cliente";
import { mensajeDeError } from "@/lib/api/errores";
import type {
  NutriologoPerfil,
  SolicitudCambio,
} from "@/lib/api/tipos";

type Props = {
  perfil: NutriologoPerfil;
  solicitudes: SolicitudCambio[];
  ocultarCabecera?: boolean;
};

const insigniaSolicitud: Record<
  SolicitudCambio["estado"],
  "pendiente" | "activo" | "rechazado"
> = {
  pendiente: "pendiente",
  aprobada: "activo",
  rechazada: "rechazado",
};

function textoDatos(datos: Record<string, unknown>): string {
  return Object.entries(datos)
    .map(([campo, valor]) => `${campo}: ${String(valor)}`)
    .join(" · ");
}

export function PerfilNutriologo({
  perfil,
  solicitudes,
  ocultarCabecera = false,
}: Props) {
  const router = useRouter();
  const avisoContacto = useRef<HTMLDivElement>(null);
  const avisoIdentidad = useRef<HTMLDivElement>(null);
  const [correo, setCorreo] = useState(perfil.correo);
  const [telefono, setTelefono] = useState(perfil.telefono ?? "");
  const [nombre, setNombre] = useState("");
  const [apellidos, setApellidos] = useState("");
  const [cedula, setCedula] = useState("");
  const [errorContacto, setErrorContacto] = useState<string | null>(null);
  const [exitoContacto, setExitoContacto] = useState<string | null>(null);
  const [errorIdentidad, setErrorIdentidad] = useState<string | null>(null);
  const [exitoIdentidad, setExitoIdentidad] = useState<string | null>(null);
  const [guardandoContacto, setGuardandoContacto] = useState(false);
  const [guardandoIdentidad, setGuardandoIdentidad] = useState(false);

  const hayPendiente = solicitudes.some(
    (solicitud) => solicitud.estado === "pendiente",
  );

  async function guardarContacto(
    evento: FormEvent<HTMLFormElement>,
  ): Promise<void> {
    evento.preventDefault();
    if (guardandoContacto) return;
    setGuardandoContacto(true);
    setErrorContacto(null);
    setExitoContacto(null);
    try {
      await apiCliente<NutriologoPerfil>("/api/v1/nutriologo/perfil", {
        method: "PATCH",
        body: JSON.stringify({ correo, telefono: telefono || null }),
      });
      setExitoContacto("Datos de contacto actualizados.");
      router.refresh();
    } catch (fallo) {
      setErrorContacto(mensajeDeError(fallo));
      avisoContacto.current?.focus();
    } finally {
      setGuardandoContacto(false);
    }
  }

  async function solicitarCambio(
    evento: FormEvent<HTMLFormElement>,
  ): Promise<void> {
    evento.preventDefault();
    if (guardandoIdentidad) return;

    const datos = {
      ...(nombre.trim() ? { nombre: nombre.trim() } : {}),
      ...(apellidos.trim() ? { apellidos: apellidos.trim() } : {}),
      ...(cedula.trim() ? { cedula_profesional: cedula.trim() } : {}),
    };
    if (Object.keys(datos).length === 0) {
      setErrorIdentidad("Escribe al menos el dato que quieres corregir.");
      avisoIdentidad.current?.focus();
      return;
    }

    setGuardandoIdentidad(true);
    setErrorIdentidad(null);
    setExitoIdentidad(null);
    try {
      await apiCliente<SolicitudCambio>(
        "/api/v1/nutriologo/solicitudes-cambio",
        { method: "POST", body: JSON.stringify(datos) },
      );
      setExitoIdentidad(
        "Solicitud enviada. Administración revisará el cambio antes de aplicarlo.",
      );
      setNombre("");
      setApellidos("");
      setCedula("");
      router.refresh();
    } catch (fallo) {
      setErrorIdentidad(mensajeDeError(fallo));
      avisoIdentidad.current?.focus();
    } finally {
      setGuardandoIdentidad(false);
    }
  }

  return (
    <div className={ocultarCabecera ? "perfil-configuracion" : "pagina"}>
      {ocultarCabecera ? null : (
        <div className="pagina__cabecera">
          <div>
            <p className="t-micro">Perfil</p>
            <h1 className="t-h1">Datos personales</h1>
          </div>
          <InsigniaEstado estado={perfil.estado} />
        </div>
      )}

      <div className="pagina__rejilla">
        <section className="panel" aria-labelledby="contacto-titulo">
          <div className="panel__cabecera">
            <h2 className="t-h2" id="contacto-titulo">
              Contacto
            </h2>
            <p className="t-pequeno">
              El correo y el teléfono se actualizan directamente.
            </p>
          </div>
          <form className="panel__cuerpo formulario" onSubmit={guardarContacto}>
            <Campo
              id="perfil-correo"
              etiqueta="Correo electrónico"
              type="email"
              value={correo}
              onChange={(evento) => setCorreo(evento.target.value)}
              autoComplete="email"
              inputMode="email"
              requerido
            />
            <Campo
              id="perfil-telefono"
              etiqueta="Teléfono"
              type="tel"
              value={telefono}
              onChange={(evento) => setTelefono(evento.target.value)}
              autoComplete="tel"
              inputMode="tel"
            />
            {errorContacto ? (
              <div ref={avisoContacto} tabIndex={-1}>
                <Aviso tono="peligro" titulo="No pudimos guardar">
                  {errorContacto}
                </Aviso>
              </div>
            ) : null}
            {exitoContacto ? (
              <Aviso tono="exito" titulo="Contacto actualizado">
                {exitoContacto}
              </Aviso>
            ) : null}
            <div className="formulario__acciones">
              <Boton type="submit" cargando={guardandoContacto}>
                Guardar contacto
              </Boton>
            </div>
          </form>
        </section>

        <section className="panel" aria-labelledby="identidad-titulo">
          <div className="panel__cabecera">
            <h2 className="t-h2" id="identidad-titulo">
              Nombre y cédula
            </h2>
            <p className="t-pequeno">
              Estos datos no se editan directo: se piden a administración.
            </p>
          </div>
          <div className="panel__cuerpo">
            <dl className="datos-lista">
              <div className="dato">
                <dt>Nombre</dt>
                <dd>
                  {perfil.nombre} {perfil.apellidos}
                </dd>
              </div>
              <div className="dato">
                <dt>Cédula profesional</dt>
                <dd>{perfil.cedula_profesional ?? "Sin registro"}</dd>
              </div>
            </dl>

            <form className="formulario" onSubmit={solicitarCambio}>
              <Campo
                id="perfil-nombre-nuevo"
                etiqueta="Nuevo nombre"
                value={nombre}
                onChange={(evento) => setNombre(evento.target.value)}
                ayuda="Déjalo vacío si no quieres cambiarlo."
              />
              <Campo
                id="perfil-apellidos-nuevos"
                etiqueta="Nuevos apellidos"
                value={apellidos}
                onChange={(evento) => setApellidos(evento.target.value)}
              />
              <Campo
                id="perfil-cedula-nueva"
                etiqueta="Nueva cédula profesional"
                value={cedula}
                onChange={(evento) => setCedula(evento.target.value)}
              />
              {errorIdentidad ? (
                <div ref={avisoIdentidad} tabIndex={-1}>
                  <Aviso tono="peligro" titulo="No pudimos enviar la solicitud">
                    {errorIdentidad}
                  </Aviso>
                </div>
              ) : null}
              {exitoIdentidad ? (
                <Aviso tono="exito" titulo="Solicitud enviada">
                  {exitoIdentidad}
                </Aviso>
              ) : null}
              <div className="formulario__acciones">
                <Boton
                  type="submit"
                  variante="secundario"
                  cargando={guardandoIdentidad}
                  disabled={hayPendiente}
                >
                  Solicitar cambio
                </Boton>
                {hayPendiente ? (
                  <span className="t-pequeno">
                    Ya tienes una solicitud pendiente.
                  </span>
                ) : null}
              </div>
            </form>
          </div>
        </section>
      </div>

      <section className="panel" aria-labelledby="solicitudes-titulo">
        <div className="panel__cabecera">
          <h2 className="t-h2" id="solicitudes-titulo">
            Solicitudes de cambio
          </h2>
          <p className="t-pequeno">
            El estado indica si administración ya revisó cada solicitud.
          </p>
        </div>
        <div className="panel__cuerpo">
          {solicitudes.length === 0 ? (
            <p className="t-pequeno">Todavía no has pedido cambios.</p>
          ) : (
            <ul className="lista-solicitudes">
              {solicitudes.map((solicitud) => (
                <li key={solicitud.id}>
                  <span className="t-pequeno">
                    {textoDatos(solicitud.datos_solicitados)}
                  </span>
                  <InsigniaEstado
                    estado={insigniaSolicitud[solicitud.estado]}
                  />
                  {solicitud.motivo_rechazo ? (
                    <p className="t-pequeno">
                      Motivo: {solicitud.motivo_rechazo}
                    </p>
                  ) : null}
                </li>
              ))}
            </ul>
          )}
        </div>
      </section>
    </div>
  );
}
