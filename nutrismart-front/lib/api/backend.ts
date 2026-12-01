import { ErrorApi } from "./errores";
import type { RutaApi } from "./tipos";

function urlBackend(): string {
  if (process.env.API_URL) return process.env.API_URL.replace(/\/+$/, "");
  if (process.env.API_HOST) {
    const puerto = process.env.API_PORT ?? "10000";
    return `http://${process.env.API_HOST}:${puerto}`;
  }
  return "http://localhost:8000";
}

export const API_URL = urlBackend();

const TIMEOUT_MS = Number.parseInt(
  process.env.BFF_BACKEND_TIMEOUT_MS ?? "75000",
  10,
);
const ESPERA_REINTENTO_MS = 1_500;
const TIEMPO_MAXIMO =
  Number.isFinite(TIMEOUT_MS) && TIMEOUT_MS > 0 ? TIMEOUT_MS : 75_000;

function esperar(ms: number): Promise<void> {
  return new Promise((resolver) => setTimeout(resolver, ms));
}

export async function fetchBackend(
  ruta: RutaApi | string,
  init: RequestInit = {},
): Promise<Response> {
  const headers = new Headers(init.headers);
  if (!headers.has("X-BFF-Secret") && process.env.BFF_SHARED_SECRET) {
    headers.set("X-BFF-Secret", process.env.BFF_SHARED_SECRET);
  }

  const metodo = (init.method ?? "GET").toUpperCase();
  const puedeReintentar = metodo === "GET" || metodo === "HEAD";
  const intentos = puedeReintentar ? 2 : 1;

  for (let intento = 0; intento < intentos; intento += 1) {
    try {
      return await fetch(`${API_URL}${ruta}`, {
        ...init,
        headers,
        cache: "no-store",
        signal: init.signal ?? AbortSignal.timeout(TIEMPO_MAXIMO),
      });
    } catch {
      if (intento + 1 < intentos) {
        await esperar(ESPERA_REINTENTO_MS);
      }
    }
  }

  throw new ErrorApi(
    0,
    "El servidor está despertando. Puede tardar hasta un minuto; espera y vuelve a intentar.",
  );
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
