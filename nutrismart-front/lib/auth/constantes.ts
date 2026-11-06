const PREFIJO_COOKIE = process.env.NODE_ENV === "production" ? "__Host-" : "";

export const ACCESS_COOKIE = `${PREFIJO_COOKIE}ns_access`;
export const REFRESH_COOKIE = `${PREFIJO_COOKIE}ns_refresh`;

export const REFRESH_MAX_AGE = 60 * 60 * 24 * 7;

export type Rol = "nutriologo" | "paciente" | "admin";

export const INICIO_POR_ROL: Record<Rol, string> = {
  nutriologo: "/nutriologo/inicio",
  paciente: "/paciente/inicio",
  admin: "/admin/solicitudes",
};

const RUTAS_PUBLICAS = [
  "/",
  "/login",
  "/pendiente-aprobacion",
  "/recuperar-contrasena",
  "/restablecer-contrasena",
];

export function esRutaPublica(pathname: string): boolean {
  return (
    RUTAS_PUBLICAS.includes(pathname) ||
    pathname.startsWith("/registro/") ||
    pathname.startsWith("/dev/")
  );
}

export function esRutaDeAcceso(pathname: string): boolean {
  return pathname === "/login" || pathname.startsWith("/registro/");
}

export function zonaDeRuta(pathname: string): Rol | null {
  if (pathname === "/admin" || pathname.startsWith("/admin/")) return "admin";
  if (pathname === "/nutriologo" || pathname.startsWith("/nutriologo/")) {
    return "nutriologo";
  }
  if (pathname === "/paciente" || pathname.startsWith("/paciente/")) {
    return "paciente";
  }
  return null;
}

export function destinoSeguro(valor: string | null | undefined): string {
  if (!valor || !valor.startsWith("/") || valor.startsWith("//")) {
    return "/";
  }
  if (valor.startsWith("/api/") || valor.startsWith("/login")) {
    return "/";
  }
  return valor;
}
