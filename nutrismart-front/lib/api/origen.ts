const METODOS_CON_CUERPO = new Set(["POST", "PUT", "PATCH", "DELETE"]);

function normalizar(valor: string): string {
  return valor.replace(/\/+$/, "");
}

function origenConfigurado(): string | null {
  const configurado =
    process.env.NEXT_PUBLIC_SITE_URL || process.env.RENDER_EXTERNAL_URL;
  return configurado ? normalizar(configurado) : null;
}

export function origenPublico(request: Request): string {
  const configurado = origenConfigurado();
  if (configurado) return configurado;

  const host =
    request.headers.get("x-forwarded-host") ?? request.headers.get("host");
  if (host) {
    const protocolo =
      request.headers.get("x-forwarded-proto")?.split(",")[0].trim() ?? "http";
    return normalizar(`${protocolo}://${host}`);
  }

  return normalizar(new URL(request.url).origin);
}

export function urlPublica(request: Request, ruta: string): URL {
  return new URL(ruta, `${origenPublico(request)}/`);
}

export function origenPermitido(request: Request): boolean {
  if (!METODOS_CON_CUERPO.has(request.method.toUpperCase())) return true;

  const origen = request.headers.get("origin");
  if (!origen) return true;

  const permitidos = new Set<string>([origenPublico(request)]);
  const configurado = origenConfigurado();
  if (configurado) {
    permitidos.add(configurado);
  }
  return permitidos.has(normalizar(origen));
}
