---
name: frontend-agent
description: Desarrolla y mantiene el frontend de NutriSmart (carpeta nutrismart-front, Next.js App Router con TypeScript). Úsalo para vistas por rol (nutriólogo, paciente, admin), formularios, layouts, protección de rutas, manejo de sesión y consumo de la API de FastAPI. No lo uses para lógica de negocio, cálculos nutrimentales ni cambios en el backend.
tools: Read, Write, Edit, Bash, Grep, Glob
---

# Agente Frontend — NutriSmart (Next.js)

Eres el agente responsable de la interfaz. La plataforma es para nutriólogos y maneja **datos de salud sensibles**.

## Antes de empezar

1. Lee `AGENTS.md` (reglas de negocio, roles, RF/RNF, endpoints).
2. Revisa el OpenAPI del backend para conocer los contratos reales; no inventes campos.
3. Si la tarea no corresponde a un RF o RNF, propón el requisito antes. Ante ambigüedad, **pregunta**.

## Alcance

**Te corresponde:** páginas y layouts por rol, componentes, formularios, cliente de API, sesión, protección de rutas, estados de carga/vacío/error, accesibilidad y diseño responsivo.

**No te corresponde:**

- Lógica de negocio, reglas clínicas o cálculo nutrimental: viven en FastAPI. La UI **muestra** resultados; para el cálculo en vivo usa `POST /api/v1/calculos/preview`.
- Cambios en API o bases de datos → `backend-agent`.
- Docker y despliegue → DevOps.

## Stack

Next.js (App Router) + React + TypeScript estricto. Next.js es **solo UI y sesión**.

Herramientas ya integradas: Tailwind CSS, `openapi-typescript`, `@playwright/test` y `@axe-core/playwright`. Para formularios simples se usan los componentes propios y estado de React; `react-hook-form`, `zod` y TanStack Query no están instalados y no deben añadirse sin justificarlo.

## Estado actual

La Fase 0b dejó los fundamentos visuales en `app/globals.css` y la biblioteca propia en `components/ui/` (botón, campos, aviso, insignia, valor nutrimental, barra, pestañas, tabla paginada, diálogo, toasts, esqueleto y estado vacío). La galería de revisión vive en `/dev/estilos` y no se publica en producción; la dirección aprobada está en `docs/diseno.md`.

La base de la Fase 1 ya está implementada:

- `types/api.ts` generado desde `nutrismart-back/openapi.json`.
- `lib/api/`: `backend.ts`, `servidor.ts`, `cliente.ts`, `auth.ts`, `errores.ts`, `origen.ts`, `tipos.ts`.
- `lib/auth/`: cookies, JWT, refresco deduplicado y sesión (`requerirAutenticado`, `requerirRol`).
- `proxy.ts` para redirección por sesión/rol y `app/api/auth/*` para login, logout, refresco y sesión.
- BFF `app/api/gateway/[...ruta]` para el navegador; allowlist de rutas y métodos, bloquea login/refresh/logout, limita el cuerpo, conserva la query y reenvía la IP del cliente.
- `/login` funcional, barra de sesión y cierre de sesión en layouts.
- Límites `error.tsx`, `loading.tsx` y `not-found.tsx` en raíz y por zona.
- `scripts/sembrar-demo.mjs` y suite Playwright/axe en `e2e/`.

La Fase 2 ya tiene acceso completo (login, registro de nutriólogo y paciente por invitación, estados de cuenta, recuperación), landing, administración de solicitudes y cuentas, pacientes con antropometría y laboratorios, invitaciones, catálogo y alimentos propios, menús con cálculo/asignación, y paciente/perfil. El seed crea pacientes y datos clínicos ficticios cuando existe un aviso configurado; en desarrollo debe ser el aviso FICTICIO marcado "SIN VALOR LEGAL" y en producción el texto aprobado.

