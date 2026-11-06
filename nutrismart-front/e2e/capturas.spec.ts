import { mkdir } from "node:fs/promises";
import path from "node:path";

import { expect, test, type APIRequestContext, type Page } from "@playwright/test";

import { API, PACIENTE, entrar, tokenApi } from "./ayudas";

const SALIDA = path.join(process.cwd(), "docs", "evidencia", "capturas");
const ANCHOS = [360, 768, 1280] as const;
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
  const menuId = ((await menus.json()) as Pagina<ConId>).items[0]?.id;
  const pacienteId = ((await pacientes.json()) as Pagina<ConId>).items[0]?.id;
  const laboratorioId = pacienteId
    ? (
        (await (
          await request.get(
            `${API}/api/v1/pacientes/${pacienteId}/laboratorios?size=1`,
            { headers: cabeceras },
          )
        ).json()) as Pagina<ConId>
      ).items[0]?.id
    : undefined;
  return { menuId, pacienteId, laboratorioId };
}

async function capturar(
  page: Page,
  ruta: string,
  nombre: string,
  ancho: number,
): Promise<void> {
  await page.setViewportSize({ width: ancho, height: 900 });
  await page.goto(ruta);
  await page.waitForLoadState("networkidle");
  await page.screenshot({
    path: path.join(SALIDA, `${nombre}-${ancho}.png`),
    fullPage: true,
    animations: "disabled",
  });
}

test.beforeAll(async () => {
  await mkdir(SALIDA, { recursive: true });
});

test("capturas del nutriólogo a 360, 768 y 1280", async ({ page, request }) => {
  test.setTimeout(180_000);
  const { menuId, pacienteId, laboratorioId } = await datosDemo(request);
  await entrar(page, NUTRIOLOGO.correo, NUTRIOLOGO.contrasena);
  const rutas: [string, string][] = [
    ["/nutriologo/inicio", "nutriologo-inicio"],
    ["/nutriologo/menus", "nutriologo-menus"],
    ["/nutriologo/alimentos/catalogo", "nutriologo-catalogo"],
    ["/nutriologo/pacientes", "nutriologo-pacientes"],
    ...(menuId
      ? [[`/nutriologo/menus/${menuId}`, "nutriologo-constructor"] as [string, string]]
      : []),
    ...(pacienteId && laboratorioId
      ? [
          [
            `/nutriologo/pacientes/${pacienteId}/laboratorios/${laboratorioId}`,
            "nutriologo-laboratorio-detalle",
          ] as [string, string],
        ]
      : []),
  ];
  for (const ancho of ANCHOS) {
    for (const [ruta, nombre] of rutas) {
      await capturar(page, ruta, nombre, ancho);
    }
  }
});

test("capturas del paciente a 360, 768 y 1280", async ({ page }) => {
  test.setTimeout(120_000);
  await entrar(page, PACIENTE.correo, PACIENTE.contrasena);
  const rutas: [string, string][] = [
    ["/paciente/inicio", "paciente-inicio"],
    ["/paciente/mis-menus", "paciente-mis-menus"],
    ["/paciente/mi-nutriologo", "paciente-mi-nutriologo"],
    ["/paciente/mis-datos", "paciente-mis-datos"],
  ];
  for (const ancho of ANCHOS) {
    for (const [ruta, nombre] of rutas) {
      await capturar(page, ruta, nombre, ancho);
    }
  }
});

test("capturas de administración a 360, 768 y 1280", async ({ page }) => {
  test.setTimeout(120_000);
  await entrar(page, "admin@nutrismart.mx", "AdminNutri2026");
  const rutas: [string, string][] = [
    ["/admin/solicitudes", "admin-solicitudes"],
    ["/admin/nutriologos", "admin-nutriologos"],
    ["/admin/solicitudes-cambio", "admin-cambios"],
    ["/admin/catalogo-global", "admin-catalogo"],
  ];
  for (const ancho of ANCHOS) {
    for (const [ruta, nombre] of rutas) {
      await capturar(page, ruta, nombre, ancho);
    }
  }
});

test("capturas del acceso a 360, 768 y 1280", async ({ page }) => {
  test.setTimeout(90_000);
  for (const ancho of ANCHOS) {
    await capturar(page, "/login", "acceso-login", ancho);
    await capturar(page, "/registro/nutriologo", "acceso-registro", ancho);
  }
  expect(ANCHOS).toHaveLength(3);
});
