import { expect, test } from "@playwright/test";

test("muestra el error de credenciales sin revelar si la cuenta existe", async ({
  page,
}) => {
  await page.route("**/api/auth/login", (ruta) =>
    ruta.fulfill({
      status: 401,
      contentType: "application/json",
      body: JSON.stringify({ detail: "Correo o contraseña incorrectos." }),
    }),
  );

  await page.goto("/login");
  await page.getByLabel("Correo electrónico").fill("persona@nutrismart.mx");
  await page.getByLabel("Contraseña").fill("incorrecta");
  await page.getByRole("button", { name: "Entrar" }).click();

  await expect(
    page.getByRole("alert").filter({ hasText: "No pudimos iniciar sesión" }),
  ).toContainText("Correo o contraseña incorrectos.");
  await expect(page).toHaveURL(/\/login/);
});

test("respeta Retry-After y habilita el envío al terminar la espera", async ({
  page,
}) => {
  await page.route("**/api/auth/login", (ruta) =>
    ruta.fulfill({
      status: 429,
      contentType: "application/json",
      headers: { "Retry-After": "2" },
      body: JSON.stringify({ detail: "Demasiados intentos." }),
    }),
  );

  await page.goto("/login");
  await page.getByLabel("Correo electrónico").fill("persona@nutrismart.mx");
  await page.getByLabel("Contraseña").fill("incorrecta");
  await page.getByRole("button", { name: "Entrar" }).click();

  await expect(page.getByText("Demasiados intentos")).toBeVisible();
  const boton = page.getByRole("button", { name: /Espera \d+ s/ });
  await expect(boton).toBeDisabled();
  await expect(page.getByRole("button", { name: "Entrar" })).toBeEnabled({
    timeout: 5_000,
  });
});