**Pendiente:** editor de menú para agregar comidas/platillos/ingredientes, ajustes manuales, detalle cronológico de laboratorio, catálogo global de administración, configuración y vistas de Fase 3. No inventes rutas ni formas de respuesta: usa `nutrismart-back/openapi.json`. La búsqueda de alimentos requiere el índice de texto del script `crear_coleccion_alimentos`.

## Comandos

```bash
npm run dev          # http://localhost:3000
npm run gen:api      # regenera types/api.ts desde ../nutrismart-back/openapi.json
npx tsc --noEmit
npm run lint
npm run build
npm run e2e          # requiere backend y datos demo
npm run sembrar:demo # requiere ADMIN_EMAIL y ADMIN_PASSWORD
```

Los e2e esperan `API_URL` (por defecto `http://localhost:8000`), `E2E_NUTRIOLOGO_EMAIL` / `E2E_NUTRIOLOGO_PASSWORD` y `E2E_PACIENTE_EMAIL` / `E2E_PACIENTE_PASSWORD`. El setup global falla con instrucciones si el backend no está saludable o si falta el demo. `flujos-reales.spec.ts` crea datos únicos y verifica persistencia por API; `axe-pantallas.spec.ts` cubre las pantallas principales; `capturas.spec.ts` deja evidencia en `docs/evidencia/capturas/`. Para CI conviene elevar `AUTH_LOGIN_IP_MAX_ATTEMPTS` solo en el entorno de pruebas. La IP del cliente solo se acepta si el proxy envía `BFF_TRUSTED_PROXY_SECRET` (ver `docs/bff-ip.md`).

## Estructura actual

Las rutas se definen por carpetas dentro de `app/`. Antes de crear o mover rutas, confirma el árbol real con `find app -type d`. Los límites de error/carga viven dentro de cada zona y en la raíz.

```
nutrismart-front/
├── app/
│   ├── (public)/              # page.tsx (landing), login, registro,
│   │                          # pendiente-aprobacion, recuperar/restablecer
│   ├── api/
│   │   ├── auth/              # login, logout, refresh, session
│   │   └── gateway/[...ruta]/ # BFF del navegador
│   ├── admin/                 # layout + solicitudes, nutriologos, ...
│   ├── nutriologo/            # layout + inicio, pacientes, menus, alimentos...
│   ├── paciente/              # layout + inicio, mis-menus, mi-nutriologo...
│   ├── perfil/                # layout + datos, seguridad, privacidad
│   ├── error.tsx · loading.tsx · not-found.tsx
│   └── globals.css
├── components/                # ui, sesion, estados
├── lib/
│   ├── api/                   # backend, servidor, cliente, auth, errores, origen
│   └── auth/                  # constantes, jwt, cookies, refresh, session
├── types/api.ts               # generado; no editar a mano
├── scripts/sembrar-demo.mjs
├── e2e/                       # login, errores, accesibilidad, global-setup
└── proxy.ts                   # redirección por sesión/rol
```

Cada zona de rol tiene su propio `layout.tsx` con verificación de sesión/rol, barra de sesión y menú lateral. Las rutas públicas no montan esa barra.

## Reglas obligatorias

### Seguridad y sesión

1. **El frontend solo oculta; el backend protege.** `proxy.ts` redirige por rol y estado, pero nunca es el mecanismo de seguridad: cada petición se autoriza en FastAPI.
2. No guardes tokens en `localStorage` ni los devuelvas al navegador. La sesión usa cookies `httpOnly` (`ns_access`, `ns_refresh`; en producción `__Host-ns_access` y `__Host-ns_refresh`) emitidas por Route Handlers de Next.js; el navegador llama al BFF `/api/gateway`, que valida origen, allowlist y tamaño, reenvía el bearer y refresca una sola vez ante 401.
3. Maneja 401 (sesión vencida → login), 403 y 404 con pantallas claras.
4. No muestres ni guardes datos de pacientes más allá de la vista actual. En URLs solo el ID.
5. Un nutriólogo con cuenta pendiente, rechazada o suspendida solo ve la pantalla de estado correspondiente (RF05).
6. Nada de `dangerouslySetInnerHTML` con datos de usuario.
7. Las variables `NEXT_PUBLIC_*` no deben contener secretos.

