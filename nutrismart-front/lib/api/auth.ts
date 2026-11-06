import { ErrorApi } from "./errores";
import type { LoginRequest, RespuestaLogin } from "./tipos";

async function pedirSesion(
  ruta: string,
  init: RequestInit = {},
): Promise<Response> {
  const headers = new Headers(init.headers);
  headers.set("Accept", "application/json");
  if (init.body) headers.set("Content-Type", "application/json");

  try {
    return await fetch(ruta, {
      ...init,
      headers,
      credentials: "same-origin",
    });
  } catch {
    throw new ErrorApi(
      0,
      "No se pudo conectar con el servidor. Revisa tu conexión e inténtalo de nuevo.",
    );
  }
}

export async function iniciarSesion(
  datos: LoginRequest,
): Promise<RespuestaLogin> {
  const respuesta = await pedirSesion("/api/auth/login", {
    method: "POST",
    body: JSON.stringify(datos),
  });
  if (!respuesta.ok) throw await ErrorApi.desdeRespuesta(respuesta);
  return (await respuesta.json()) as RespuestaLogin;
}

export async function cerrarSesion(): Promise<void> {
  const respuesta = await pedirSesion("/api/auth/logout", { method: "POST" });
  if (!respuesta.ok && respuesta.status !== 401) {
    throw await ErrorApi.desdeRespuesta(respuesta);
  }
}

export async function obtenerSesionCliente(): Promise<RespuestaLogin | null> {
  const respuesta = await pedirSesion("/api/auth/session", { method: "GET" });
  if (respuesta.status === 401) return null;
  if (!respuesta.ok) throw await ErrorApi.desdeRespuesta(respuesta);
  return (await respuesta.json()) as RespuestaLogin;
}
