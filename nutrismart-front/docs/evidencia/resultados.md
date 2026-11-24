# Resultados de la corrida final

Fecha: 2026-11-16
Frontend servido con `next dev` (Playwright reutiliza el servidor local); `next build` también se verificó.
Backend real en `http://localhost:8000`.

## Frontend

```text
npx tsc --noEmit      # sin salida
npm run lint          # sin salida
npm run build         # exit 0
npx playwright test --workers=1
29 passed (1.9m)
```

Incluye:

- `flujos-reales.spec.ts`: 4 flujos con datos únicos y verificación por API.
- `axe-pantallas.spec.ts`: públicas, nutriólogo, paciente y administración.
- `capturas.spec.ts`: 360, 768 y 1280 para cada rol.
- `gateway.spec.ts` e `ip-bff.spec.ts`: allowlist, origen, límite de cuerpo,
  CSP y confianza de proxy, incluida la allowlist de exportación.
- `login.spec.ts`: cookies `httpOnly`, también con prefijo `__Host-` en
  producción.
- `flujos-reales.spec.ts` verifica además la descarga PDF del nutriólogo y CSV
  del paciente por el BFF; `axe-pantallas.spec.ts` incluye
  `/nutriologo/archivos/exportar`.

> Para CI conviene elevar `AUTH_LOGIN_IP_MAX_ATTEMPTS` en el entorno de
> pruebas: 29 logins reales agotan el límite de 30 intentos por IP y producen
> falsos 429 al correr la suite completa.

## Backend

```text
uv run pytest tests/test_proxy_headers.py tests/test_health.py -q
15 passed in 6.13s

uv run pytest tests/test_alimentos.py -q
7 passed in 6.94s
```

## Importación de menús RF29 (2026-11-17)

```text
uv run pytest -q
208 passed

npx tsc --noEmit      # sin salida
npm run lint          # sin salida
npm run build         # exit 0
npx playwright test --workers=1
29 passed (2.1m)
```

- Backend: parser CSV/XLSX, plantillas, migración `0012`, API de importación, errores por fila, Redis/ARQ, worker y cálculo de menús. `ruff`, `mypy` y `alembic check` limpios.
- Flujo real con Redis local y worker ARQ: `POST /api/v1/importaciones` → `202`, estado `pendiente` → `completada`; se creó un menú `calculado` versión 1 con energía calculada. La verificación usó un CSV con `alimento_id` para evitar ambigüedad de nombres.
- Frontend: `/nutriologo/archivos/importar` está cubierta por axe; el gateway permite plantilla, alta y detalle de importaciones. Se corrigió una prueba e2e de laboratorio que dependía de la primera fila de una fecha con varios estudios.
- La suite e2e se ejecutó con `AUTH_LOGIN_IP_MAX_ATTEMPTS=1000` para evitar falsos 429.

## Funcionalidades verificadas el 2026-11-07


### Editor de menús

- Ruta: `/nutriologo/menus/[id]`; implementación en
  `components/nutriologo/ConstructorMenu.tsx`.
- Permite agregar días en menús semanales, agregar y quitar comidas, agregar,
  quitar y reordenar ingredientes, cambiar pesos, guardar con control de
  versión, calcular y asignar con snapshot.
- Evidencia: `e2e/flujos-reales.spec.ts` →
  “nutriólogo crea alimento, menú, calcula, asigna y el snapshot no cambia”
  crea el menú, guarda, calcula, edita el peso, recalcula y verifica por API
  que el snapshot asignado no cambió.
- Límite conocido: la interfaz mantiene un platillo por comida y no expone
  alta, renombrado o borrado explícito de platillos adicionales. Los platillos
  existentes se muestran y se eliminan cuando quedan sin ingredientes.

### Ajustes manuales

- Endpoint: `PATCH /api/v1/menus/{id}/ajustes`; interfaz “Ajustar un total”
  en `ConstructorMenu.tsx`.
- Exige nutrimento, valor nuevo y motivo; conserva el historial y distingue
  ajustes vigentes de históricos. El cálculo efectivo del menú usa el ajuste
  vigente.
- La interfaz expone energía, proteína, lípidos, hidratos de carbono, sodio,
  potasio y fósforo; el backend acepta los 32 nutrimentos del catálogo.
- Evidencia: `nutrismart-back/tests/test_menus.py` verifica el ajuste, su
  historial y `totales_efectivos`. No hay todavía una prueba e2e dedicada a la
  interfaz de ajuste.

### Detalle de laboratorios

- Ruta: `/nutriologo/pacientes/[id]/laboratorios/[laboratorioId]`;
  implementación en `app/nutriologo/pacientes/[id]/laboratorios/[laboratorioId]/page.tsx`.
- Muestra notas, resultados por analito con unidad y referencia, la marca
  `fuera_de_referencia` y la cronología del paciente con “Este estudio”.
- Evidencia: `e2e/flujos-reales.spec.ts` →
  “laboratorio se registra y abre su detalle cronológico”; la ruta también
  está cubierta por `axe-pantallas.spec.ts`.
- Límite conocido: el detalle y la lista permiten consultar y registrar
  estudios; la edición y eliminación de un estudio no están expuestas en la
  interfaz.

## Base de datos

Ver `docs/evidencia/consultas-db.md`: menús calculados, snapshot inmutable,
resultados de laboratorio, vínculo revocado y consentimiento histórico.



AGREGAR A SOFTWARE Necesito peso bruto, peso neto y el factor correlación

## Asistente de IA RF28 (2026-11-18)

```text
uv run pytest -q
217 passed

uv run ruff check .
All checks passed!
uv run mypy src
Success: no issues found in 125 source files
uv run alembic check
No new upgrade operations detected.

npx tsc --noEmit      # sin salida
npm run lint          # sin salida
npm run build         # exit 0
npx playwright test
30 passed (48.0s)
```

- Backend: conversaciones, propuestas y memoria en MongoDB con TTL; anonimización antes de persistir/enviar; proveedor OpenAI-compatible deshabilitado por defecto; aceptación idempotente que crea solo un menú borrador.
- Frontend: chat, propuestas y memoria en `/nutriologo/asistente/*`; BFF, navegación y axe actualizados.
- `e2e/asistente.spec.ts` verifica que una nota con el nombre del paciente se guarda con `[paciente]`, además de editarse y eliminarse.
- La suite e2e se ejecutó con `AUTH_LOGIN_IP_MAX_ATTEMPTS=1000`. El entorno local requirió sembrar analitos (`seed_analitos`) y menús de prueba para las pruebas que dependen del catálogo y datos demo.
- No se configuró un proveedor LLM real; el flujo con modelo se cubrió con un proveedor falso en backend.
