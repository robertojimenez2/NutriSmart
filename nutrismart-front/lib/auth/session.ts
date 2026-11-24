import { cache } from "react";
import { cookies, headers } from "next/headers";
import { redirect } from "next/navigation";

import { ErrorApi } from "@/lib/api/errores";
import { apiServidor } from "@/lib/api/servidor";
import type { Usuario } from "@/lib/api/tipos";
import { decodificarToken } from "./jwt";
import {
  ACCESS_COOKIE,
  INICIO_POR_ROL,
  REFRESH_COOKIE,
  type Rol,
} from "./constantes";

type ResultadoSesion = {
  usuario: Usuario | null;
  inactiva: boolean;
};

export async function obtenerExpiracionSesion(): Promise<number> {
  const almacen = await cookies();
  const token = almacen.get(ACCESS_COOKIE)?.value;
  const claims = token ? decodificarToken(token) : null;
  if (!claims) {
    throw new Error("No se pudo determinar la expiración de la sesión.");
  }
  return (claims.sesion_exp ?? claims.exp) * 1000;
}

export const obtenerSesion = cache(async (): Promise<ResultadoSesion> => {
  try {
    const usuario = await apiServidor<Usuario>("/api/v1/auth/me");
    return { usuario, inactiva: false };
  } catch (error) {
    if (error instanceof ErrorApi && error.estado === 401) {
      return { usuario: null, inactiva: false };
    }
    if (error instanceof ErrorApi && error.estado === 403) {
      return { usuario: null, inactiva: true };
    }
    throw error;
  }
});

async function rutaActual(): Promise<string> {
  return (await headers()).get("x-ruta-actual") ?? "/";
}

async function redirigirSinSesion(ruta: string): Promise<never> {
  const almacen = await cookies();
  if (almacen.get(REFRESH_COOKIE)?.value) {
    redirect(`/api/auth/refresh?redirigir=${encodeURIComponent(ruta)}`);
  }
  redirect(`/login?redirigir=${encodeURIComponent(ruta)}`);
}

function cuentaInactiva(usuario: Usuario): boolean {
  return (
    usuario.estado === "suspendido" ||
    usuario.estado === "rechazado" ||
    (usuario.rol === "nutriologo" && usuario.estado !== "activo")
  );
}

export async function requerirAutenticado(): Promise<Usuario> {
  const { usuario, inactiva } = await obtenerSesion();
  if (inactiva) redirect("/pendiente-aprobacion?motivo=cuenta");
  if (!usuario) {
    const ruta = await rutaActual();
    return redirigirSinSesion(ruta);
  }
  if (cuentaInactiva(usuario)) {
    redirect("/pendiente-aprobacion?motivo=cuenta");
  }
  return usuario;
}

export async function requerirRol(rol: Rol): Promise<Usuario> {
  const usuario = await requerirAutenticado();
  if (usuario.rol !== rol) {
    redirect(INICIO_POR_ROL[usuario.rol] ?? "/");
  }
  return usuario;
}
