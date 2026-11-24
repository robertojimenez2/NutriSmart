import AxeBuilder from "@axe-core/playwright";
import { expect, test, type APIRequestContext, type Page } from "@playwright/test";

import { API, PACIENTE, entrar, tokenApi } from "./ayudas";

const NUTRIOLOGO = {
  correo: process.env.E2E_NUTRIOLOGO_EMAIL ?? "maria.ruiz@nutrismart.mx",
  contrasena: process.env.E2E_NUTRIOLOGO_PASSWORD ?? "DemoNutri2026",
};

type ConId = { id: string };
type Pagina<T> = { items: T[] };

async function datosDemo(request: APIRequestContext) {
  const token = await tokenApi(request, NUTRIOLOGO.correo, NUTRIOLOGO.contrasena);
  const cabeceras = { Authorization: `Bearer ${token}` };
  const [menus, pacientes] = await Promise.all([
    request.get(`${API}/api/v1/menus?size=1`, { headers: cabeceras }),
    request.get(`${API}/api/v1/pacientes?size=10`, { headers: cabeceras }),
  ]);
  const menu = ((await menus.json()) as Pagina<ConId>).items[0];
  const pacientesPagina = (await pacientes.json()) as Pagina<ConId>;
  const ana =
    pacientesPagina.items.find((item) => item.id) ?? pacientesPagina.items[0];
  const labs = await request.get(
    `${API}/api/v1/pacientes/${ana.id}/laboratorios?size=1`,
    { headers: cabeceras },
  );
  const laboratorio = ((await labs.json()) as Pagina<ConId>).items[0];
  return { menuId: menu?.id, pacienteId: ana?.id, laboratorioId: laboratorio?.id };
}

async function revisar(page: Page, ruta: string) {
  await page.goto(ruta);
  await expect(page.locator("body")).toBeVisible();
  await page.waitForLoadState("networkidle");
  const resultado = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  const graves = resultado.violations.filter(
    (hallazgo) =>
      hallazgo.impact === "serious" || hallazgo.impact === "critical",
  );
  expect(graves, `${ruta}\n${JSON.stringify(graves, null, 2)}`).toEqual([]);
}

test("axe en pantallas públicas", async ({ page }) => {
  test.setTimeout(90_000);
  for (const ruta of ["/login", "/registro/nutriologo", "/registro/paciente"]) {
    await revisar(page, ruta);
  }
});

test("axe en pantallas del nutriólogo", async ({ page, request }) => {
  test.setTimeout(120_000);
  const { menuId, pacienteId, laboratorioId } = await datosDemo(request);
  await entrar(page, NUTRIOLOGO.correo, NUTRIOLOGO.contrasena);
  const rutas = [
    "/nutriologo/inicio",
    "/nutriologo/pacientes",
    "/nutriologo/pacientes/invitar",
    "/nutriologo/menus",
    "/nutriologo/menus/generar",
    "/nutriologo/menus/nuevo",
    "/nutriologo/alimentos/catalogo",
    "/nutriologo/alimentos/mis-alimentos",
    "/nutriologo/asistente/chat",
    "/nutriologo/asistente/propuestas",
    "/nutriologo/asistente/memoria",
    "/nutriologo/archivos/exportar",
    "/nutriologo/archivos/importar",
    "/nutriologo/configuracion",
    "/perfil/datos",
    "/perfil/seguridad",
    "/perfil/privacidad",
    ...(menuId ? [`/nutriologo/menus/${menuId}`] : []),
    ...(pacienteId
      ? [
          `/nutriologo/pacientes/${pacienteId}`,
          `/nutriologo/pacientes/${pacienteId}/datos`,
          `/nutriologo/pacientes/${pacienteId}/evolucion`,
          `/nutriologo/pacientes/${pacienteId}/restricciones`,
          `/nutriologo/pacientes/${pacienteId}/laboratorios`,
          `/nutriologo/pacientes/${pacienteId}/menus`,
        ]
      : []),
    ...(pacienteId && laboratorioId
      ? [`/nutriologo/pacientes/${pacienteId}/laboratorios/${laboratorioId}`]
      : []),
  ];
  for (const ruta of rutas) await revisar(page, ruta);
});

test("axe en información nutricional completa", async ({ page, request }) => {
  test.setTimeout(120_000);
  const { menuId } = await datosDemo(request);
  expect(menuId).toBeTruthy();
  await entrar(page, NUTRIOLOGO.correo, NUTRIOLOGO.contrasena);
  await page.goto(`/nutriologo/menus/${menuId}`);
  await expect(page.getByRole("status")).toContainText("Cálculo actualizado", {
    timeout: 20_000,
  });
  await page.getByRole("button", { name: "Ver todos los nutrientes" }).click();
  await expect(
    page.getByRole("dialog", { name: "Información nutricional completa" }),
  ).toBeVisible();
  const resultado = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  const graves = resultado.violations.filter(
    (hallazgo) =>
      hallazgo.impact === "serious" || hallazgo.impact === "critical",
  );
  expect(
    graves,
    `información nutricional\n${JSON.stringify(graves, null, 2)}`,
  ).toEqual([]);
});

test("axe en pantallas del paciente", async ({ page }) => {
  test.setTimeout(90_000);
  await entrar(page, PACIENTE.correo, PACIENTE.contrasena);
  const menus = await page
    .request.get(`${process.env.E2E_BASE_URL ?? "http://localhost:3000"}/paciente/mis-menus`);
  expect(menus.ok()).toBe(true);
  for (const ruta of [
    "/paciente/inicio",
    "/paciente/mis-menus",
    "/paciente/mi-nutriologo",
    "/paciente/mis-datos",
    "/perfil/datos",
    "/perfil/privacidad",
  ]) {
    await revisar(page, ruta);
  }
});

test("axe en pantallas de administración", async ({ page }) => {
  test.setTimeout(90_000);
  await entrar(page, "admin@nutrismart.mx", "AdminNutri2026");
  for (const ruta of [
    "/admin/solicitudes",
    "/admin/nutriologos",
    "/admin/solicitudes-cambio",
    "/admin/catalogo-global",
  ]) {
    await revisar(page, ruta);
  }
});
