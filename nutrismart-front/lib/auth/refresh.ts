import { pedirBackend } from "@/lib/api/backend";
import { aplicarCabecerasBff } from "@/lib/api/ip";
import type { TokenRespuesta } from "@/lib/api/tipos";

type Entrada = {
  promesa: Promise<TokenRespuesta>;
  expira: number;
};

const enVuelo = new Map<string, Entrada>();
const VIGENCIA_MS = 30_000;

export function renovarSesion(
  refreshToken: string,
  ip: string | null = null,
): Promise<TokenRespuesta> {
  const ahora = Date.now();
  const clave = `${refreshToken}:${ip ?? ""}`;
  const actual = enVuelo.get(clave);
  if (actual && actual.expira > ahora) return actual.promesa;

  const headers = new Headers();
  aplicarCabecerasBff(headers, ip);
  const promesa = pedirBackend<TokenRespuesta>("/api/v1/auth/refresh", {
    method: "POST",
    headers,
    body: JSON.stringify({ refresh_token: refreshToken }),
  });
  const entrada: Entrada = { promesa, expira: ahora + VIGENCIA_MS };
  enVuelo.set(clave, entrada);

  promesa
    .then(() => {
      const temporizador = setTimeout(() => {
        if (enVuelo.get(clave) === entrada) {
          enVuelo.delete(clave);
        }
      }, VIGENCIA_MS) as unknown as { unref?: () => void };
      temporizador.unref?.();
    })
    .catch(() => {
      if (enVuelo.get(clave) === entrada) {
        enVuelo.delete(clave);
      }
    });

  return promesa;
}
