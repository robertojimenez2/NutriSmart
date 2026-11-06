import type { Rol } from "./constantes";

export type TokenSesion = {
  sub: string;
  rol: Rol;
  tipo?: string;
  iat?: number;
  exp: number;
};

function base64UrlADecimal(parte: string): string {
  const normalizada = parte.replace(/-/g, "+").replace(/_/g, "/");
  const relleno = "=".repeat((4 - (normalizada.length % 4)) % 4);
  return normalizada + relleno;
}

export function decodificarToken(token: string): TokenSesion | null {
  try {
    const partes = token.split(".");
    if (partes.length !== 3 || !partes[1]) return null;
    const datos = JSON.parse(atob(base64UrlADecimal(partes[1]))) as Partial<TokenSesion>;
    if (
      typeof datos.sub !== "string" ||
      typeof datos.rol !== "string" ||
      typeof datos.exp !== "number"
    ) {
      return null;
    }
    if (!["nutriologo", "paciente", "admin"].includes(datos.rol)) return null;
    return datos as TokenSesion;
  } catch {
    return null;
  }
}

export function tokenVigente(token: string, margenSegundos = 0): boolean {
  const datos = decodificarToken(token);
  if (!datos) return false;
  return datos.exp * 1000 > Date.now() + margenSegundos * 1000;
}

export function segundosHastaExpiracion(expiraEn: string): number {
  const fecha = new Date(expiraEn).getTime();
  if (Number.isNaN(fecha)) return 60;
  return Math.max(1, Math.floor((fecha - Date.now()) / 1000));
}
