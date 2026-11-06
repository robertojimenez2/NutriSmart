type Props = {
  valor: number | null;
  unidad: string;
  decimales?: number;
  fuente?: string;
  critico?: boolean;
  grande?: boolean;
  className?: string;
};

export function ValorNutrimental({
  valor,
  unidad,
  decimales = 0,
  fuente,
  critico = false,
  grande = false,
  className = "",
}: Props) {
  const clases = [
    "valor",
    grande ? "valor--grande" : "",
    critico ? "valor--critico" : "",
    className,
  ]
    .filter(Boolean)
    .join(" ");

  if (valor === null || !Number.isFinite(valor)) {
    return (
      <span className="valor valor--faltante">
        <span className="valor__trama" aria-hidden="true" />
        <span>Sin dato</span>
        {fuente ? <span className="valor__fuente">{fuente}</span> : null}
      </span>
    );
  }

  const formateador = new Intl.NumberFormat("es-MX", {
    minimumFractionDigits: decimales,
    maximumFractionDigits: decimales,
  });

  return (
    <span className={clases}>
      <span className="valor__numero">{formateador.format(valor)}</span>
      <span className="valor__unidad">{unidad}</span>
      {fuente ? <span className="valor__fuente">{fuente}</span> : null}
    </span>
  );
}
