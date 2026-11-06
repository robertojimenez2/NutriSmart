import { expect, test } from "@playwright/test";

import { ipDelCliente, normalizarIp } from "../lib/api/ip";

function peticion(cabeceras: Record<string, string>): Request {
  return new Request("http://localhost:3000/api/gateway/api/v1/health", {
    headers: cabeceras,
  });
}

test("la IP reenviada solo se acepta desde el proxy de confianza", () => {
  delete process.env.BFF_TRUSTED_PROXY_SECRET;
  expect(
    ipDelCliente(
      peticion({ "x-forwarded-for": "198.51.100.27", "x-real-ip": "198.51.100.27" }),
    ),
  ).toBeNull();

  process.env.BFF_TRUSTED_PROXY_SECRET = "secreto-de-prueba";
  expect(
    ipDelCliente(
      peticion({
        "x-proxy-secret": "secreto-equivocado",
        "x-forwarded-for": "198.51.100.27",
      }),
    ),
  ).toBeNull();

  expect(
    ipDelCliente(
      peticion({
        "x-proxy-secret": "secreto-de-prueba",
        "x-forwarded-for": "203.0.113.9, 198.51.100.27",
      }),
    ),
  ).toBe("198.51.100.27");

  expect(normalizarIp("198.51.100.27:443")).toBe("198.51.100.27");
  expect(normalizarIp("999.1.1.1")).toBeNull();
});
