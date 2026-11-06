import { NextResponse, type NextRequest } from "next/server";

import {
  ACCESS_COOKIE,
  INICIO_POR_ROL,
  REFRESH_COOKIE,
  esRutaDeAcceso,
  esRutaPublica,
  zonaDeRuta,
} from "@/lib/auth/constantes";
import { decodificarToken, tokenVigente } from "@/lib/auth/jwt";

function conRutaActual(request: NextRequest): Headers {
  const headers = new Headers(request.headers);
  headers.set("x-ruta-actual", request.nextUrl.pathname + request.nextUrl.search);
  return headers;
}

export function proxy(request: NextRequest): NextResponse {
  const { pathname } = request.nextUrl;
  const acceso = request.cookies.get(ACCESS_COOKIE)?.value;
  const refresco = request.cookies.get(REFRESH_COOKIE)?.value;
  const token = acceso ? decodificarToken(acceso) : null;
  const accesoVigente = acceso ? tokenVigente(acceso) : false;
  const autenticado = Boolean(refresco) || accesoVigente;

  if (esRutaDeAcceso(pathname) && autenticado) {
    if (accesoVigente && token) {
      return NextResponse.redirect(
        new URL(INICIO_POR_ROL[token.rol] ?? "/", request.url),
      );
    }
    const destino = token ? INICIO_POR_ROL[token.rol] ?? "/" : "/";
    return NextResponse.redirect(
      new URL(`/api/auth/refresh?redirigir=${encodeURIComponent(destino)}`, request.url),
    );
  }

  if (!autenticado && !esRutaPublica(pathname)) {
    const login = new URL("/login", request.url);
    login.searchParams.set(
      "redirigir",
      request.nextUrl.pathname + request.nextUrl.search,
    );
    return NextResponse.redirect(login);
  }

  const zona = zonaDeRuta(pathname);
  if (zona && token && token.rol !== zona) {
    return NextResponse.redirect(
      new URL(INICIO_POR_ROL[token.rol] ?? "/", request.url),
    );
  }

  return NextResponse.next({ request: { headers: conRutaActual(request) } });
}

export const config = {
  matcher: [
    "/((?!api(?:/|$)|_next/static|_next/image|favicon.ico|.*\\..*).*)",
  ],
};
