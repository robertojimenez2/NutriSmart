const IP_V4 = /^(?:\d{1,3}\.){3}\d{1,3}$/;
const IP_V6 = /^[0-9a-fA-F:]+$/;
const PUERTO = /:\d{1,5}$/;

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

const SECRETO_PROXY = "x-proxy-secret";

/**
 * Devuelve la IP del navegador solo cuando la petición llega de un proxy de
 * confianza. El proxy debe reescribir `X-Forwarded-For` y añadir
 * `X-Proxy-Secret` con el valor compartido `BFF_TRUSTED_PROXY_SECRET`.
 *
 * Sin ese secreto, las cabeceras reenviadas se ignoran por completo: un
 * cliente directo puede escribir `X-Forwarded-For` o `X-Real-IP` y no debe
 * poder falsear la IP que usa el backend para límites y auditoría. En ese
 * caso el backend ve la IP de la conexión, que es el propio BFF.
 */
export function ipDelCliente(request: Request): string | null {
  const secreto = process.env.BFF_TRUSTED_PROXY_SECRET;
  if (!secreto) return null;
  if (request.headers.get(SECRETO_PROXY) !== secreto) return null;

  const reenviada = request.headers.get("x-forwarded-for");
  if (reenviada) {
    const partes = reenviada.split(",");
    for (let indice = partes.length - 1; indice >= 0; indice -= 1) {
      const ip = normalizarIp(partes[indice]);
      if (ip) return ip;
    }
  }

  const real =
    request.headers.get("x-real-ip") ??
    request.headers.get("cf-connecting-ip");
  return normalizarIp(real);
}
