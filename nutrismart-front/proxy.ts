import { NextResponse, type NextRequest } from "next/server";

import { urlPublica } from "@/lib/api/origen";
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

function conNoindex(respuesta: NextResponse): NextResponse {
  if (process.env.DEMO_BANNER === "1") {
    respuesta.headers.set("X-Robots-Tag", "noindex, nofollow");
  }
  return respuesta;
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
      return conNoindex(
        NextResponse.redirect(
          urlPublica(request, INICIO_POR_ROL[token.rol] ?? "/"),
        ),
      );
    }
    const destino = token ? INICIO_POR_ROL[token.rol] ?? "/" : "/";
    return conNoindex(
      NextResponse.redirect(
        urlPublica(
          request,
          `/api/auth/refresh?redirigir=${encodeURIComponent(destino)}`,
        ),
      ),
    );
  }

  if (!autenticado && !esRutaPublica(pathname)) {
    const login = urlPublica(request, "/login");
    login.searchParams.set(
      "redirigir",
      request.nextUrl.pathname + request.nextUrl.search,
    );
    return conNoindex(NextResponse.redirect(login));
  }

  const zona = zonaDeRuta(pathname);
  if (zona && token && token.rol !== zona) {
    return conNoindex(
      NextResponse.redirect(
        urlPublica(request, INICIO_POR_ROL[token.rol] ?? "/"),
      ),
    );
  }

  return conNoindex(
    NextResponse.next({ request: { headers: conRutaActual(request) } }),
  );
}

export const config = {
  matcher: [
    "/((?!api(?:/|$)|_next/static|_next/image|favicon.ico|.*\\..*).*)",
  ],
};
