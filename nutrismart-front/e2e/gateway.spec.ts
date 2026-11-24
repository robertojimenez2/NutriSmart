import { expect, test } from "@playwright/test";

test("el BFF rechaza rutas fuera de la allowlist y las rutas privadas de sesión", async ({
  request,
}) => {
  for (const ruta of [
    "/api/gateway/api/v1/auth/login",
    "/api/gateway/api/v1/auth/refresh",
    "/api/gateway/api/v1/auth/logout",
    "/api/gateway/api/v2/health",
    "/api/gateway/api/v1/no-existe",
    "/api/gateway/api/v1/pacientes/%252e%252e/admin/nutriologos",
  ]) {
    const respuesta = await request.get(ruta);
    expect(respuesta.status(), ruta).toBe(404);
    expect(respuesta.headers()["x-content-type-options"]).toBe("nosniff");
  }
});

test("el BFF permite exportación e importación sin inventar respuestas", async ({
  request,
}) => {
  for (const ruta of [
    "/api/gateway/api/v1/menus/00000000-0000-0000-0000-000000000001/exportar?formato=pdf",
    "/api/gateway/api/v1/importaciones/plantilla?formato=csv",
    "/api/gateway/api/v1/importaciones/00000000-0000-0000-0000-000000000001",
    "/api/gateway/api/v1/asistente/conversaciones",
    "/api/gateway/api/v1/asistente/propuestas",
    "/api/gateway/api/v1/asistente/memoria",
  ]) {
    const respuesta = await request.get(ruta);
    expect(respuesta.status(), ruta).not.toBe(404);
  }
});

test("el BFF rechaza un origen que no coincide con el sitio", async ({
  request,
}) => {
  const respuesta = await request.post(
    "/api/gateway/api/v1/auth/recuperar-contrasena",
    {
      headers: { Origin: "https://sitio-falsificado.example" },
      data: { correo: "persona@nutrismart.mx" },
    },
  );

  expect(respuesta.status()).toBe(403);
  await expect(respuesta.json()).resolves.toMatchObject({
    detail: "Origen no permitido.",
  });
});

test("el BFF corta cuerpos mayores al límite antes de llamar al backend", async ({
  request,
}) => {
  const respuesta = await request.post(
    "/api/gateway/api/v1/calculos/preview",
    {
      headers: { "Content-Type": "application/json" },
      data: "x".repeat(1_100_000),
    },
  );

  expect(respuesta.status()).toBe(413);
  await expect(respuesta.json()).resolves.toMatchObject({
    detail: "El cuerpo de la solicitud es demasiado grande.",
  });
});

test("las páginas envían CSP en Report-Only y cabeceras mínimas", async ({
  request,
}) => {
  const respuesta = await request.get("/login");
  const cabeceras = respuesta.headers();

  expect(cabeceras["content-security-policy-report-only"]).toContain(
    "default-src 'self'",
  );
  expect(cabeceras["x-content-type-options"]).toBe("nosniff");
  expect(cabeceras["x-frame-options"]).toBe("DENY");
  expect(cabeceras["referrer-policy"]).toBe("no-referrer");
});
