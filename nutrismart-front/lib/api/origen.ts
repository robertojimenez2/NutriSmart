const METODOS_CON_CUERPO = new Set(["POST", "PUT", "PATCH", "DELETE"]);

function normalizar(valor: string): string {
  return valor.replace(/\/+$/, "");
}

export function origenPermitido(request: Request): boolean {
  if (!METODOS_CON_CUERPO.has(request.method.toUpperCase())) return true;

  const origen = request.headers.get("origin");
  if (!origen) return true;

  const permitidos = new Set<string>([normalizar(new URL(request.url).origin)]);
  const configurado =
    process.env.NEXT_PUBLIC_SITE_URL || process.env.RENDER_EXTERNAL_URL;
  if (configurado) {
    permitidos.add(normalizar(configurado));
  }
  return permitidos.has(normalizar(origen));
}
