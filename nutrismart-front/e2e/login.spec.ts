import { expect, test } from "@playwright/test";

const correo =
  process.env.E2E_NUTRIOLOGO_EMAIL ?? "maria.ruiz@nutrismart.mx";
const contrasena =
  process.env.E2E_NUTRIOLOGO_PASSWORD ?? "DemoNutri2026";
function buscarGalleta(
  galletas: { name: string }[],
  nombre: string,
): { name: string; httpOnly?: boolean; expires?: number } | undefined {
  return galletas.find(
    (galleta) => galleta.name === nombre || galleta.name === `__Host-${nombre}`,
  ) as { name: string; httpOnly?: boolean; expires?: number } | undefined;
}

test("inicia sesión, protege la sesión y cierra sesión", async ({
  context,
  page,
}) => {
  await page.goto("/login");
  await expect(
    page.getByRole("heading", { name: "Iniciar sesión" }),
  ).toBeVisible();

  await page.getByLabel("Correo electrónico").fill(correo);
  await page.getByLabel("Contraseña").fill(contrasena);
  await page.getByRole("button", { name: "Entrar" }).click();

  await expect(page).toHaveURL(/\/nutriologo\/inicio/);
  await expect(page.getByRole("banner")).toContainText(correo);

  const galletas = await context.cookies();
  const acceso = buscarGalleta(galletas, "ns_access");
  const refresco = buscarGalleta(galletas, "ns_refresh");
  expect(acceso?.httpOnly).toBe(true);
  expect(refresco?.httpOnly).toBe(true);
  expect(refresco?.expires).toBeGreaterThan(
    Date.now() / 1000 + 4 * 60 * 60 - 30,
  );
  expect(refresco?.expires).toBeLessThan(
    Date.now() / 1000 + 4 * 60 * 60 + 30,
  );

  await page.goto("/nutriologo/pacientes");
  await expect(
    page.getByRole("heading", { name: "Pacientes" }),
  ).toBeVisible();

  await page.getByRole("button", { name: "Cerrar sesión" }).click();
  await expect(page).toHaveURL(/\/login/);

  const despues = await context.cookies();
  expect(buscarGalleta(despues, "ns_access")).toBeUndefined();
  expect(buscarGalleta(despues, "ns_refresh")).toBeUndefined();
});
