## 13-11-2026, Fase 2: restricciones nutrimentales (RF27)

**Entregado**

- `/nutriologo/pacientes/[id]/restricciones` permite crear, editar y eliminar límites mínimo/máximo por nutrimento, marcar si la restricción es estricta y agregar una nota.
- El diálogo “Asignar menú” evalúa los totales efectivos contra las restricciones del paciente. Muestra el resultado y bloquea la confirmación cuando una restricción estricta se incumple o no hay dato.
- BFF con allowlist para el CRUD de restricciones y la evaluación de menús; tipos regenerados desde OpenAPI. Acceso rápido y navegación del paciente actualizados; ruta incluida en Playwright/axe.

**Comprobaciones**

- `npx tsc --noEmit`, `npm run lint` y `npm run build`: limpios.
- Playwright/axe en las pantallas del nutriólogo → `1 passed`, incluida la ruta de restricciones.

**Pendiente**

- La generación automática y los menús cíclicos de RF27 no forman parte de esta iteración.

---

# Historial del frontend

## 13-11-2026, Fase 2: evolución del paciente (RF26)

**Entregado**

- `/nutriologo/pacientes/[id]/evolucion` consulta la serie antropométrica y los
  resultados de laboratorio agrupados por analito desde el nuevo endpoint
  `GET /pacientes/{id}/evolucion`.
- Gráficas SVG del lado del servidor para peso, IMC, cintura y grasa corporal,
  más una tendencia por analito con banda de referencia, puntos fuera de rango
  y tabla de datos accesible. Sin librerías nuevas.
- Estados vacíos con enlaces directos a antropometría y laboratorios; acceso
  rápido a evolución desde el resumen del paciente.
- BFF con allowlist para la ruta de evolución y tipos regenerados desde el
  OpenAPI.

**Comprobaciones**

- `npx tsc --noEmit`, `npm run lint` y `npm run build`: limpios.
- Ruta autenticada con datos demo: HTTP 200 y series visibles; sin el error de
  `Date.now()` en el prerender.
- Playwright/axe en las pantallas del nutriólogo → `1 passed`, incluida la
  ruta de evolución.

**Pendiente**

- Filtros de rango de fechas en la interfaz (la API ya acepta `desde`/`hasta`).
- Vistas de Fase 3 (asistente y archivos).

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


## Generación automática de menús diarios (RF27) — 13-11-2026

- Se añadió `/nutriologo/menus/generar` con el cliente `FormularioGenerarMenu`. Permite elegir un paciente activo, nombre y descripción, energía diaria, macros opcionales (los tres o ninguno), comidas con porcentaje de energía, búsqueda y selección de alimentos candidatos, alimentos por comida y pesos mínimo/máximo.
- El formulario valida en cliente la suma de porcentajes, el mínimo de dos alimentos, la coherencia de macros y el rango de pesos antes de llamar a `POST /api/v1/menus/generar`. Tras generar, muestra el estado calculado, la evaluación de restricciones, los totales logrados frente al objetivo y un enlace al constructor del menú.
- Se agregó el enlace “Generar menú” en la lista, la ruta a la allowlist del BFF, los alias de tipos generados y la ruta a la suite axe.
- Verificación: `npx tsc --noEmit`, `npm run lint` y `npm run build` correctos; Playwright/axe del nutriólogo → `1 passed`, incluida `/nutriologo/menus/generar`.
- Alcance de esa entrega: menús diarios; los patrones cíclicos manuales se añadieron después.

## Menús cíclicos manuales (RF27) — 13-11-2026

- El alta de menú permite elegir tipo “Cíclico” y capturar la fecha de inicio de referencia, obligatoria para ese tipo. El formulario no envía fecha para diarios ni semanales.
- El constructor muestra el tamaño del ciclo, permite agregar hasta 28 días (7 en semanal) y editar la fecha de referencia desde “Datos del menú”. Al guardar cambios de estructura se conserva el flujo de versión y recálculo.
- La lista de menús etiqueta “Cíclico de N días”; los menús asignados del nutriólogo leen `ciclo_dias` del snapshot; las vistas del paciente muestran el tamaño del ciclo y el día actual calculado por el backend. El diálogo de asignación aclara que el día 1 del ciclo se cuenta desde la fecha de asignación.
- Se regeneraron los tipos desde `openapi.json` (`MenuRespuesta.fecha_inicio`, `ciclo_dias`, `MenuPacienteRespuesta.dia_ciclo_actual`).
- Verificación: `npx tsc --noEmit`, `npm run lint` y `npm run build` correctos; Playwright/axe → `5 passed`.

