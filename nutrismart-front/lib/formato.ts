const formateadorNumero = new Intl.NumberFormat("es-MX", {
  minimumFractionDigits: 0,
  maximumFractionDigits: 2,
});

export function formatearNumero(valor: number): string {
  return formateadorNumero.format(valor);
}

export function formatearDato(
  valor: number | null | undefined,
  unidad?: string,
): string {
  if (valor === null || valor === undefined || !Number.isFinite(valor)) {
    return "Sin dato";
  }
  const texto = formatearNumero(valor);
  return unidad ? `${texto} ${unidad}` : texto;
}

export function formatearValor(valor: unknown): string {
  if (typeof valor === "number") return formatearNumero(valor);
  if (valor === null || valor === undefined) return "Sin dato";
  return String(valor);
}
