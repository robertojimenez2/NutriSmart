import { expect, test, type APIRequestContext } from "@playwright/test";

import { API, NUTRIOLOGO, entrar, identificador, tokenApi } from "./ayudas";

type Paciente = {
  id: string;
  nombre: string;
  apellidos: string;
  correo: string;
};
type Pagina<T> = { items: T[] };

async function pacienteAna(request: APIRequestContext): Promise<Paciente> {
  const token = await tokenApi(
    request,
    NUTRIOLOGO.correo,
    NUTRIOLOGO.contrasena,
  );
  const respuesta = await request.get(`${API}/api/v1/pacientes?size=100`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  expect(respuesta.ok()).toBe(true);
  const datos = (await respuesta.json()) as Pagina<Paciente>;
  const ana = datos.items.find(
    (item) => item.correo === "ana.lopez@nutrismart.mx",
  );
  expect(ana, "Ana debe existir en el seed demo").toBeTruthy();
  return ana!;
}

test("la memoria del asistente se crea, anonimiza, edita y elimina", async ({
  page,
  request,
}) => {
  test.setTimeout(90_000);
  const id = identificador();
  const ana = await pacienteAna(request);
  const contenidoInicial = `${ana.nombre} ${ana.apellidos} prefiere desayunos salados ${id}`;
  const contenidoEditado = `Nota actualizada ${id}`;

  await entrar(page, NUTRIOLOGO.correo, NUTRIOLOGO.contrasena);
  await page.goto("/nutriologo/asistente/memoria");

  await page.locator("#memoria-paciente").selectOption(ana.id);
  await page.locator("#memoria-contenido").fill(contenidoInicial);
  await page.getByRole("button", { name: "Agregar nota" }).click();
  await expect(
    page.getByText("Nota agregada a la memoria revisable."),
  ).toBeVisible();
  const nota = page
    .locator(".asistente-memoria__item")
    .filter({ hasText: `[paciente] prefiere desayunos salados ${id}` });
  await expect(nota).toBeVisible();
  const textoNota = nota
    .locator("p")
    .filter({ hasText: `[paciente] prefiere desayunos salados ${id}` });
  await expect(textoNota).toBeVisible();
  await expect(textoNota).not.toContainText(`${ana.nombre} ${ana.apellidos}`);

  await nota.getByRole("button", { name: "Editar" }).click();
  await page.getByRole("textbox", { name: "Editar nota" }).fill(contenidoEditado);
  await page.getByRole("button", { name: "Guardar" }).click();
  await expect(page.getByText("Nota actualizada.")).toBeVisible();
  const actualizada = page
    .locator(".asistente-memoria__item")
    .filter({ hasText: contenidoEditado });
  await expect(actualizada).toBeVisible();

  await actualizada.getByRole("button", { name: "Eliminar" }).click();
  const dialogo = page.getByRole("dialog", { name: "Eliminar nota" });
  await expect(dialogo).toBeVisible();
  await dialogo
    .getByRole("button", { name: "Confirmar eliminación" })
    .click();
  await expect(page.getByText("Nota eliminada.")).toBeVisible();
  await expect(actualizada).toHaveCount(0);
});
