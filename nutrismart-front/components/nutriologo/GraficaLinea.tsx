export type PuntoGrafica = {
  fecha: string;
  valor: number;
  fueraDeReferencia?: boolean;
};

type Props = {
  titulo: string;
  unidad: string;
  puntos: PuntoGrafica[];
  referenciaMin?: number | null;
  referenciaMax?: number | null;
  decimales?: number;
};

const ANCHO = 640;
const ALTO = 220;
const MARGEN = 10;

function aDias(fecha: string): number {
  const [anio, mes, dia] = fecha.slice(0, 10).split("-").map(Number);
  return Math.floor(Date.UTC(anio, mes - 1, dia) / 86_400_000);
}

function fechaCorta(fecha: string): string {
  return new Intl.DateTimeFormat("es-MX", {
    day: "2-digit",
    month: "short",
    year: "2-digit",
    timeZone: "UTC",
  }).format(new Date(`${fecha.slice(0, 10)}T12:00:00Z`));
}

function formatear(valor: number, decimales: number): string {
  return new Intl.NumberFormat("es-MX", {
    minimumFractionDigits: 0,
    maximumFractionDigits: decimales,
  }).format(valor);
}

function conSigno(valor: number, decimales: number): string {
  const texto = formatear(Math.abs(valor), decimales);
  if (valor > 0) return `+${texto}`;
  if (valor < 0) return `−${texto}`;
  return texto;
}

