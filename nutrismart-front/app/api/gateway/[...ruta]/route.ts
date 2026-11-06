import { cookies } from "next/headers";
import { NextResponse } from "next/server";

import { fetchBackend } from "@/lib/api/backend";
import { ErrorApi } from "@/lib/api/errores";
import { ipDelCliente } from "@/lib/api/ip";
import { origenPermitido } from "@/lib/api/origen";
import { rutaBffPermitida } from "@/lib/api/rutas-bff";
import type { TokenRespuesta } from "@/lib/api/tipos";
import { ACCESS_COOKIE, REFRESH_COOKIE } from "@/lib/auth/constantes";
import { borrarSesion, escribirSesion } from "@/lib/auth/cookies";
import { renovarSesion } from "@/lib/auth/refresh";

const METODOS_CON_CUERPO = new Set(["POST", "PUT", "PATCH", "DELETE"]);
const SEGMENTO_VALIDO = /^[A-Za-z0-9._~-]+$/;
const LIMITE_CUERPO = Number.parseInt(
  process.env.BFF_MAX_BODY_BYTES ?? "1048576",
  10,
);
const MAX_CUERPO =
  Number.isFinite(LIMITE_CUERPO) && LIMITE_CUERPO > 0
    ? LIMITE_CUERPO
    : 1_048_576;

const CABECERAS_SEGURIDAD = {
  "Cache-Control": "no-store",
  "X-Content-Type-Options": "nosniff",
  "Referrer-Policy": "no-referrer",
  "X-Frame-Options": "DENY",
} as const;

type Contexto = {
  params: Promise<{ ruta: string[] }>;
};

function errorJson(estado: number, detalle: string): NextResponse {
  return NextResponse.json(
    { detail: detalle },
    { status: estado, headers: CABECERAS_SEGURIDAD },
  );
}

async function leerCuerpo(
  request: Request,
  metodo: string,
): Promise<ArrayBuffer | undefined | null> {
  if (!METODOS_CON_CUERPO.has(metodo)) return undefined;

  const declarado = Number.parseInt(
    request.headers.get("content-length") ?? "",
    10,
  );
  if (Number.isFinite(declarado) && declarado > MAX_CUERPO) return null;

  const lector = request.body?.getReader();
  if (!lector) return undefined;

  const trozos: Uint8Array[] = [];
  let total = 0;
  while (true) {
    const { done, value } = await lector.read();
    if (done) break;
    total += value.byteLength;
    if (total > MAX_CUERPO) {
      await lector.cancel();
      return null;
    }
    trozos.push(value);
  }

  if (total === 0) return undefined;
  const salida = new Uint8Array(total);
  let posicion = 0;
  for (const trozo of trozos) {
    salida.set(trozo, posicion);
    posicion += trozo.byteLength;
  }
  return salida.buffer;
}

async function manejar(
  request: Request,
  contexto: Contexto,
): Promise<NextResponse> {
  if (!origenPermitido(request)) {
    return errorJson(403, "Origen no permitido.");
  }

  const { ruta } = await contexto.params;
  if (
    ruta.length < 3 ||
    ruta[0] !== "api" ||
    ruta[1] !== "v1" ||
    ruta.some(
      (segmento) =>
        !SEGMENTO_VALIDO.test(segmento) ||
        segmento === "." ||
        segmento === "..",
    )
  ) {
    return errorJson(404, "Ruta no encontrada.");
  }

  const rutaCompleta = `/${ruta.join("/")}`;
  const metodo = request.method.toUpperCase();

  if (!rutaBffPermitida(metodo, rutaCompleta)) {
    return errorJson(404, "Ruta no encontrada.");
  }

  const cuerpo = await leerCuerpo(request, metodo);
  if (cuerpo === null) {
    return errorJson(413, "El cuerpo de la solicitud es demasiado grande.");
  }

  const consulta = new URL(request.url).search;
  const destino = `${rutaCompleta}${consulta}`;

  const headers = new Headers();
  headers.set("Accept", request.headers.get("accept") ?? "application/json");
  const tipoContenido = request.headers.get("content-type");
  if (tipoContenido) headers.set("Content-Type", tipoContenido);

  const ip = ipDelCliente(request);
  if (ip) {
    headers.set("X-Forwarded-For", ip);
    headers.set("X-Real-IP", ip);
  }

  const almacen = await cookies();
  const acceso = almacen.get(ACCESS_COOKIE)?.value;
  if (acceso) headers.set("Authorization", `Bearer ${acceso}`);

  let respuesta: Response;
  let tokensNuevos: TokenRespuesta | null = null;

  try {
    respuesta = await fetchBackend(destino, {
      method: metodo,
      headers,
      body: cuerpo,
    });

    if (respuesta.status === 401) {
      const refresco = almacen.get(REFRESH_COOKIE)?.value;
      if (refresco) {
        try {
          tokensNuevos = await renovarSesion(refresco);
          headers.set("Authorization", `Bearer ${tokensNuevos.access_token}`);
          respuesta = await fetchBackend(destino, {
            method: metodo,
            headers,
            body: cuerpo,
          });
        } catch {
          tokensNuevos = null;
        }
      }
    }
  } catch (error) {
    if (error instanceof ErrorApi) {
      return errorJson(
        error.estado >= 400 ? error.estado : 503,
        error.detalle || "El servicio no está disponible en este momento.",
      );
    }
    return errorJson(503, "El servicio no está disponible en este momento.");
  }

  if (respuesta.status === 401) {
    const salida = errorJson(
      401,
      "Tu sesión expiró. Vuelve a iniciar sesión.",
    );
    borrarSesion(salida);
    return salida;
  }

  const salida = new NextResponse(
    respuesta.status === 204 ? null : await respuesta.arrayBuffer(),
    {
      status: respuesta.status,
      headers: {
        ...CABECERAS_SEGURIDAD,
        "Content-Type":
          respuesta.headers.get("content-type") ?? "application/json",
      },
    },
  );

  for (const nombre of ["retry-after", "etag", "content-disposition"]) {
    const valor = respuesta.headers.get(nombre);
    if (valor) salida.headers.set(nombre, valor);
  }

  if (tokensNuevos) escribirSesion(salida, tokensNuevos);
  return salida;
}

export async function GET(
  request: Request,
  contexto: Contexto,
): Promise<NextResponse> {
  return manejar(request, contexto);
}

export async function POST(
  request: Request,
  contexto: Contexto,
): Promise<NextResponse> {
  return manejar(request, contexto);
}

export async function PUT(
  request: Request,
  contexto: Contexto,
): Promise<NextResponse> {
  return manejar(request, contexto);
}

export async function PATCH(
  request: Request,
  contexto: Contexto,
): Promise<NextResponse> {
  return manejar(request, contexto);
}

export async function DELETE(
  request: Request,
  contexto: Contexto,
): Promise<NextResponse> {
  return manejar(request, contexto);
}
