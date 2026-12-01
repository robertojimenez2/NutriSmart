import { NextResponse } from "next/server";

import { pedirBackend } from "@/lib/api/backend";
import { ErrorApi } from "@/lib/api/errores";
import { aplicarCabecerasBff, ipDelCliente } from "@/lib/api/ip";
import { origenPermitido } from "@/lib/api/origen";
import type {
  LoginRequest,
  RespuestaLogin,
  TokenRespuesta,
  Usuario,
} from "@/lib/api/tipos";
import { INICIO_POR_ROL } from "@/lib/auth/constantes";
import { escribirSesion } from "@/lib/auth/cookies";

function errorJson(
  estado: number,
  detalle: string,
  reintentarEn: number | null = null,
): NextResponse {
  const headers = new Headers({ "Cache-Control": "no-store" });
  if (reintentarEn) headers.set("Retry-After", String(reintentarEn));
  return NextResponse.json({ detail: detalle }, { status: estado, headers });
}

export async function POST(request: Request): Promise<NextResponse> {
  if (!origenPermitido(request)) {
    return errorJson(403, "Origen no permitido.");
  }

  let cuerpo: Partial<LoginRequest>;
  try {
    cuerpo = (await request.json()) as Partial<LoginRequest>;
  } catch {
    return errorJson(422, "Envía el correo y la contraseña.");
  }

  const correo = typeof cuerpo.correo === "string" ? cuerpo.correo.trim() : "";
  const contrasena =
    typeof cuerpo.contrasena === "string" ? cuerpo.contrasena : "";

  if (!correo || !contrasena) {
    return errorJson(422, "Envía el correo y la contraseña.");
  }

  const headers = new Headers();
  aplicarCabecerasBff(headers, ipDelCliente(request));

  try {
    const tokens = await pedirBackend<TokenRespuesta>("/api/v1/auth/login", {
      method: "POST",
      headers,
      body: JSON.stringify({ correo, contrasena }),
    });
    const usuario = await pedirBackend<Usuario>(
      "/api/v1/auth/me",
      { headers },
      tokens.access_token,
    );

    const respuesta = NextResponse.json<RespuestaLogin>({
      usuario,
      destino: INICIO_POR_ROL[usuario.rol] ?? "/",
    });
    escribirSesion(respuesta, tokens);
    return respuesta;
  } catch (error) {
    if (error instanceof ErrorApi) {
      const estado = error.estado >= 400 ? error.estado : 503;
      const detalle =
        error.estado === 401
          ? "Correo o contraseña incorrectos."
          : error.estado === 422
            ? "Revisa el correo y la contraseña."
            : error.detalle || "No se pudo iniciar sesión.";
      return errorJson(estado, detalle, error.reintentarEn);
    }
    throw error;
  }
}