export function GraficaLinea({
  titulo,
  unidad,
  puntos,
  referenciaMin = null,
  referenciaMax = null,
  decimales = 1,
}: Props) {
  if (puntos.length === 0) return null;

  const valores = puntos.map((punto) => punto.valor);
  const referencias = [referenciaMin, referenciaMax].filter(
    (valor): valor is number => valor !== null,
  );
  const minimo = Math.min(...valores, ...referencias);
  const maximo = Math.max(...valores, ...referencias);
  const rango = maximo - minimo;
  const relleno = rango === 0 ? Math.max(Math.abs(maximo) * 0.05, 1) : rango * 0.12;
  const yMin = minimo - relleno;
  const yMax = maximo + relleno;

  const dias = puntos.map((punto) => aDias(punto.fecha));
  const diaMin = Math.min(...dias);
  const diaMax = Math.max(...dias);
  const anchoUtil = ANCHO - MARGEN * 2;
  const altoUtil = ALTO - MARGEN * 2;

  function x(fecha: string): number {
    const dia = aDias(fecha);
    if (diaMax === diaMin) return ANCHO / 2;
    return MARGEN + ((dia - diaMin) / (diaMax - diaMin)) * anchoUtil;
  }

  function y(valor: number): number {
    return ALTO - MARGEN - ((valor - yMin) / (yMax - yMin)) * altoUtil;
  }

  const linea = puntos
    .map((punto) => `${x(punto.fecha).toFixed(2)},${y(punto.valor).toFixed(2)}`)
    .join(" ");
  const yMedio = y((yMin + yMax) / 2);
  const ultimo = puntos[puntos.length - 1];
  const anterior = puntos.length > 1 ? puntos[puntos.length - 2] : null;
  const delta = anterior ? ultimo.valor - anterior.valor : null;
  const hayFueraDeReferencia = puntos.some((punto) => punto.fueraDeReferencia);
  const inicio = fechaCorta(puntos[0].fecha);
  const fin = fechaCorta(puntos[puntos.length - 1].fecha);

  const descripcion = [
    `${titulo} en ${unidad}.`,
    `${puntos.length} ${puntos.length === 1 ? "registro" : "registros"}`,
    `de ${inicio} a ${fin}.`,
    hayFueraDeReferencia
      ? "Los puntos en rojo están fuera del rango de referencia."
      : "",
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <figure className="grafica">
      <figcaption className="grafica__cabecera">
        <span className="t-h3">{titulo}</span>
        <span className="t-micro">{unidad}</span>
      </figcaption>

      <p className="grafica__resumen">
        <span className="grafica__valor num">
          {formatear(ultimo.valor, decimales)}
          <span className="t-micro"> {unidad}</span>
        </span>
        {delta !== null ? (
          <span className="t-pequeno grafica__delta">
            {conSigno(delta, decimales)} desde el registro anterior
          </span>
        ) : (
          <span className="t-pequeno grafica__delta">Primer registro</span>
        )}
      </p>

      <div className="grafica__area">
        <div className="grafica__eje-y" aria-hidden="true">
          <span>{formatear(yMax, decimales)}</span>
          <span>{formatear((yMin + yMax) / 2, decimales)}</span>
          <span>{formatear(yMin, decimales)}</span>
        </div>
        <div className="grafica__lienzo">
          <svg
            className="grafica__svg"
            viewBox={`0 0 ${ANCHO} ${ALTO}`}
            role="img"
            aria-label={`${titulo}: ${descripcion}`}
          >
            <title>{`${titulo}: ${descripcion}`}</title>
            {[MARGEN, yMedio, ALTO - MARGEN].map((posicion) => (
              <line
                key={posicion}
                x1={MARGEN}
                x2={ANCHO - MARGEN}
                y1={posicion}
                y2={posicion}
                className="grafica__cuadricula"
              />
            ))}
            {referenciaMin !== null && referenciaMax !== null ? (
              <rect
                x={MARGEN}
                y={Math.min(y(referenciaMin), y(referenciaMax))}
                width={anchoUtil}
                height={Math.abs(y(referenciaMin) - y(referenciaMax))}
                className="grafica__referencia"
              />
            ) : null}
            {referenciaMin !== null && referenciaMax === null ? (
              <line
                x1={MARGEN}
                x2={ANCHO - MARGEN}
                y1={y(referenciaMin)}
                y2={y(referenciaMin)}
                className="grafica__limite"
              />
            ) : null}
            {referenciaMax !== null && referenciaMin === null ? (
              <line
                x1={MARGEN}
                x2={ANCHO - MARGEN}
                y1={y(referenciaMax)}
                y2={y(referenciaMax)}
                className="grafica__limite"
              />
            ) : null}
            <polyline points={linea} className="grafica__linea" />
            {puntos.map((punto, indice) => (
              <circle
                key={`${punto.fecha}-${indice}`}
                cx={x(punto.fecha)}
                cy={y(punto.valor)}
                r={4}
                className={
                  punto.fueraDeReferencia
                    ? "grafica__punto grafica__punto--fuera"
                    : "grafica__punto"
                }
              />
            ))}
          </svg>
          <div className="grafica__eje-x" aria-hidden="true">
            <span>{inicio}</span>
            {fin !== inicio ? <span>{fin}</span> : null}
          </div>
        </div>
      </div>

      {referenciaMin !== null || referenciaMax !== null ? (
        <p className="t-micro grafica__nota">
          Rango de referencia:{" "}
          {referenciaMin !== null ? formatear(referenciaMin, decimales) : "sin mínimo"}{" "}
          a {referenciaMax !== null ? formatear(referenciaMax, decimales) : "sin máximo"}{" "}
          {unidad}. Los puntos en rojo quedan fuera de ese rango.
        </p>
      ) : null}

      <details className="grafica__datos">
        <summary>Ver datos en tabla</summary>
        <div className="tabla-scroll">
          <table className="tabla">
            <caption className="visualmente-oculto">
              Datos de {titulo} en {unidad}
            </caption>
            <thead>
              <tr>
                <th scope="col">Fecha</th>
                <th scope="col" className="der">
                  Valor
                </th>
              </tr>
            </thead>
            <tbody>
              {puntos.map((punto, indice) => (
                <tr key={`${punto.fecha}-tabla-${indice}`}>
                  <th scope="row">{punto.fecha}</th>
                  <td className="num">
                    {formatear(punto.valor, decimales)} {unidad}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </figure>
  );
}
