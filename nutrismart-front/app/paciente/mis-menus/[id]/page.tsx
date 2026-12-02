import Link from "next/link";

import { ExportarPlan } from "@/components/menus/ExportarPlan";
import { Aviso } from "@/components/ui";
import { apiServidor } from "@/lib/api/servidor";
import { formatearDato, formatearValor } from "@/lib/formato";
import type { components } from "@/types/api";
import type { MenuPaciente } from "@/lib/api/tipos";

type Estructura = components["schemas"]["EstructuraMenu"];

const etiquetas: Record<string, string> = {
  energia_kcal: "Energía (kcal)",
  proteina_g: "Proteína (g)",
  lipidos_g: "Lípidos (g)",
  hidratos_carbono_g: "Carbohidratos (g)",
  sodio_mg: "Sodio (mg)",
  potasio_mg: "Potasio (mg)",
  fosforo_mg: "Fósforo (mg)",
  calcio_mg: "Calcio (mg)",
  hierro_mg: "Hierro (mg)",
};

function estructura(snapshot: Record<string, unknown>): Estructura | null {
  const valor = snapshot.estructura;
  if (!valor || typeof valor !== "object") return null;
  return valor as Estructura;
}

function totales(
  snapshot: Record<string, unknown>,
): Record<string, unknown> | null {
  const valor = snapshot.totales_efectivos;
  if (!valor || typeof valor !== "object") return null;
  return valor as Record<string, unknown>;
}

function advertencias(snapshot: Record<string, unknown>): string[] {
  const valor = snapshot.advertencias;
  if (!Array.isArray(valor)) return [];
  return valor.filter((item): item is string => typeof item === "string");
}

export default async function MenuPacienteDetallePage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const menu = await apiServidor<MenuPaciente>(
    `/api/v1/pacientes/me/menus/${id}` as never,
  );
  const dias = estructura(menu.snapshot);
  const resumen = totales(menu.snapshot);
  const avisos = advertencias(menu.snapshot);
  const diasCiclo = menu.ciclo_dias;
  const esCiclico =
    menu.tipo === "ciclico" && diasCiclo !== null && diasCiclo > 1;
  const promedio =
    esCiclico && resumen
      ? Object.fromEntries(
          Object.entries(resumen).map(([clave, valor]) => [
            clave,
            typeof valor === "number" ? valor / diasCiclo : valor,
          ]),
        )
      : null;

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Mi menú</p>
          <h1 className="t-h1">{menu.nombre}</h1>
        </div>
        <ExportarPlan
          urlBase={`/api/gateway/api/v1/pacientes/me/menus/${menu.id}/exportar`}
          nombre={menu.nombre}
        />
        <Link className="boton boton--terciario" href="/paciente/mis-menus">
          Volver
        </Link>
      </div>
      {menu.tipo === "ciclico" && menu.ciclo_dias ? (
        <p className="t-pequeno">
          Ciclo de {menu.ciclo_dias} días
          {menu.dia_ciclo_actual
            ? ` · hoy corresponde al día ${menu.dia_ciclo_actual}`
            : ""}
        </p>
      ) : null}
      <Aviso tono="clinico">
        Esta es la copia del menú que te entregó tu nutriólogo. Si cambia el
        menú original, esta versión no se modifica.
      </Aviso>

      {avisos.length > 0 ? (
        <Aviso tono="advertencia" titulo="Advertencias del menú">
          <ul>
            {avisos.map((texto) => (
              <li key={texto}>{texto}</li>
            ))}
          </ul>
        </Aviso>
      ) : null}

      {resumen ? (
        <section className="panel">
          <div className="panel__cabecera">
            <h2 className="t-h2">
              {esCiclico
                ? `Totales del ciclo (${diasCiclo} días)`
                : "Totales del menú entregado"}
            </h2>
          </div>
          <div className="panel__cuerpo">
            <dl className="datos-lista">
              {Object.entries(resumen).map(([clave, valor]) => (
                <div className="dato" key={clave}>
                  <dt>{etiquetas[clave] ?? clave}</dt>
                  <dd>
                    {formatearValor(valor)}
                  </dd>
                </div>
              ))}
            </dl>
            {esCiclico && promedio ? (
              <p className="t-pequeno">
                Promedio diario: {formatearValor(promedio.energia_kcal)} kcal ·{" "}
                {formatearValor(promedio.proteina_g)} g de proteína ·{" "}
                {formatearValor(promedio.hidratos_carbono_g)} g de carbohidratos
              </p>
            ) : null}
          </div>
        </section>
      ) : null}

      <section className="panel">
        <div className="panel__cabecera">
          <h2 className="t-h2">Contenido</h2>
        </div>
        <div className="panel__cuerpo">
          {!dias || dias.dias.length === 0 ? (
            <Aviso tono="info">Este menú no tiene días capturados.</Aviso>
          ) : (
            dias.dias.map((dia) => (
              <div key={dia.dia}>
                <h3 className="t-h3">Día {dia.dia}</h3>
                {dia.comidas.length === 0 ? (
                  <p className="t-pequeno">Sin comidas.</p>
                ) : (
                  dia.comidas.map((comida, i) => (
                    <div key={comida.id ?? i}>
                      <p>
                        <strong>{comida.nombre}</strong>
                      </p>
                      <ul className="lista-solicitudes">
                        {comida.platillos.map((platillo, j) => (
                          <li key={platillo.id ?? j}>
                            <span>
                              {platillo.nombre}
                              {platillo.ingredientes.length > 0 ? (
                                <span className="t-pequeno">
                                  {" "}
                                  ·{" "}
                                  {platillo.ingredientes
                                    .map(
                                      (ingrediente) =>
                                        `${ingrediente.nombre} (${formatearDato(ingrediente.peso_g, "g")})`,
                                    )
                                    .join(", ")}
                                </span>
                              ) : null}
                            </span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  ))
                )}
              </div>
            ))
          )}
        </div>
      </section>
    </div>
  );
}
