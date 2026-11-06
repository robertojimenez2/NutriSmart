import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test("la pantalla de acceso no tiene hallazgos graves de accesibilidad", async ({
  page,
}) => {
  await page.goto("/login");
  await expect(
    page.getByRole("heading", { name: "Iniciar sesión" }),
  ).toBeVisible();

  const resultado = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();

  const graves = resultado.violations.filter(
    (hallazgo) =>
      hallazgo.impact === "serious" || hallazgo.impact === "critical",
  );

  expect(graves).toEqual([]);
});
