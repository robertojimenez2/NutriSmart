import { expect, test, type APIRequestContext } from "@playwright/test";

import {
  API,
  PACIENTE,
  entrar,
  hoyLocal,
  identificador,
  tokenApi,
} from "./ayudas";

type Paciente = { id: string; nombre: string; apellidos: string; correo: string };
type Pagina<T> = { items: T[]; total: number };
type Menu = {
  id: string;
  nombre: string;
  version: number;
  estado: string;
  totales_efectivos: Record<string, number | null> | null;
  estructura: {
    dias: {
      comidas: {
        platillos: { ingredientes: { nombre: string; peso_g: number }[] }[];
      }[];
    }[];
  };
};
type MenuPaciente = {
  id: string;
  menu_id: string;
  nombre: string;
  snapshot: {
    version: number;
    estructura: Menu["estructura"];
    totales_efectivos: Record<string, number | null>;
  };
};
type Vinculo = { estado_vinculo: string };
type AdminNutriologo = { id: string; correo: string; estado: string };

async function idDeAna(request: APIRequestContext): Promise<string> {
  const token = await tokenApi(
    request,
    process.env.E2E_NUTRIOLOGO_EMAIL ?? "maria.ruiz@nutrismart.mx",
    process.env.E2E_NUTRIOLOGO_PASSWORD ?? "DemoNutri2026",
  );
  const pacientes = await request.get(`${API}/api/v1/pacientes?size=100`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  expect(pacientes.ok()).toBe(true);
  const datos = (await pacientes.json()) as Pagina<Paciente>;
  const ana = datos.items.find(
    (paciente) =>
      paciente.correo === PACIENTE.correo || paciente.nombre === "Ana",
  );
  expect(ana, "Ana debe existir en el seed demo").toBeTruthy();
  return ana!.id;
}

test.describe("flujos reales con persistencia", () => {
  test("nutriólogo crea alimento, menú, calcula, asigna y el snapshot no cambia", async ({
    page,
    browser,
    request,
  }) => {
    test.setTimeout(120_000);
    const id = identificador();
    const alimento = `Avena E2E ${id}`;
    const menuNombre = `Menú E2E ${id}`;
    const pacienteId = await idDeAna(request);

    await entrar(
      page,
      process.env.E2E_NUTRIOLOGO_EMAIL ?? "maria.ruiz@nutrismart.mx",
      process.env.E2E_NUTRIOLOGO_PASSWORD ?? "DemoNutri2026",
    );

    await page.goto("/nutriologo/alimentos/mis-alimentos");
    await page.getByText("Nuevo alimento propio").click();
    await page.getByLabel("Nombre").fill(alimento);
    await page.getByLabel("Energía (kcal)").fill("389");
    await page.getByLabel("Proteína (g)").fill("16.9");
    await page.getByLabel("Lípidos (g)").fill("6.9");
    await page.getByLabel("Carbohidratos (g)").fill("66.3");
    await page.getByLabel("Sodio (mg)").fill("2");
    await page.getByLabel("Potasio (mg)").fill("429");
    await page.getByRole("button", { name: "Crear alimento propio" }).click();
    await expect(page.getByText("Alimento propio creado.")).toBeVisible();

    await page.goto("/nutriologo/menus/nuevo");
    await page.getByLabel("Nombre del menú").fill(menuNombre);
    await page.getByLabel("Descripción").fill("Flujo e2e de persistencia");
    await page.getByLabel("Buscar alimento").fill(alimento);
    await page.getByRole("button", { name: "Buscar" }).click();
    const fila = page.getByRole("listitem").filter({ hasText: alimento });
    await expect(fila).toBeVisible();
    await fila.getByRole("button", { name: "Elegir" }).click();
    await page.getByLabel(new RegExp(`Peso de ${alimento}`)).fill("150");
    await page.getByRole("button", { name: "Crear menú" }).click();
    await page.waitForURL(/\/nutriologo\/menus\/[0-9a-f-]+$/);
    const menuId = page.url().split("/").pop()!;

    await expect(page.getByRole("status")).toContainText("Cálculo actualizado", {
      timeout: 20_000,
    });
    await page.getByRole("button", { name: "Guardar cambios" }).click();
    await expect(page.getByText("Borrador guardado.")).toBeVisible();
    await page.getByRole("button", { name: "Calcular menú" }).click();
    await expect(page.getByText("Menú calculado y vigente.")).toBeVisible();

    await page.getByRole("button", { name: "Asignar menú" }).click();
    const dialogoAsignar = page.getByRole("dialog", { name: "Asignar menú" });
    await dialogoAsignar.getByLabel("Paciente").selectOption(pacienteId);
    await dialogoAsignar.getByLabel("Fecha de inicio").fill(hoyLocal());
    await dialogoAsignar
      .getByRole("button", { name: "Confirmar asignación" })
      .click();
    await expect(
      page.getByText("El paciente recibió una copia fija."),
    ).toBeVisible();

    const tokenNutriologo = await tokenApi(
      request,
      process.env.E2E_NUTRIOLOGO_EMAIL ?? "maria.ruiz@nutrismart.mx",
      process.env.E2E_NUTRIOLOGO_PASSWORD ?? "DemoNutri2026",
    );
    const menu = await (async () => {
      const r = await request.get(`${API}/api/v1/menus/${menuId}`, {
        headers: { Authorization: `Bearer ${tokenNutriologo}` },
      });
      expect(r.ok()).toBe(true);
      return (await r.json()) as Menu;
    })();
    expect(menu.estado).toBe("calculado");
    expect(menu.totales_efectivos).not.toBeNull();
    const energia = menu.totales_efectivos?.energia_kcal;
    expect(energia).toBeGreaterThan(0);

    const tokenPaciente = await tokenApi(
      request,
      PACIENTE.correo,
      PACIENTE.contrasena,
    );
    const menusAntes = await (async () => {
      const r = await request.get(`${API}/api/v1/pacientes/me/menus?size=50`, {
        headers: { Authorization: `Bearer ${tokenPaciente}` },
      });
      expect(r.ok()).toBe(true);
      return (await r.json()) as Pagina<MenuPaciente>;
    })();
    const asignado = menusAntes.items.find((item) => item.menu_id === menuId);
    expect(asignado, "el paciente debe recibir la asignación").toBeTruthy();
    expect(asignado!.snapshot.totales_efectivos.energia_kcal).toBe(energia);
    expect(
      JSON.stringify(asignado!.snapshot.estructura),
    ).toContain('"peso_g":150');

    const pdfNutriologo = await page.request.get(
      `/api/gateway/api/v1/menus/${menuId}/exportar?formato=pdf`,
    );
    expect(pdfNutriologo.status()).toBe(200);
    expect(pdfNutriologo.headers()["content-type"]).toContain("application/pdf");
    expect(Buffer.from(await pdfNutriologo.body()).subarray(0, 4).toString()).toBe(
      "%PDF",
    );

    await page.getByLabel("Peso (g)").fill("200");
    const estadoAutoguardado = page.locator(
      ".menu-constructor__estado-autoguardado",
    );
    await expect(estadoAutoguardado).toHaveText(
      "Cambios pendientes de guardar",
    );
    await expect(estadoAutoguardado).toHaveText("Guardado", {
      timeout: 10_000,
    });
    await page.getByRole("button", { name: "Calcular menú" }).click();
    await expect(page.getByText("Menú calculado y vigente.")).toBeVisible();

    const menusDespues = await (async () => {
      const r = await request.get(`${API}/api/v1/pacientes/me/menus?size=50`, {
        headers: { Authorization: `Bearer ${tokenPaciente}` },
      });
      expect(r.ok()).toBe(true);
      return (await r.json()) as Pagina<MenuPaciente>;
    })();
    const snapshot = menusDespues.items.find((item) => item.menu_id === menuId);
    expect(snapshot!.snapshot.version).toBe(asignado!.snapshot.version);
    expect(
      JSON.stringify(snapshot!.snapshot.estructura),
    ).toContain('"peso_g":150');
    expect(
      JSON.stringify(snapshot!.snapshot.estructura),
    ).not.toContain('"peso_g":200');

    const contextoPaciente = await browser.newContext();
    const paginaPaciente = await contextoPaciente.newPage();
    await entrar(paginaPaciente, PACIENTE.correo, PACIENTE.contrasena);
    await paginaPaciente.goto("/paciente/mis-menus");
    await paginaPaciente.getByRole("link", { name: menuNombre }).click();
    await expect(
      paginaPaciente.getByRole("heading", { name: menuNombre }),
    ).toBeVisible();
    await expect(paginaPaciente.getByText(/150 g/)).toBeVisible();
    const csvPaciente = await paginaPaciente.request.get(
      `/api/gateway/api/v1/pacientes/me/menus/${asignado!.id}/exportar?formato=csv`,
    );
    expect(csvPaciente.status()).toBe(200);
    expect(csvPaciente.headers()["content-type"]).toContain("text/csv");
    expect(await csvPaciente.text()).toContain("TOTAL DEL MENÚ");
    await contextoPaciente.close();
  });

  test("invitación, consentimiento, vínculo y revocación por el paciente", async ({
    page,
    browser,
    request,
  }) => {
    test.setTimeout(120_000);
    const id = identificador();
    const correo = `paciente.e2e.${id}@example.com`;

    await entrar(
      page,
      process.env.E2E_NUTRIOLOGO_EMAIL ?? "maria.ruiz@nutrismart.mx",
      process.env.E2E_NUTRIOLOGO_PASSWORD ?? "DemoNutri2026",
    );
    await page.goto("/nutriologo/pacientes/invitar");
    await page.getByLabel("Correo del paciente").fill(correo);
    await page.getByRole("button", { name: "Enviar invitación" }).click();
    const enlace = await page
      .getByText(/registro\/paciente\?token=/)
      .innerText();
    expect(enlace).toContain("token=");

    const contextoPaciente = await browser.newContext();
    const paciente = await contextoPaciente.newPage();
    await paciente.goto(enlace);
    await paciente.getByLabel("Nombre").fill("Paciente");
    await paciente.getByLabel("Apellidos").fill(`E2E ${id}`);
    await paciente.getByLabel("Fecha de nacimiento").fill("1990-01-01");
    await paciente.locator("#paciente-contrasena").fill("DemoPaciente2026");
    await paciente.locator("#paciente-confirmar").fill("DemoPaciente2026");
    await paciente.getByRole("button", { name: "Crear cuenta" }).click();
    await expect(paciente.getByText("Cuenta creada")).toBeVisible();

    await paciente
      .getByRole("link", { name: "Iniciar sesión", exact: true })
      .click();
    await paciente.getByLabel("Correo electrónico").fill(correo);
    await paciente.getByLabel("Contraseña").fill("DemoPaciente2026");
    await paciente.getByRole("button", { name: "Entrar" }).click();
    await paciente.waitForURL(/\/paciente\//);

    await paciente.goto("/paciente/mi-nutriologo");
    await paciente
      .getByLabel("He leído y acepto el aviso de privacidad vigente.")
      .check();
    await paciente
      .getByLabel(
        "Consiento el tratamiento de mis datos personales sensibles de salud.",
      )
      .check();
    await paciente
      .getByRole("button", { name: "Aceptar vínculo y aviso" })
      .click();
    await expect(
      paciente.getByRole("button", { name: "Revocar vínculo" }),
    ).toBeVisible();

    const tokenPaciente = await tokenApi(request, correo, "DemoPaciente2026");
    const vinculoActivo = await (async () => {
      const r = await request.get(`${API}/api/v1/pacientes/me/vinculo`, {
        headers: { Authorization: `Bearer ${tokenPaciente}` },
      });
      expect(r.ok()).toBe(true);
      return (await r.json()) as Vinculo;
    })();
    expect(vinculoActivo.estado_vinculo).toBe("activo");

    await paciente.getByRole("button", { name: "Revocar vínculo" }).click();
    await paciente.getByRole("button", { name: "Sí, revocar" }).click();
    await expect(paciente.getByText("Revocaste el vínculo.")).toBeVisible();

    const vinculoRevocado = await (async () => {
      const r = await request.get(`${API}/api/v1/pacientes/me/vinculo`, {
        headers: { Authorization: `Bearer ${tokenPaciente}` },
      });
      expect(r.ok()).toBe(true);
      return (await r.json()) as Vinculo;
    })();
    expect(vinculoRevocado.estado_vinculo).toBe("revocado");
    await contextoPaciente.close();
  });

  test("administración aprueba, aísla datos clínicos y suspende una cuenta", async ({
    page,
    browser,
    request,
  }) => {
    test.setTimeout(120_000);
    const id = identificador();
    const correo = `nutri.e2e.${id}@example.com`;
    const contrasena = "DemoNutri2026";
    const pacienteId = await idDeAna(request);

    await page.goto("/registro/nutriologo");
    await page.getByLabel("Nombre").fill("Nutriólogo");
    await page.getByLabel("Apellidos").fill(`E2E ${id}`);
    await page.getByLabel("Correo electrónico").fill(correo);
    await page
      .getByLabel("Cédula profesional")
      .fill(`E2E-${id}`);
    await page.locator("#registro-contrasena").fill(contrasena);
    await page.locator("#registro-confirmar").fill(contrasena);
    await page.getByRole("button", { name: "Enviar solicitud" }).click();
    await expect(page.getByText("Solicitud recibida")).toBeVisible();

    await page.goto("/login");
    await page.getByLabel("Correo electrónico").fill("admin@nutrismart.mx");
    await page.getByLabel("Contraseña").fill("AdminNutri2026");
    await page.getByRole("button", { name: "Entrar" }).click();
    await page.waitForURL(/\/admin\//);

    await page.goto("/admin/solicitudes");
    const solicitud = page.locator("section.panel").filter({ hasText: correo });
    await expect(solicitud).toBeVisible();
    await solicitud.getByRole("button", { name: "Aprobar" }).click();
    await expect(solicitud).toHaveCount(0);

    const tokenAdmin = await tokenApi(
      request,
      "admin@nutrismart.mx",
      "AdminNutri2026",
    );
    const cuentas = await (async () => {
      const r = await request.get(
        `${API}/api/v1/admin/nutriologos?busqueda=${encodeURIComponent(correo)}`,
        { headers: { Authorization: `Bearer ${tokenAdmin}` } },
      );
      expect(r.ok()).toBe(true);
      return (await r.json()) as Pagina<AdminNutriologo>;
    })();
    expect(cuentas.items[0]?.estado).toBe("activo");

    const tokenNuevo = await tokenApi(request, correo, contrasena);
    const accesoAJeno = await (async () => {
      const r = await request.get(
        `${API}/api/v1/pacientes/${pacienteId}/laboratorios`,
        { headers: { Authorization: `Bearer ${tokenNuevo}` } },
      );
      return r.status();
    })();
    expect(accesoAJeno).toBe(404);

    const contextoNuevo = await browser.newContext();
    const paginaNueva = await contextoNuevo.newPage();
    await entrar(paginaNueva, correo, contrasena);
    await contextoNuevo.close();

    await page.goto(
      `/admin/nutriologos?q=${encodeURIComponent(correo)}`,
    );
    const cuenta = page.locator("section.panel").filter({ hasText: correo });
    await expect(cuenta).toBeVisible();
    await cuenta.getByRole("button", { name: "Suspender" }).click();
    await expect(cuenta.getByText("Suspendido")).toBeVisible();

    const bloqueado = await request.get(
      `${API}/api/v1/pacientes/${pacienteId}/laboratorios`,
      { headers: { Authorization: `Bearer ${tokenNuevo}` } },
    );
    expect(bloqueado.status()).toBe(403);

    const loginBloqueado = await request.post(`${API}/api/v1/auth/login`, {
      data: { correo, contrasena },
    });
    expect(loginBloqueado.ok()).toBe(false);
  });

  test("laboratorio se registra y abre su detalle cronológico", async ({
    page,
    request,
  }) => {
    test.setTimeout(90_000);
    const id = identificador();
    const notas = `Estudio E2E ${id}`;
    const pacienteId = await idDeAna(request);
    const fecha = hoyLocal();

    await entrar(
      page,
      process.env.E2E_NUTRIOLOGO_EMAIL ?? "maria.ruiz@nutrismart.mx",
      process.env.E2E_NUTRIOLOGO_PASSWORD ?? "DemoNutri2026",
    );
    await page.goto(`/nutriologo/pacientes/${pacienteId}/laboratorios`);
    await page.getByRole("button", { name: "Guardar estudio" }).click();
    await expect(page.locator(".resumen-errores")).toContainText(
      "Agrega al menos un resultado de laboratorio.",
    );
    await expect(
      page
        .locator("#laboratorio-resultados")
        .getByText("Agrega al menos un resultado de laboratorio."),
    ).toBeVisible();
    const valor = page.getByLabel("Valor");
    await valor.pressSequentially("abc");
    await valor.blur();
    await expect(valor).toHaveAttribute("aria-invalid", "true");
    await expect(page.locator("#laboratorio-valor-0-error")).toContainText(
      "Ingresa un número.",
    );
    await page.getByLabel("Fecha del estudio").fill(fecha);
    await page.getByLabel("Notas").fill(notas);
    await page
      .getByLabel("Analito")
      .selectOption({ label: "Glucosa sérica (mg/dL)" });
    await valor.fill("95");
    await page.getByRole("button", { name: "Guardar estudio" }).click();
    await expect(page.getByText("Estudio guardado.")).toBeVisible();

    await page
      .getByRole("listitem")
      .filter({ hasText: notas })
      .getByRole("link", { name: fecha })
      .click();
    await page.waitForURL(/\/laboratorios\/[0-9a-f-]+$/);
    await expect(
      page.getByRole("heading", { name: "Resultados del estudio" }),
    ).toBeVisible();
    await expect(
      page.getByText("Glucosa sérica", { exact: true }),
    ).toBeVisible();
    await expect(
      page
        .locator("section")
        .filter({ has: page.getByRole("heading", { name: "Notas" }) })
        .getByText(notas, { exact: true }),
    ).toBeVisible();
    await expect(
      page.getByRole("heading", { name: "Cronología del paciente" }),
    ).toBeVisible();
    await expect(page.getByText("Este estudio")).toBeVisible();
  });
});
