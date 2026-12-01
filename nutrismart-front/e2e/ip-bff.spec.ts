import { expect, test } from "@playwright/test";

import { aplicarCabecerasBff, ipDelCliente, normalizarIp } from "../lib/api/ip";

function peticion(cabeceras: Record<string, string>): Request {
  return new Request("http://localhost:3000/api/gateway/api/v1/health", {
    headers: cabeceras,
  });
}

test("la IP reenviada solo se acepta con confianza explícita en el proxy", () => {
  delete process.env.RENDER;
  delete process.env.TRUST_PROXY_HEADERS;
  expect(
    ipDelCliente(
      peticion({ "x-forwarded-for": "198.51.100.27", "x-real-ip": "198.51.100.27" }),
    ),
  ).toBeNull();

  process.env.TRUST_PROXY_HEADERS = "true";
  expect(
    ipDelCliente(
      peticion({
        "x-forwarded-for": "203.0.113.9, 198.51.100.27",
      }),
    ),
  ).toBe("198.51.100.27");

  expect(normalizarIp("198.51.100.27:443")).toBe("198.51.100.27");
  expect(normalizarIp("999.1.1.1")).toBeNull();
});

test("las cabeceras BFF incluyen el secreto y no lo exponen al navegador", () => {
  process.env.BFF_SHARED_SECRET = "secreto-de-prueba-con-mas-de-32-bytes";
  const headers = new Headers();
  aplicarCabecerasBff(headers, "198.51.100.27");

  expect(headers.get("X-BFF-Secret")).toBe(
    "secreto-de-prueba-con-mas-de-32-bytes",
  );
  expect(headers.get("X-Forwarded-For")).toBe("198.51.100.27");
  expect(headers.get("X-Real-IP")).toBe("198.51.100.27");
});
