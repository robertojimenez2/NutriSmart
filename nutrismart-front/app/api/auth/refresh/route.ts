import { cookies } from "next/headers";
import { NextResponse } from "next/server";

import { pedirBackend } from "@/lib/api/backend";
import { ErrorApi } from "@/lib/api/errores";
import { aplicarCabecerasBff, ipDelCliente } from "@/lib/api/ip";
import { origenPermitido, urlPublica } from "@/lib/api/origen";
import type {
  RespuestaLogin,
  TokenRespuesta,
  Usuario,
} from "@/lib/api/tipos";
import {
  INICIO_POR_ROL,
  REFRESH_COOKIE,
  destinoSeguro,
} from "@/lib/auth/constantes";
import { borrarSesion, escribirSesion } from "@/lib/auth/cookies";
import { renovarSesion } from "@/lib/auth/refresh";

async function renovar(ip: string | null): Promise<{
  tokens: TokenRespuesta;
  usuario: Usuario;
}> {
  const almacen = await cookies();
  const refresco = almacen.get(REFRESH_COOKIE)?.value;
  if (!refresco) {
    throw new ErrorApi(401, "No hay una sesión activa.");
  }
  const tokens = await renovarSesion(refresco, ip);
  const headers = new Headers();
  aplicarCabecerasBff(headers, ip);
  const usuario = await pedirBackend<Usuario>(
    "/api/v1/auth/me",
    { headers },
    tokens.access_token,
  );
  return { tokens, usuario };
}

export async function GET(request: Request): Promise<NextResponse> {
  const url = new URL(request.url);
  const solicitado = destinoSeguro(url.searchParams.get("redirigir"));

  try {
    const { tokens, usuario } = await renovar(ipDelCliente(request));
    const destino =
      solicitado === "/" ? INICIO_POR_ROL[usuario.rol] ?? "/" : solicitado;
    const respuesta = NextResponse.redirect(urlPublica(request, destino));
    escribirSesion(respuesta, tokens);
    return respuesta;
  } catch {
    const login = urlPublica(request, "/login");
    login.searchParams.set("redirigir", solicitado);
    const respuesta = NextResponse.redirect(login);
    borrarSesion(respuesta);
    return respuesta;
  }
}

export async function POST(request: Request): Promise<NextResponse> {
  if (!origenPermitido(request)) {
    return NextResponse.json(
      { detail: "Origen no permitido." },
      { status: 403 },
    );
  }

  try {
    const { tokens, usuario } = await renovar(ipDelCliente(request));
    const respuesta = NextResponse.json<RespuestaLogin>({
      usuario,
      destino: INICIO_POR_ROL[usuario.rol] ?? "/",
    });
    escribirSesion(respuesta, tokens);
    return respuesta;
  } catch (error) {
    const estado =
      error instanceof ErrorApi && error.estado === 429 ? 429 : 401;
    const respuesta = NextResponse.json(
      { detail: "Tu sesión expiró. Vuelve a iniciar sesión." },
      {
        status: estado,
        headers:
          error instanceof ErrorApi && error.reintentarEn
            ? { "Retry-After": String(error.reintentarEn) }
            : undefined,
      },
    );
    borrarSesion(respuesta);
    return respuesta;
  }
}
