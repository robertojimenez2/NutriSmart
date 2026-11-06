import { ErrorApi } from "./errores";
import type { RutaApi } from "./tipos";

export const API_URL = (
  process.env.API_URL ?? "http://localhost:8000"
).replace(/\/+$/, "");

export async function fetchBackend(
  ruta: RutaApi | string,
  init: RequestInit = {},
): Promise<Response> {
  try {
    return await fetch(`${API_URL}${ruta}`, {
      ...init,
      cache: "no-store",
    });
  } catch {
    throw new ErrorApi(
      0,
      "No se pudo conectar con el servidor. Revisa tu conexión e inténtalo de nuevo.",
    );
  }
}

export async function pedirBackend<T>(
  ruta: RutaApi,
  init: RequestInit = {},
  token?: string,
): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set("Accept", "application/json");
  if (init.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (token) headers.set("Authorization", `Bearer ${token}`);

  const respuesta = await fetchBackend(ruta, { ...init, headers });
  if (!respuesta.ok) throw await ErrorApi.desdeRespuesta(respuesta);
  if (respuesta.status === 204) return undefined as T;
  return (await respuesta.json()) as T;
}