## Corrección de validación Instant Insights — 16-11-2026

- La consola de desarrollo mostraba errores de “uncached data during prerendering or a navigation” en las rutas autenticadas. No eran fallos de respuesta (las rutas devolvían 200), sino la validación de Instant Insights de Next.js 16 sobre `fetch(..., { cache: "no-store" })`.
- Se agregó `export const instant = false` a los layouts de `nutriologo`, `paciente`, `admin` y `perfil`, porque todas esas zonas dependen de sesión y datos personalizados y deben bloquear la navegación hasta tenerlos.
- Se configuró `experimental.instantInsights.validationLevel = "manual-warning"` para validar solo segmentos con configuración explícita de `instant`, evitando el ruido en todas las navegaciones dinámicas.
- Verificación: `npx tsc --noEmit`, `npm run lint` y `npm run build` correctos; Playwright/axe → `5 passed`; el log de desarrollo quedó sin errores de prerenderizado dinámico.

## Exportación e impresión del plan (RF30) — 16-11-2026

- Se añadió `components/menus/ExportarPlan`, con enlaces a PDF (`target="_blank"` para imprimir), XLSX y CSV. El PDF usa el mismo plan que el archivo descargado, con unidades y totales.
- Puntos de acceso: el constructor del menú, la nueva página `/nutriologo/archivos/exportar` (con enlace “Exportar” en la navegación), los menús asignados de un paciente y el detalle del menú del paciente. La exportación de una asignación usa la copia fija que recibió el paciente.
- Se agregaron las tres rutas de exportación a la allowlist del BFF; el gateway ya conservaba `Content-Disposition` y el cuerpo binario, por lo que la descarga usa la sesión de cookies existente sin lógica adicional en el cliente.
- Verificación: `npx tsc --noEmit`, `npm run lint` y `npm run build` correctos; Playwright/axe → `29 passed`. Axe cubre `/nutriologo/archivos/exportar` y el flujo real descarga el PDF del nutriólogo y el CSV del paciente a través del BFF. Se corrigió la fecha inicial del estudio de laboratorio para usar la fecha local; con `toISOString()` proponía el día siguiente después de las 18:00 en México y el backend lo rechazaba por futura.

## Importación de menús (RF29) — 17-11-2026

- La página `/nutriologo/archivos/importar` sustituye el marcador de posición: permite descargar plantillas CSV/XLSX, subir el archivo, seguir el estado cada 2 s y revisar el historial con errores por fila o enlaces a los menús creados.
- Se añadieron `components/importaciones/ImportadorMenus.tsx`, las rutas permitidas del BFF para plantilla e importaciones, los alias de tipos generados y la etiqueta “Importar” en la navegación. `apiCliente` ya no fuerza `Content-Type: application/json` cuando el cuerpo es `FormData`.
- Verificación: `npx tsc --noEmit`, `npm run lint` y `npm run build` correctos; Playwright/axe → `29 passed` con `/nutriologo/archivos/importar` y las rutas de importación en el gateway. La generación de tipos se hizo desde el `openapi.json` actualizado. Se ajustó la prueba de laboratorio para abrir el estudio por sus notas y no la primera fila de una fecha repetida.

## Asistente de IA supervisado (RF28) — 18-11-2026

- Se añadieron `components/asistente/AsistenteChat.tsx`, `PropuestasAsistente.tsx` y `MemoriaAsistente.tsx`, junto con las páginas `/nutriologo/asistente/chat`, `/propuestas` y `/memoria`; la navegación del nutriólogo incluye las tres.
- El chat crea y lista conversaciones, envía mensajes y muestra la propuesta con su evaluación de restricciones. Las propuestas se pueden aceptar para crear un menú `borrador` o rechazar con justificación opcional; la UI siempre las presenta como apoyo a la decisión y nunca aplica cambios sola.
- La memoria permite crear notas por paciente o generales, editarlas y eliminarlas. La interfaz advierte que nombres, correos y teléfonos se sustituyen por marcadores; el backend aplica la anonimización antes de guardar o enviar.
- Se actualizaron la allowlist del BFF, los alias de tipos generados y la suite axe. `e2e/asistente.spec.ts` verifica el alta de una nota con el nombre del paciente, la presencia de `[paciente]`, la edición y la eliminación.
- Verificación: `npx tsc --noEmit`, `npm run lint` y `npm run build` correctos; Playwright → `30 passed`, incluidas las tres pantallas del asistente y el CRUD de memoria. La suite se ejecutó con `AUTH_LOGIN_IP_MAX_ATTEMPTS=1000`.
