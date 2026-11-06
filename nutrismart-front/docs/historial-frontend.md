# Historial del frontend

Bitácora de entregas de `nutrismart-front`. Las decisiones de diseño viven en
`docs/diseno.md`; las de arquitectura, en la sección 13 de `AGENTS.md` de la
raíz.

## 04-11-2026, Fase 2: acceso, administración, pacientes, menús y perfil

**Entregado**

- Acceso completo: registro de nutriólogo, registro de paciente por invitación
  con validación del token, cuenta pendiente/rechazada/suspendida, recuperar
  contraseña y restablecer con el token limpiado de la URL.
- Landing pública con una etiqueta nutrimental de ejemplo marcada como
  ilustrativa y sin promesas clínicas.
- Perfil: datos de contacto y solicitudes de cambio de nombre/cédula,
  seguridad con cierre de sesiones y privacidad. Administración puede aprobar o
  rechazar solicitudes de cambio.
- Administración: bandeja de solicitudes de alta, cuentas de nutriólogo con
  suspensión/reactivación y cambios de datos.
- Nutriólogo: inicio con conteos, lista y detalle de pacientes, invitaciones,
  antropometría con IMC del servidor, laboratorios, catálogo y alimentos
  propios, menús con cálculo y asignación.
- Paciente: inicio, mis datos, mis menús con la copia fija y detalle de
  ingredientes, y mi nutriólogo con aceptación/revocación del vínculo.
- Menú nuevo: exige el primer ingrediente porque la API rechaza menús con
  días, comidas, platillos o ingredientes vacíos. El cálculo y la asignación se
  hacen desde el detalle.
- Índice de texto de alimentos: se ejecutó
  `python -m nutrismart_back.scripts.crear_coleccion_alimentos` en desarrollo.
  Sin ese índice, `GET /alimentos?q=` devuelve 500. Debe formar parte del
  despliegue.
- e2e nuevos para las vistas principales de nutriólogo, administración y
  paciente.

**Comprobaciones**

- `npx tsc --noEmit`, `npm run lint` y `npm run build`: limpios.
- `11 passed` en Playwright.
- Smoke autenticado con `curl` para las rutas de los tres roles.

**Pendiente**

- Editor de menú para agregar/quitar comidas, platillos e ingredientes después
  de crearlo; ajustes manuales con motivo.
- Detalle cronológico de laboratorio por analito y edición de registros.
- Catálogo global de administración, configuración del nutriólogo y las vistas
  de Fase 3 (evolución, asistente y archivos) siguen como marcadores.
- El catálogo global de alimentos está vacío en esta base; los nutriólogos
  pueden crear alimentos propios desde “Mis alimentos”.

## 04-11-2026, cierre de pendientes previos a la Fase 2

**Entregado**

- IP real del navegador a través del BFF: el gateway toma la última IP válida
  de `X-Forwarded-For` (o `X-Real-IP`), reenvía una sola IP al backend y el
  backend solo confía en ella cuando el origen es el BFF. El Dockerfile de la
  API declara `--proxy-headers --forwarded-allow-ips` desde
  `FORWARDED_ALLOW_IPS`. Pruebas nuevas demuestran contadores de login y
  recuperación separados para dos IPs.
- Aviso de privacidad FICTICIO de desarrollo, marcado "SIN VALOR LEGAL", solo
  en `.env` local. `.env.example` conserva las variables vacías y producción
  sigue sin arrancar sin el aviso aprobado.
- `scripts/sembrar-demo.mjs` ampliado: tres pacientes ficticios con nombres
  mexicanos, consentimiento aceptado, antropometría y dos estudios de
  laboratorio plausibles cada uno. El script es idempotente y ya no siembra
  datos clínicos si el paciente existe.
- Gateway endurecido: allowlist de rutas y métodos, rechazo de segmentos no
  válidos, límite de cuerpo configurable (`BFF_MAX_BODY_BYTES`, 1 MiB por
  defecto), cabeceras de seguridad, conservación de la query string y envío
  controlado de la IP. En producción las cookies usan `__Host-ns_access` y
  `__Host-ns_refresh`.
- CSP activada en `Report-Only` y cabeceras `nosniff`, `DENY`,
  `no-referrer`, `Permissions-Policy` y `poweredByHeader: false`.
