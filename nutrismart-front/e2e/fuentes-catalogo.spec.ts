import { expect, test } from "@playwright/test";

import { NUTRIOLOGO, apiGet, entrar, tokenApi } from "./ayudas";

type MenuResumen = { id: string; nombre: string };
type PaginaMenus = { items: MenuResumen[] };

test("el catálogo filtra por USDA, SMAE y BAM", async ({ page }) => {
  await entrar(page, NUTRIOLOGO.correo, NUTRIOLOGO.contrasena);
  await page.goto("/nutriologo/alimentos/catalogo");
  await expect(page.getByRole("heading", { name: "Catálogo" })).toBeVisible();

  const selector = page.getByRole("group", {
    name: "Filtrar por fuente de alimentos",
  });

  await selector.getByRole("button", { name: "SMAE" }).click();
  await page.waitForURL(/fuente=smae/);
  const smae = selector.getByRole("button", { name: "SMAE" });
  await expect(smae).toHaveAttribute("aria-pressed", "true");
  await expect
    .poll(() =>
      smae.evaluate((elemento) => getComputedStyle(elemento).backgroundColor),
    )
    .not.toBe("rgba(0, 0, 0, 0)");

  await page.getByLabel("Buscar").fill("Activia");
  await page.getByRole("button", { name: "Filtrar" }).click();
  await page.waitForURL((url) => url.searchParams.get("q") === "Activia");
  await expect(
    page.getByRole("heading", { name: "Activia natural sólido" }),
  ).toBeVisible();

  await page.goto("/nutriologo/alimentos/catalogo?fuente=bam");
  await expect(page.getByRole("heading", { name: "ABULON" })).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Activia natural sólido" }),
  ).toHaveCount(0);

  await page.goto("/nutriologo/alimentos/catalogo?fuente=usda");
  await expect(
    page.getByRole("heading", {
      name: "Almond milk, unsweetened, plain, shelf stable",
    }),
  ).toBeVisible();

  await selector.getByRole("button", { name: "Todas" }).click();
  await page.waitForURL((url) => !url.searchParams.has("fuente"));
});

test("la búsqueda de alimentos del menú respeta la fuente", async ({
  page,
  request,
}) => {
  const token = await tokenApi(
    request,
    NUTRIOLOGO.correo,
    NUTRIOLOGO.contrasena,
  );
  const menus = await apiGet<PaginaMenus>(
    request,
    token,
    "/api/v1/menus?page=1&size=100",
  );
  const menu = menus.items[0];
  test.skip(!menu, "Ejecuta npm run sembrar:menus para crear menús de prueba.");

  await entrar(page, NUTRIOLOGO.correo, NUTRIOLOGO.contrasena);

  await page.goto("/nutriologo/menus/nuevo");
  const selectorNuevo = page.getByRole("group", {
    name: "Filtrar por fuente de alimentos",
  });
  await selectorNuevo.getByRole("button", { name: "SMAE" }).click();
  await page.getByLabel("Buscar alimento").fill("Activia");
  await page.getByRole("button", { name: "Buscar" }).click();
  await expect(page.getByText(/Activia natural sólido/)).toBeVisible();

  await page.goto(`/nutriologo/menus/${menu.id}`);
  await page.getByRole("button", { name: "+ Agregar alimento" }).first().click();
  const selectorMenu = page.getByRole("group", {
    name: "Filtrar por fuente de alimentos",
  });
  await selectorMenu.getByRole("button", { name: "SMAE" }).click();
  await page.getByRole("combobox").first().fill("Activia");
  await expect(
    page.getByRole("option", { name: /Activia natural sólido/ }),
  ).toBeVisible();
});

test("el catálogo global del admin muestra y filtra las fuentes", async ({
  page,
}) => {
  await entrar(page, "admin@nutrismart.mx", "AdminNutri2026");
  await page.goto("/admin/catalogo-global");
  await expect(
    page.getByRole("heading", { name: "Catálogo global" }),
  ).toBeVisible();
  await expect(page.getByText("Fuentes del catálogo")).toBeVisible();
  await expect(page.getByText("Pendiente de implementar")).toHaveCount(0);

  const selector = page.getByRole("group", {
    name: "Filtrar por fuente de alimentos",
  });
  await selector.getByRole("button", { name: "SMAE" }).click();
  await page.waitForURL(/fuente=smae/);
  await page.getByLabel("Buscar en el catálogo global").fill("Activia");
  await page.getByRole("button", { name: "Filtrar" }).click();
  await page.waitForURL((url) => url.searchParams.get("q") === "Activia");
  await expect(
    page.getByRole("heading", { name: "Activia natural sólido" }),
  ).toBeVisible();
  await expect(
    page.getByText("Muestra de prueba SMAE").first(),
  ).toBeVisible();

  await page.getByLabel("Buscar en el catálogo global").fill("frijol");
  await page.getByRole("button", { name: "Filtrar" }).click();
  await page.waitForURL((url) => url.searchParams.has("q"));
  await expect(
    page.getByRole("heading", { name: "Frijol xpelón" }),
  ).toBeVisible();

  await page.getByRole("button", { name: "Editar" }).first().click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.getByRole("button", { name: "Cerrar diálogo" }).click();
  await expect(page.getByRole("dialog")).toHaveCount(0);

  await expect(page.getByText("Agregar alimento global")).toBeVisible();
});
