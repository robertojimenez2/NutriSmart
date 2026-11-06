import { pedirBackend } from "@/lib/api/backend";
import type { TokenRespuesta } from "@/lib/api/tipos";

type Entrada = {
  promesa: Promise<TokenRespuesta>;
  expira: number;
};

const enVuelo = new Map<string, Entrada>();
const VIGENCIA_MS = 30_000;

export function renovarSesion(refreshToken: string): Promise<TokenRespuesta> {
  const ahora = Date.now();
  const actual = enVuelo.get(refreshToken);
  if (actual && actual.expira > ahora) return actual.promesa;

  const promesa = pedirBackend<TokenRespuesta>("/api/v1/auth/refresh", {
    method: "POST",
    body: JSON.stringify({ refresh_token: refreshToken }),
  });
  const entrada: Entrada = { promesa, expira: ahora + VIGENCIA_MS };
  enVuelo.set(refreshToken, entrada);

  promesa
    .then(() => {
      const temporizador = setTimeout(() => {
        if (enVuelo.get(refreshToken) === entrada) {
          enVuelo.delete(refreshToken);
        }
      }, VIGENCIA_MS) as unknown as { unref?: () => void };
      temporizador.unref?.();
    })
    .catch(() => {
      if (enVuelo.get(refreshToken) === entrada) {
        enVuelo.delete(refreshToken);
      }
    });

  return promesa;
}
