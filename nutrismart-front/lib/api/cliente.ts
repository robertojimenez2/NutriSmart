import { ErrorApi } from "./errores";
import type { RutaApi } from "./tipos";

export async function apiCliente<T>(
  ruta: RutaApi,
  init: RequestInit = {},
): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set("Accept", "application/json");
  if (
    init.body &&
    !(init.body instanceof FormData) &&
    !headers.has("Content-Type")
  ) {
    headers.set("Content-Type", "application/json");
  }

  let respuesta: Response;
  try {
    respuesta = await fetch(`/api/gateway${ruta}`, {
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

  if (!respuesta.ok) throw await ErrorApi.desdeRespuesta(respuesta);
  if (respuesta.status === 204) return undefined as T;
  return (await respuesta.json()) as T;
}
