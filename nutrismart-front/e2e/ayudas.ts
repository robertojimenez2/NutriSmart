import { expect, type APIRequestContext, type Page } from "@playwright/test";

export const API = (
  process.env.API_URL ?? "http://localhost:8000"
).replace(/\/+$/, "");

export const NUTRIOLOGO = {
  correo: process.env.E2E_NUTRIOLOGO_EMAIL ?? "maria.ruiz@nutrismart.mx",
  contrasena: process.env.E2E_NUTRIOLOGO_PASSWORD ?? "DemoNutri2026",
};

export const PACIENTE = {
  correo: process.env.E2E_PACIENTE_EMAIL ?? "ana.lopez@nutrismart.mx",
  contrasena: process.env.E2E_PACIENTE_PASSWORD ?? "DemoPaciente2026",
};

export function identificador(): string {
  return `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
}

export function hoyLocal(): string {
  return new Intl.DateTimeFormat("en-CA", {
    timeZone: "America/Mexico_City",
  }).format(new Date());
}

export async function entrar(
  page: Page,
  correo: string,
  contrasena: string,
): Promise<void> {
  await page.goto("/login");
  await page.getByLabel("Correo electrónico").fill(correo);
  await page.getByLabel("Contraseña").fill(contrasena);
  await page.getByRole("button", { name: "Entrar" }).click();
  await page.waitForURL(/\/(nutriologo|paciente|admin)\//);
}

export async function tokenApi(
  request: APIRequestContext,
  correo: string,
  contrasena: string,
): Promise<string> {
  const respuesta = await request.post(`${API}/api/v1/auth/login`, {
    data: { correo, contrasena },
  });
  expect(respuesta.ok(), `login API de ${correo}: ${respuesta.status()}`).toBe(
    true,
  );
  const cuerpo = (await respuesta.json()) as { access_token: string };
  return cuerpo.access_token;
}

export async function apiGet<T>(
  request: APIRequestContext,
  token: string,
  ruta: string,
): Promise<T> {
  const respuesta = await request.get(`${API}${ruta}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  expect(respuesta.ok(), `GET ${ruta}: ${respuesta.status()}`).toBe(true);
  return (await respuesta.json()) as T;
}

export async function apiEstado(
  request: APIRequestContext,
  token: string,
  ruta: string,
): Promise<number> {
  const respuesta = await request.get(`${API}${ruta}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  return respuesta.status();
}
