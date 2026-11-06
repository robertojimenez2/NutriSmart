import { expect, test, type Page } from "@playwright/test";

async function entrar(page: Page, correo: string, contrasena: string) {
  await page.goto("/login");
  await page.getByLabel("Correo electrónico").fill(correo);
  await page.getByLabel("Contraseña").fill(contrasena);
  await page.getByRole("button", { name: "Entrar" }).click();
  await page.waitForURL(/\/(nutriologo|paciente|admin)\//);
}

test("el nutriólogo navega por sus vistas principales", async ({ page }) => {
  await entrar(
    page,
    process.env.E2E_NUTRIOLOGO_EMAIL ?? "maria.ruiz@nutrismart.mx",
    process.env.E2E_NUTRIOLOGO_PASSWORD ?? "DemoNutri2026",
  );
  for (const [ruta, titulo] of [
    ["/nutriologo/inicio", /hola/i],
    ["/nutriologo/pacientes", "Pacientes"],
    ["/nutriologo/pacientes/invitar", "Invitar paciente"],
    ["/nutriologo/menus", "Menús"],
    ["/nutriologo/alimentos/catalogo", "Catálogo"],
    ["/perfil/datos", "Datos personales"],
    ["/perfil/seguridad", "Seguridad"],
  ] as const) {
    await page.goto(ruta);
    await expect(page.getByRole("heading", { level: 1 })).toContainText(titulo);
  }
});

test("la administración revisa solicitudes y cuentas", async ({ page }) => {
  await entrar(page, "admin@nutrismart.mx", "AdminNutri2026");
  for (const [ruta, titulo] of [
    ["/admin/solicitudes", "Solicitudes de alta"],
    ["/admin/nutriologos", "Nutriólogos"],
    ["/admin/solicitudes-cambio", "Cambios de datos"],
  ] as const) {
    await page.goto(ruta);
    await expect(page.getByRole("heading", { level: 1 })).toContainText(titulo);
  }
});

test("el paciente consulta sus datos, menús y vínculo", async ({ page }) => {
  await entrar(
    page,
    process.env.E2E_PACIENTE_EMAIL ?? "ana.lopez@nutrismart.mx",
    process.env.E2E_PACIENTE_PASSWORD ?? "DemoPaciente2026",
  );
  for (const [ruta, titulo] of [
    ["/paciente/inicio", /hola/i],
    ["/paciente/mis-datos", "Mis datos"],
    ["/paciente/mis-menus", "Mis menús"],
    ["/paciente/mi-nutriologo", "Mi nutriólogo"],
  ] as const) {
    await page.goto(ruta);
    await expect(page.getByRole("heading", { level: 1 })).toContainText(titulo);
  }
});
