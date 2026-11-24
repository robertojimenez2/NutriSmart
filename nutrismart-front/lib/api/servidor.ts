import { cookies, headers as obtenerHeaders } from "next/headers";
import { redirect } from "next/navigation";

import {
  ACCESS_COOKIE,
  REFRESH_COOKIE,
  destinoSeguro,
  esRutaPublica,
} from "@/lib/auth/constantes";
import { API_URL } from "./backend";
import { ErrorApi } from "./errores";
import type { RutaApi } from "./tipos";

export async function apiServidor<T>(
  ruta: RutaApi,
  init: RequestInit = {},
): Promise<T> {
  const almacen = await cookies();
  const acceso = almacen.get(ACCESS_COOKIE)?.value;
  const headers = new Headers(init.headers);
  headers.set("Accept", "application/json");
  if (acceso) headers.set("Authorization", `Bearer ${acceso}`);

  let respuesta: Response;
  try {
    respuesta = await fetch(`${API_URL}${ruta}`, {
      ...init,
      headers,
      cache: "no-store",
    });
  } catch {
    throw new ErrorApi(
      0,
      "No se pudo conectar con el servidor. Revisa tu conexión e inténtalo de nuevo.",
    );
  }

  if (!respuesta.ok) {
    const error = await ErrorApi.desdeRespuesta(respuesta);
    if (respuesta.status === 401) {
      const requestHeaders = await obtenerHeaders();
      const ruta = destinoSeguro(requestHeaders.get("x-ruta-actual"));
      const pathname = new URL(ruta, "http://nutrismart.local").pathname;
      const refresco = (await cookies()).get(REFRESH_COOKIE)?.value;
      if (refresco) {
        redirect(`/api/auth/refresh?redirigir=${encodeURIComponent(ruta)}`);
      }
      if (!esRutaPublica(pathname)) {
        redirect(`/login?redirigir=${encodeURIComponent(ruta)}`);
      }
    }
    throw error;
  }
  if (respuesta.status === 204) return undefined as T;
  return (await respuesta.json()) as T;
}
