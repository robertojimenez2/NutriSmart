import type { NextResponse } from "next/server";

import type { TokenRespuesta } from "@/lib/api/tipos";
import {
  ACCESS_COOKIE,
  REFRESH_COOKIE,
  REFRESH_MAX_AGE,
} from "./constantes";
import { segundosHastaExpiracion } from "./jwt";

const base = {
  httpOnly: true,
  sameSite: "lax" as const,
  secure: process.env.NODE_ENV === "production",
  path: "/",
};

export function escribirSesion(
  respuesta: NextResponse,
  tokens: TokenRespuesta,
): void {
  respuesta.cookies.set(ACCESS_COOKIE, tokens.access_token, {
    ...base,
    maxAge: Math.max(60, segundosHastaExpiracion(tokens.expira_en)),
  });
  respuesta.cookies.set(REFRESH_COOKIE, tokens.refresh_token, {
    ...base,
    maxAge: REFRESH_MAX_AGE,
  });
  respuesta.headers.set("Cache-Control", "no-store");
}

export function borrarSesion(respuesta: NextResponse): void {
  respuesta.cookies.set(ACCESS_COOKIE, "", { ...base, maxAge: 0 });
  respuesta.cookies.set(REFRESH_COOKIE, "", { ...base, maxAge: 0 });
  respuesta.headers.set("Cache-Control", "no-store");
}
