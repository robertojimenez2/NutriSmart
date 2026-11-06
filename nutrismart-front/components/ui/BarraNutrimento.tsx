type Props = {
  etiqueta: string;
  valor: number | null;
  unidad: string;
  fraccion: number | null;
  tono?: "neutro" | "advertencia" | "peligro";
  decimales?: number;
};

export function BarraNutrimento({
  etiqueta,
  valor,
  unidad,
  fraccion,
  tono = "neutro",
  decimales = 0,
}: Props) {
  const vacia = valor === null || fraccion === null;
  const porcentaje = vacia
    ? 0
    : Math.min(100, Math.max(0, fraccion * 100));
  const formateador = new Intl.NumberFormat("es-MX", {
    minimumFractionDigits: decimales,
    maximumFractionDigits: decimales,
  });

  return (
    <div className={`barra-nutrimento barra-nutrimento--${tono}`}>
      <div className="barra-nutrimento__cabecera">
        <span className="barra-nutrimento__etiqueta">{etiqueta}</span>
        {vacia ? (
          <span className="valor valor--faltante">
            <span className="valor__trama" aria-hidden="true" />
            <span>Sin dato</span>
          </span>
        ) : (
          <span className="valor">
            <span className="valor__numero">
              {formateador.format(valor)}
            </span>
            <span className="valor__unidad">{unidad}</span>
          </span>
        )}
      </div>
      <div
        className={`barra-nutrimento__riel${vacia ? " barra-nutrimento__riel--vacio" : ""}`}
        aria-hidden="true"
      >
        {!vacia ? (
          <div
            className="barra-nutrimento__relleno"
            style={{ width: `${porcentaje}%` }}
          />
        ) : null}
      </div>
    </div>
  );
}