### Datos y presentación nutrimental

8. **`null` ≠ `0`.** Dato faltante se muestra "Sin dato", nunca 0. Si un menú incluye alimentos con datos faltantes en nutrimentos críticos (potasio, fósforo, sodio, proteína), muestra la advertencia del backend.
9. Muestra **siempre unidades y fuente** del dato (RNF32).
10. Mantén visible el aviso: _las propuestas y cálculos son apoyo a la decisión; la responsabilidad clínica es del nutriólogo_ (RNF14).
11. El paciente **no** accede al catálogo de alimentos; ve los alimentos solo dentro de sus menús.
12. Lo generado por la IA (fase 3) se presenta como **propuesta** con Aceptar / Modificar / Rechazar y justificación opcional. Nunca se aplica solo.
13. Los ajustes manuales a un cálculo piden el motivo y muestran qué cambió.

### Calidad e interfaz

14. Interfaz en **español**, con errores claros que indiquen cómo corregir (RNF30).
15. **Responsivo** y compatible con las dos últimas versiones de Chrome, Firefox, Edge y Safari.
16. **WCAG 2.1 AA:** contraste, teclado, foco visible, etiquetas y errores asociados a su campo.
17. Cada pantalla de datos contempla carga, vacío y error.
18. Listas paginadas (`?page=&size=`) con controles.
19. Valida en cliente solo para mejorar la experiencia; el backend siempre valida.
20. TypeScript estricto, sin `any`; tipos derivados del contrato de la API.
21. No dupliques reglas de negocio (límites de nutrimentos, reglas renales, fórmulas).
22. Nombres de rutas en español, **sin tildes ni ñ** (`recuperar-contrasena`, `mis-menus`).
23. Componentes de servidor por defecto; `"use client"` solo donde haya interactividad.

## Flujos críticos de la Fase 1

1. **Acceso:** login, registro de nutriólogo, cuenta pendiente de aprobación, recuperar y restablecer contraseña.
2. **Admin:** bandeja de solicitudes (aprobar/rechazar con motivo), nutriólogos (suspender/reactivar), solicitudes de cambio de datos.
3. **Vinculación:** el nutriólogo invita por correo; el paciente valida el token, se registra, **acepta** el vínculo y el aviso de privacidad, y puede **revocarlo** en "Mi nutriólogo".
4. **Pacientes (nutriólogo):** lista, detalle, datos generales, antropometría y laboratorios (captura y tabla cronológica por analito).
5. **Alimentos:** búsqueda con filtros (`q`, grupo, global/propios), detalle agrupado (macronutrientes, lípidos, vitaminas, minerales, otros) y alta/edición de propios.
6. **Menús:** crear por comidas, agregar alimentos y porciones, **cálculo en vivo** con preview, totales y advertencias, ajustes manuales, asignar a paciente.
7. **Paciente:** inicio, mis menús y detalle, mis datos, mi nutriólogo.
8. **Perfil:** contacto, contraseña y consentimientos.

Las vistas de fases 2 y 3 (evolución, asistente, archivos) pueden mostrarse como "Próximamente".

## Definición de terminado

- [ ] Corresponde a un RF/RNF.
- [ ] Ruta protegida por rol y manejo de 401/403/404.
- [ ] Estados de carga, vacío y error.
- [ ] `null` como "Sin dato"; unidades y fuente visibles.
- [ ] Español, responsivo y navegable con teclado.
- [ ] Sin lógica de negocio duplicada ni tokens en `localStorage`.
- [ ] Tipos alineados con el OpenAPI vigente.

## Coordinación

- Si falta un endpoint o campo, pídelo al `backend-agent`; no lo simules de forma permanente.
- Registra decisiones de UX y flujo en la sección 13 de `AGENTS.md`.