- `/login` ya no usa `instant = false`: un límite `Suspense` envuelve el
  formulario y `useSearchParams` lee el destino seguro.
- Propuesta de formularios y combobox en `docs/propuesta-formularios.md`.

**Comprobaciones**

- `npx tsc --noEmit`, `npm run lint` y `npm run build`: limpios.
- `8 passed` en Playwright, incluidos los cuatro casos nuevos del gateway.
- Build de producción: `__Host-*`, `Secure`, `HttpOnly`, `SameSite=lax`,
  CSP Report-Only y `/dev/estilos` con 404.
- Backend: pruebas de proxy, higiene HTTP y recuperación en verde.

**Pendiente**

- Aviso de privacidad legal real.
- Motivo de rechazo de cuenta: `/auth/me` no lo expone; se reporta como
  defecto para la pantalla de estados.
- Fase 2: registro de nutriólogo, estados de cuenta, recuperación,
  restablecimiento, perfil y landing.

## 03-11-2026, Fase 0 y 0b

**Entregado**

- Dirección de diseño "Etiqueta y báscula" aprobada. Documento completo en
  `docs/diseno.md`: brief, dos alternativas, paleta, tipografía, maquetación,
  movimiento, glosario y autocrítica.
- Fundamentos implementados:
  - Tokens y base en `app/globals.css`.
  - Archivo y Atkinson Hyperlegible con `next/font`.
  - Biblioteca mínima en `components/ui/`: botón, campo, área, selector,
    casilla, aviso, insignia, valor nutrimental, barra, pestañas, tabla
    paginada, diálogo, toasts, esqueleto y estado vacío.
  - Página de revisión `/dev/estilos`, con nota de "no publicar" y `notFound`
    en producción.

**Decisiones**

- Sin dependencias nuevas para los componentes; se usan primitivas nativas.
- Sin modo oscuro en la Fase 1.
- El panel nutrimental se construye como composición de piezas, no como una
  tarjeta genérica. Se revisará como componente definitivo en la Fase 7.
- Las tablas permiten desplazamiento horizontal cuando no caben y reducen
  relleno en móvil. A 360 px las pestañas pasan a una cuadrícula de dos
  columnas con la activa rellena, para que ninguna quede cortada.
- `instant = false` en el layout dinámico del detalle de paciente para que la
  prerenderización de Next 16 no bloquee el build. Es una medida temporal del
  esqueleto; se revisa al implementar la sesión y los datos reales.

**Comprobaciones**

- `npx tsc --noEmit`: limpio.
- `npm run lint`: limpio.
- `npm run build`: limpio.
- Playwright a 360 y 1280: sin errores de consola, sin desbordamiento
  horizontal, fuentes cargadas, diálogo y toast funcionando.
- Capturas en `docs/capturas/0b-*.png`.

**Pendiente**

- Fase 1: tipos del OpenAPI, cliente de API, sesión con cookies `httpOnly`,
  `proxy.ts`, límites de error/carga y datos de muestra.
- Agregar `@playwright/test` y axe al proyecto cuando se monte la suite e2e.

## 03-11-2026, base de la Fase 1

**Entregado**

- Tipos generados desde `nutrismart-back/openapi.json` en `types/api.ts`
  (`npm run gen:api`); no se editan a mano.
- Cliente único de API: `lib/api/backend.ts`, `servidor.ts`, `cliente.ts`,
  `auth.ts`, `errores.ts` y `origen.ts`. Los errores 401/403/404/429/503
  comparten `ErrorApi` y mensajes en español.
- Sesión con cookies `httpOnly` (`ns_access`, `ns_refresh`) emitidas por Route
  Handlers de Next.js. El navegador nunca recibe tokens en el cuerpo.
- `proxy.ts` redirige por sesión y rol; los layouts validan la cuenta real con
  `/auth/me` (el proxy solo oculta, no es la barrera de seguridad).
- BFF `/api/gateway/[...ruta]` para llamadas del navegador: reenvía el bearer,
  refresca una vez ante 401, deduplica el refresco y bloquea login/refresh/
  logout.
- Pantalla `/login` de dos columnas con formulario accesible, error anunciado y
  cuenta regresiva para 429. En móvil la etiqueta ilustrativa se oculta.
