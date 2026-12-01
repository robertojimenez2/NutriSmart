const IP_V4 = /^(?:\d{1,3}\.){3}\d{1,3}$/;
const IP_V6 = /^[0-9a-fA-F:]+$/;
const PUERTO = /:\d{1,5}$/;

type FuenteCabeceras = { headers: Headers };

function sinPuerto(valor: string): string {
  if (valor.startsWith("[") && valor.includes("]")) {
    return valor.slice(1, valor.indexOf("]"));
  }
  return PUERTO.test(valor) && valor.includes(".") ? valor.replace(PUERTO, "") : valor;
}

export function normalizarIp(valor: string | null | undefined): string | null {
  const limpia = valor?.trim();
  if (!limpia) return null;
  const ip = sinPuerto(limpia);
  if (ip.length > 45) return null;
  if (IP_V4.test(ip)) {
    const octetos = ip.split(".").map(Number);
    return octetos.every((octeto) => octeto >= 0 && octeto <= 255) ? ip : null;
  }
  if (ip.includes(":") && IP_V6.test(ip)) return ip;
  return null;
}

function confiaEnProxy(): boolean {
  return (
    process.env.RENDER === "true" || process.env.TRUST_PROXY_HEADERS === "true"
  );
}

/**
 * Devuelve la IP del navegador cuando Next.js corre detrás del proxy de Render
 * (RENDER=true) o de un proxy local marcado con TRUST_PROXY_HEADERS=true.
 *
 * Se toma la última IP válida de X-Forwarded-For porque el proxy de confianza
 * la añade al final de la cadena. Un cliente directo no puede falsear la IP
 * si el proxy la reescribe; sin confianza explícita, la función devuelve null.
 */
export function ipDelCliente(fuente: FuenteCabeceras): string | null {
  if (!confiaEnProxy()) return null;

  const reenviada = fuente.headers.get("x-forwarded-for");
  if (reenviada) {
    const partes = reenviada.split(",");
    for (let indice = partes.length - 1; indice >= 0; indice -= 1) {
      const ip = normalizarIp(partes[indice]);
      if (ip) return ip;
    }
  }

  const real =
    fuente.headers.get("x-real-ip") ??
    fuente.headers.get("cf-connecting-ip");
  return normalizarIp(real);
}

/**
 * Añade el secreto que el backend exige para confiar en la IP reenviada.
 * El secreto es de servidor: nunca debe exponerse con NEXT_PUBLIC_*.
 */
export function aplicarCabecerasBff(
  headers: Headers,
  ip: string | null = null,
): void {
  const secreto = process.env.BFF_SHARED_SECRET;
  if (secreto) headers.set("X-BFF-Secret", secreto);
  if (ip) {
    headers.set("X-Forwarded-For", ip);
    headers.set("X-Real-IP", ip);
  }
}
