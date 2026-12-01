import { cookies } from "next/headers";
import { NextResponse } from "next/server";

import { pedirBackend } from "@/lib/api/backend";
import { ErrorApi } from "@/lib/api/errores";
import { aplicarCabecerasBff, ipDelCliente } from "@/lib/api/ip";
import type {
  RespuestaLogin,
  TokenRespuesta,
  Usuario,
} from "@/lib/api/tipos";
import {
  ACCESS_COOKIE,
  INICIO_POR_ROL,
  REFRESH_COOKIE,
} from "@/lib/auth/constantes";
import { borrarSesion, escribirSesion } from "@/lib/auth/cookies";
import { renovarSesion } from "@/lib/auth/refresh";

function respuestaSesion(
  usuario: Usuario,
  tokens?: TokenRespuesta,
): NextResponse {
  const respuesta = NextResponse.json<RespuestaLogin>({
    usuario,
    destino: INICIO_POR_ROL[usuario.rol] ?? "/",
  });
  if (tokens) escribirSesion(respuesta, tokens);
  else respuesta.headers.set("Cache-Control", "no-store");
  return respuesta;
}

export async function GET(request: Request): Promise<NextResponse> {
  const almacen = await cookies();
  const acceso = almacen.get(ACCESS_COOKIE)?.value;
  const ip = ipDelCliente(request);
  const headers = new Headers();
  aplicarCabecerasBff(headers, ip);

  if (acceso) {
    try {
      const usuario = await pedirBackend<Usuario>(
        "/api/v1/auth/me",
        { headers },
        acceso,
      );
      return respuestaSesion(usuario);
    } catch (error) {
      if (!(error instanceof ErrorApi) || error.estado !== 401) {
        if (error instanceof ErrorApi) {
          return NextResponse.json(
            { detail: error.detalle || "No se pudo consultar la sesión." },
            { status: error.estado >= 400 ? error.estado : 503 },
          );
        }
        throw error;
      }
    }
  }

  const refresco = almacen.get(REFRESH_COOKIE)?.value;
  if (!refresco) {
    const respuesta = NextResponse.json(
      { detail: "No hay una sesión activa." },
      { status: 401 },
    );
    borrarSesion(respuesta);
    return respuesta;
  }

  try {
    const tokens = await renovarSesion(refresco, ip);
    const usuario = await pedirBackend<Usuario>(
      "/api/v1/auth/me",
      { headers },
      tokens.access_token,
    );
    return respuestaSesion(usuario, tokens);
  } catch {
    const respuesta = NextResponse.json(
      { detail: "Tu sesión expiró. Vuelve a iniciar sesión." },
      { status: 401 },
    );
    borrarSesion(respuesta);
    return respuesta;
  }
}