- Barra de sesión y cierre de sesión en los layouts de rol.
- Límites `error.tsx`, `loading.tsx` y `not-found.tsx` en raíz y por zona.
- `scripts/sembrar-demo.mjs`: registra un nutriólogo ficticio, lo aprueba con
  la cuenta admin y comprueba su acceso. No siembra pacientes: falta el aviso
  de privacidad aprobado.
- Playwright + axe configurados (`playwright.config.ts`, `e2e/`).

**Decisiones**

- El BFF conserva la sesión en cookies del dominio del frontend y evita
  exponer el backend directamente al navegador.
- `proxy.ts` no verifica la firma del JWT; la autorización real la hace la API
  en cada petición. La información del token solo sirve para redirigir.
- Los datos de muestra se limitan a cuentas de nutriólogo. Pacientes,
  consentimientos y laboratorios esperan el texto legal aprobado.
- El formulario de acceso no usa `react-hook-form` ni `zod`: dos campos y una
  petición no justifican la dependencia.
- `/login` usa `instant = false` porque lee `searchParams` para conservar el
  destino solicitado; la alternativa es envolver esa lectura en `Suspense`.

**Comprobaciones**

- `npx tsc --noEmit`, `npm run lint` y `npm run build`: limpios.
- e2e contra backend real local: login, cookies `httpOnly`, acceso a pacientes,
  cierre de sesión, error de credenciales, cuenta regresiva de 429 y axe sin
  hallazgos graves (`4 passed`).
- Comprobación manual: 401 genérico de credenciales, redirección de no
  autenticados, bloqueo por rol, refresco con `ns_refresh` y borrado de cookies
  al salir.
- Capturas: `docs/capturas/1-login-360.png` y `1-login-1280.png`.

**Pendiente**

- Registro de nutriólogo, cuenta pendiente, recuperación y restablecimiento de
  contraseña con sus pantallas definitivas.
- Vistas reales de admin, pacientes, alimentos y menús de la Fase 1.
- Sembrar pacientes cuando exista `AVISO_PRIVACIDAD_VERSION`/`TEXTO`; no
  inventar el aviso.

## 05-11-2026, cierre de evidencias de la Fase 2

**Entregado**

- Constructor de menú conectado en `/nutriologo/menus/[id]`: guardado con
  versión, conflicto 409 con reintento que conserva borrador, cálculo,
  preview nutrimental con debounce y `AbortController`, alta de comidas,
  platillos e ingredientes, ajuste manual con motivo y asignación con snapshot.
- Detalle cronológico de laboratorio en
  `/nutriologo/pacientes/[id]/laboratorios/[laboratorioId]`; la lista enlaza
  cada estudio y muestra resultados con `fuera_de_referencia`.
- BFF: `BFF_TRUSTED_PROXY_SECRET` obliga a que solo el proxy de confianza
  aporte `X-Forwarded-For`/`X-Real-IP`; cliente directo no puede falsear IP.
- Registro de paciente exige fecha de nacimiento para evitar el bloqueo al
  aceptar el vínculo.
- Correcciones 0b: acento y foco dejan de ser rojo; login sobrio de una
  tarjeta; pestaña activa diferenciada; sombra dura solo en la etiqueta
  nutrimental; “Insight” como advertencias del preview; textos sin género fijo.
- e2e reales en `e2e/flujos-reales.spec.ts` con verificación por API:
  menú→cálculo→asignación→snapshot inmutable, invitación→consentimiento→
  revocación, aprobación→aislamiento→suspensión y laboratorio→detalle.
- Axe en `e2e/axe-pantallas.spec.ts`; capturas 360/768/1280 en
  `docs/evidencia/capturas/`; autocrítica en `docs/evidencia/autocritica.md`.
- Reporte al backend en `docs/reporte-backend.md` (índice de texto de
  alimentos, fecha de nacimiento, límites de login en pruebas).

**Comprobaciones**

- `npx tsc --noEmit`, `npm run lint` y `npm run build`: limpios.
- `npx playwright test e2e/flujos-reales.spec.ts --workers=1`: 4 passed.
- `npx playwright test e2e/axe-pantallas.spec.ts --workers=1`: 4 passed.
- `npx playwright test e2e/capturas.spec.ts --workers=1`: 4 passed sobre
  `next start` de producción.
