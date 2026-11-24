import Link from "next/link";
import { connection } from "next/server";

import { GraficaLinea, type PuntoGrafica } from "@/components/nutriologo/GraficaLinea";
import { Aviso } from "@/components/ui";
import { apiServidor } from "@/lib/api/servidor";
import type { Antropometria, Evolucion, Paciente } from "@/lib/api/tipos";

type Metrica = {
  titulo: string;
  unidad: string;
  decimales: number;
  obtener: (registro: Antropometria) => number | null;
};

const METRICAS: Metrica[] = [
  { titulo: "Peso", unidad: "kg", decimales: 1, obtener: (r) => r.peso_kg },
  { titulo: "IMC", unidad: "kg/m²", decimales: 1, obtener: (r) => r.imc },
  { titulo: "Cintura", unidad: "cm", decimales: 1, obtener: (r) => r.cintura_cm },
  {
    titulo: "Grasa corporal",
    unidad: "%",
    decimales: 1,
    obtener: (r) => r.grasa_pct,
  },
];

function fechaLarga(fecha: string): string {
  return new Intl.DateTimeFormat("es-MX", {
    dateStyle: "long",
    timeZone: "UTC",
  }).format(new Date(`${fecha}T12:00:00Z`));
}

function puntosDe(
  registros: Antropometria[],
  obtener: (registro: Antropometria) => number | null,
): PuntoGrafica[] {
  return registros.flatMap((registro) => {
    const valor = obtener(registro);
    return valor === null ? [] : [{ fecha: registro.fecha, valor }];
  });
}

export default async function EvolucionPacientePage({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ analito?: string }>;
}) {
  await connection();
  const [{ id }, { analito }] = await Promise.all([params, searchParams]);
  const [evolucion, paciente] = await Promise.all([
    apiServidor<Evolucion>(`/api/v1/pacientes/${id}/evolucion` as never),
    apiServidor<Paciente>(`/api/v1/pacientes/${id}` as never),
  ]);

  const registros = evolucion.antropometria;
  const series = evolucion.series_laboratorio;
  const seleccionada =
    series.find((serie) => serie.analito_clave === analito) ?? series[0] ?? null;
  const ultimo = registros.length > 0 ? registros[registros.length - 1] : null;

  return (
    <div className="pagina">
      <div className="pagina__cabecera">
        <div>
          <p className="t-micro">Paciente</p>
          <h1 className="t-h1">Evolución</h1>
          <p className="t-pequeno">
            {paciente.nombre} {paciente.apellidos}
            {ultimo ? ` · último registro ${fechaLarga(ultimo.fecha)}` : ""}
          </p>
        </div>
      </div>

      <Aviso tono="info" titulo="Datos registrados, sin interpretación clínica">
        Las gráficas muestran la evolución cronológica de las mediciones y los
        resultados capturados. No agregan categorías ni metas clínicas.
      </Aviso>

      <section className="panel">
        <div className="panel__cabecera">
          <h2 className="t-h2">Antropometría</h2>
          <p className="t-pequeno">
            {registros.length > 1
              ? `${registros.length} registros, del más antiguo al más reciente.`
              : "Cada punto corresponde a un registro antropométrico."}
          </p>
        </div>
        <div className="panel__cuerpo">
          {registros.length === 0 ? (
            <Aviso tono="info" titulo="Sin registros antropométricos">
              Registra peso y talla para empezar a ver la evolución.{" "}
              <Link href={`/nutriologo/pacientes/${id}/datos`}>
                Ir a antropometría
              </Link>
            </Aviso>
          ) : (
            <div className="graficas-rejilla">
              {METRICAS.map((metrica) => {
                const puntos = puntosDe(registros, metrica.obtener);
                if (puntos.length === 0) return null;
                return (
                  <GraficaLinea
                    key={metrica.titulo}
                    titulo={metrica.titulo}
                    unidad={metrica.unidad}
                    decimales={metrica.decimales}
                    puntos={puntos}
                  />
                );
              })}
            </div>
          )}
        </div>
      </section>

      <section className="panel">
        <div className="panel__cabecera">
          <h2 className="t-h2">Laboratorios</h2>
          <p className="t-pequeno">
            Selecciona un analito para ver sus resultados en el tiempo. La banda
            sombreada es el rango de referencia del catálogo, cuando existe.
          </p>
        </div>
        <div className="panel__cuerpo">
          {series.length === 0 ? (
            <Aviso tono="info" titulo="Sin resultados de laboratorio">
              Captura un estudio para comparar sus valores a lo largo del
              tiempo.{" "}
              <Link href={`/nutriologo/pacientes/${id}/laboratorios`}>
                Ir a laboratorios
              </Link>
            </Aviso>
          ) : (
            <>
              <nav className="pestanas" aria-label="Analitos con resultados">
                {series.map((serie) => (
                  <Link
                    key={serie.analito_clave}
                    className="pestana"
                    aria-current={
                      serie.analito_clave === seleccionada?.analito_clave
                        ? "page"
                        : undefined
                    }
                    href={`?analito=${encodeURIComponent(serie.analito_clave)}`}
                  >
                    {serie.analito_nombre}
                  </Link>
                ))}
              </nav>
              {seleccionada ? (
                <GraficaLinea
                  titulo={seleccionada.analito_nombre}
                  unidad={seleccionada.unidad}
                  decimales={2}
                  puntos={seleccionada.puntos.map((punto) => ({
                    fecha: punto.fecha,
                    valor: punto.valor,
                    fueraDeReferencia: punto.fuera_de_referencia,
                  }))}
                  referenciaMin={seleccionada.ref_min}
                  referenciaMax={seleccionada.ref_max}
                />
              ) : null}
            </>
          )}
        </div>
      </section>
    </div>
  );
}
