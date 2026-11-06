import { request } from "@playwright/test";

const API = (process.env.API_URL ?? "http://localhost:8000").replace(/\/+$/, "");

export default async function globalSetup(): Promise<void> {
  const contexto = await request.newContext();

  try {
    const salud = await contexto.get(`${API}/api/v1/health`);
    if (!salud.ok()) {
      throw new Error(
        [
          `El backend no está saludable en ${API}/api/v1/health (${salud.status()}).`,
          "Levanta PostgreSQL, MongoDB y la API antes de correr e2e:",
          "  docker compose up -d",
          "  cd nutrismart-back && uv run alembic upgrade head && uv run fastapi dev app/main.py",
        ].join("\n"),
      );
    }

    const correo =
      process.env.E2E_NUTRIOLOGO_EMAIL ?? "maria.ruiz@nutrismart.mx";
    const contrasena =
      process.env.E2E_NUTRIOLOGO_PASSWORD ?? "DemoNutri2026";
    const acceso = await contexto.post(`${API}/api/v1/auth/login`, {
      data: { correo, contrasena },
    });

    if (!acceso.ok()) {
      throw new Error(
        [
          `No se pudo iniciar sesión con ${correo} (${acceso.status()}).`,
          "Ejecuta primero: npm run sembrar:demo",
          "y exporta ADMIN_EMAIL / ADMIN_PASSWORD del administrador inicial.",
        ].join("\n"),
      );
    }
  } finally {
    await contexto.dispose();
  }
}
