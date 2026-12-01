import { cookies } from "next/headers";
import { NextResponse } from "next/server";

import { pedirBackend } from "@/lib/api/backend";
import { aplicarCabecerasBff, ipDelCliente } from "@/lib/api/ip";
import { origenPermitido } from "@/lib/api/origen";
import { REFRESH_COOKIE } from "@/lib/auth/constantes";
import { borrarSesion } from "@/lib/auth/cookies";

export async function POST(request: Request): Promise<NextResponse> {
  if (!origenPermitido(request)) {
    return NextResponse.json(
      { detail: "Origen no permitido." },
      { status: 403 },
    );
  }

  const almacen = await cookies();
  const refresco = almacen.get(REFRESH_COOKIE)?.value;
  if (refresco) {
    const headers = new Headers();
    aplicarCabecerasBff(headers, ipDelCliente(request));
    try {
      await pedirBackend("/api/v1/auth/logout", {
        method: "POST",
        headers,
        body: JSON.stringify({ refresh_token: refresco }),
      });
    } catch {
      // La sesión local se cierra aunque el backend no esté disponible.
    }
  }

  const respuesta = new NextResponse(null, { status: 204 });
  borrarSesion(respuesta);
  return respuesta;
}
