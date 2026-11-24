import type { NextResponse } from "next/server";

import type { TokenRespuesta } from "@/lib/api/tipos";
import { ACCESS_COOKIE, REFRESH_COOKIE } from "./constantes";
import { decodificarToken } from "./jwt";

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
  const claims = decodificarToken(tokens.access_token);
  if (!claims) {
    throw new Error("El backend devolvió un token de acceso inválido.");
  }
  const ahora = Math.floor(Date.now() / 1000);
  const maxAgeAcceso = claims.exp - ahora;
  const maxAgeSesion = (claims.sesion_exp ?? claims.exp) - ahora;
  if (maxAgeAcceso <= 0 || maxAgeSesion <= 0) {
    throw new Error("El backend devolvió tokens de sesión expirados.");
  }

  respuesta.cookies.set(ACCESS_COOKIE, tokens.access_token, {
    ...base,
    maxAge: maxAgeAcceso,
  });
  respuesta.cookies.set(REFRESH_COOKIE, tokens.refresh_token, {
    ...base,
    maxAge: maxAgeSesion,
  });
  respuesta.headers.set("Cache-Control", "no-store");
}

export function borrarSesion(respuesta: NextResponse): void {
  respuesta.cookies.set(ACCESS_COOKIE, "", { ...base, maxAge: 0 });
  respuesta.cookies.set(REFRESH_COOKIE, "", { ...base, maxAge: 0 });
  respuesta.headers.set("Cache-Control", "no-store");
}
