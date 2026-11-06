# Resultados de la corrida final

Fecha: 2026-11-05
Frontend servido con `next build && next start` (producción local).
Backend real en `http://localhost:8000`.

## Frontend

```text
npx tsc --noEmit      # sin salida
npm run lint          # sin salida
npm run build         # exit 0
npx playwright test --workers=1
24 passed (1.8m)
```

Incluye:

- `flujos-reales.spec.ts`: 4 flujos con datos únicos y verificación por API.
- `axe-pantallas.spec.ts`: públicas, nutriólogo, paciente y administración.
- `capturas.spec.ts`: 360, 768 y 1280 para cada rol.
- `gateway.spec.ts` e `ip-bff.spec.ts`: allowlist, origen, límite de cuerpo,
  CSP y confianza de proxy.
- `login.spec.ts`: cookies `httpOnly`, también con prefijo `__Host-` en
  producción.

## Backend

```text
uv run pytest tests/test_proxy_headers.py tests/test_health.py -q
15 passed in 6.13s

uv run pytest tests/test_alimentos.py -q
7 passed in 6.94s
```

## Base de datos

Ver `docs/evidencia/consultas-db.md`: menús calculados, snapshot inmutable,
resultados de laboratorio, vínculo revocado y consentimiento histórico.
