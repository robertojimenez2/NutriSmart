# Tarea para el agente frontend: interfaz de la Fase 1 de NutriSmart

Lee `AGENTS.md`, `.claude/agents/frontend-agent.md` (filosofía de diseño, estándares de UX y reglas técnicas) y el `openapi.json` del backend. **El OpenAPI manda sobre cualquier ruta que aparezca aquí o en `AGENTS.md`**; si encuentras una diferencia, repórtala.

## Objetivo

Construir la interfaz de la Fase 1 sobre el backend ya terminado, con un resultado que **se vea y se sienta como un producto diseñado a propósito**, no como una plantilla. Trabajarás en fases con puertas de calidad. **No pases a la siguiente fase hasta cumplir la puerta de la actual.**

El backend ya implementa: autenticación con recuperación de contraseña, administración, invitaciones y vínculo con consentimiento, antropometría, laboratorios, catálogo de alimentos, menús con cálculo, ajustes y asignación. Fuera de alcance: asistente de IA, importación y exportación, reglas clínicas, generación automática, menús cíclicos, evolución del paciente (muestra "Próximamente" en la navegación solo si aporta; si no, no la incluyas).

---

## Fase 0: dirección de diseño (detente y espera mi aprobación)

No escribas pantallas todavía. Primero entrega `docs/diseno.md` con:

1. **Brief propio:** quién usa el producto (nutriólogo, paciente, administrador), qué trabajo hace cada uno y en qué contexto (consultorio, celular, adulto mayor con enfermedad renal), y la sensación que debe transmitir.
2. **Dos direcciones alternativas** (una frase de concepto, paleta, tipografías, y un boceto ASCII de la pantalla del constructor de menús cada una). Recomienda una y explica por qué, apoyándote en el vocabulario del dominio (etiquetas nutrimentales, expedientes y reportes de laboratorio, platos y porciones).
3. **Para la dirección recomendada:**
   - Paleta de 4 a 6 colores con nombre y hexadecimal, y tokens semánticos (superficie, texto, borde, acento, éxito, advertencia, peligro, información, "dato faltante", "total incompleto").
   - Tipografía: familias, roles, escala con tamaños, pesos e interlineado, y cifras tabulares para datos.
   - Maquetación: bocetos ASCII del armazón del nutriólogo, el constructor de menús, el detalle de paciente, y el inicio del paciente en móvil (360 px). Alineación y densidad por rol.
   - Principios: qué hace único el diseño y **cuál es el único elemento memorable**.
   - Plan de movimiento: el único momento orquestado (si lo hay) y las respuestas a acciones.
   - Guía de voz: tuteo, oraciones en minúscula, **glosario de acciones** ("Guardar cambios", "Calcular menú", "Asignar menú", "Revocar acceso"…) y de términos.
4. **Autocrítica contra las señales de página "vibecodeada"** (lista del agente): para cada una, di si tu plan cae en ella y qué cambiaste tras revisarlo. Si algo se parece a lo que producirías para cualquier producto similar, revísalo.

**Puerta 0:** yo apruebo la dirección. No construyas hasta entonces.

### Fase 0b: fundamentos (tras la aprobación)

Tokens como variables CSS (y su integración con el sistema de estilos elegido), fuentes con `next/font`, y una **biblioteca mínima de componentes propios** reestilizados (botón, campo, selector, casilla, diálogo, tabla paginada, pestañas, toast, esqueleto, estado vacío, aviso, insignia de estado, valor nutrimental, barra de nutrimento). Pueden apoyarse en primitivas accesibles sin estilo (por ejemplo Radix) con la apariencia por defecto totalmente sustituida. Una página interna `/dev/estilos` (excluida de producción) con todos los componentes y estados, para revisarlos de un vistazo.

**Puerta 0b:** capturas de `/dev/estilos` a 360 y 1280 px.

---

## Fase 1: infraestructura

- Aplica las renombraciones pendientes del esqueleto si no están hechas (`recuperar-contrasena`, `lista/` → `page.tsx`, `pacientes` → `paciente`, landing en `(public)/page.tsx`) y agrega `restablecer-contrasena`.
- Script `gen:api` que genera tipos desde `openapi.json`; cliente de API único; manejo central de `401`, `403`, `404`, `429` (con cuenta regresiva) y `503`.
- **Sesión con cookies `httpOnly`:** Route Handlers como pasarela, refresco serializado (una petición en vuelo por sesión), cierre de sesión, y `proxy.ts` (o `middleware.ts`, según la versión de Next.js) que redirige por rol y estado de la cuenta. Registra la decisión en `AGENTS.md` (sección 13).
- Límites de error y de carga por zona (`error.tsx`, `loading.tsx`, `not-found.tsx`) con el diseño del producto.
- Datos de muestra **realistas** para desarrollo y capturas: un script que los cargue **a través de la API** del backend (administrador inicial, nutriólogos, pacientes ficticios con nombres mexicanos, alimentos de USDA, laboratorios plausibles). Nada de datos reales.
- Playwright configurado contra `docker compose` (PostgreSQL, MongoDB y backend), más axe.

**Puerta 1:** `tsc`, ESLint y `next build` limpios; un flujo e2e de login que funciona contra el backend real.

---

## Fase 2: acceso y cuentas

| Vista                                    | Endpoints                                                                                   | Notas de UX                                                                                                                                                                  |
| ---------------------------------------- | ------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Login                                    | `POST /auth/login`, `GET /auth/me`                                                          | Redirección por rol; `429` con cuenta regresiva; error genérico que no revela si el correo existe                                                                            |
| Registro de nutriólogo                   | `POST /auth/registro/nutriologo`                                                            | La respuesta es **siempre `202` genérica**: el mensaje no confirma ni niega que la cuenta exista y explica el siguiente paso                                                 |
| Cuenta pendiente, rechazada o suspendida | `GET /auth/me`                                                                              | Pantalla propia por estado, con el motivo si la API lo entrega, y salida clara                                                                                               |
| Recuperar y restablecer contraseña       | `POST /auth/recuperar-contrasena`, `POST /auth/restablecer-contrasena`                      | `202` genérico; el token de la URL se limpia al leerlo; tras restablecer, mensaje claro y vuelta a iniciar sesión                                                            |
| Perfil                                   | `GET/PATCH /nutriologo/perfil`, `PUT /auth/me/contrasena`, `/nutriologo/solicitudes-cambio` | Datos de contacto se editan directo; nombre y cédula **piden autorización**: diseña esa diferencia con claridad y el estado de cada solicitud                                |
| Landing                                  | —                                                                                           | Una pantalla honesta: qué es, para quién, entrar y registrarse. Muestra el producto real (el panel nutrimental con componentes reales), sin cifras ni testimonios inventados |

**Puerta 2:** flujos e2e (registro, estados de cuenta, recuperación, perfil), axe sin hallazgos serios, capturas a 360, 768 y 1280 px.

## Fase 3: administración

Bandeja de solicitudes de alta (`GET /admin/solicitudes`, aprobar y rechazar con motivo obligatorio), lista de nutriólogos con suspender y reactivar (`/admin/nutriologos/...`), y solicitudes de cambio de datos (`/admin/solicitudes-cambio/...`). Resolver sin salir de la lista; confirmaciones que describen la consecuencia.

**Puerta 3:** e2e del ciclo alta → aprobación → el nutriólogo ya puede operar; y suspensión → pierde el acceso.

## Fase 4: invitaciones, vínculo y consentimiento

- **Nutriólogo:** invitar paciente (`POST /invitaciones`), lista de invitaciones con estado, cancelar (`DELETE /invitaciones/{id}`). La interfaz **no muestra el token**; solo confirma el envío al correo indicado. Si la API lo devolviera, repórtalo como defecto del backend.
- **Paciente, registro:** `/registro/paciente?token=…` → `GET /invitaciones/validar/{token}`, muestra solo lo mínimo, limpia el token de la URL, `POST /auth/registro/paciente`. Los errores comparten un mensaje (no revelan por qué falló).
- **Paciente, consentimiento:** `GET /pacientes/me/consentimientos/aviso-vigente` (texto y versión **de la API**), fecha de nacimiento obligatoria (`PATCH /pacientes/me` si falta), dos casillas sin marcar (aviso y datos sensibles), `POST /pacientes/me/vinculo/aceptar`. Maneja `403` para menores de 18 años con un mensaje respetuoso y sin culpa, y `503` si el aviso no está configurado.
- **Paciente, mi nutriólogo:** estado del vínculo, ver consentimientos, revocar (`/pacientes/me/vinculo/revocar`, `/pacientes/me/consentimientos/{id}/revocar`) con la consecuencia explicada: el nutriólogo pierde el acceso y **los menús ya entregados se conservan**.

**Puerta 4:** e2e del flujo completo invitación → registro → consentimiento → vínculo activo → revocación.

## Fase 5: pacientes del nutriólogo

- Lista (`GET /pacientes`): búsqueda, paginación, estado del vínculo.
- Detalle (`/pacientes/{id}`) con pestañas: **datos generales** (`PATCH`), **antropometría** (`/pacientes/{id}/antropometria`, con IMC calculado por el backend, **sin categorías interpretativas**), **laboratorios** (`/pacientes/{id}/laboratorios`, `/analitos`) y **menús asignados** (`/pacientes/{id}/menus`).
- Laboratorios: captura de un estudio con varios resultados en un formulario que se parezca a un reporte, **unidad fija por analito** (de solo lectura), error claro si el valor es imposible (`422`), marca "fuera de referencia" solo cuando la API lo indique (los rangos pueden venir vacíos: no muestres marcas ni columnas vacías sin sentido), y tabla cronológica filtrable por analito.
- Eliminaciones (baja lógica) con confirmación que explica que el registro deja de mostrarse.

**Puerta 5:** e2e de captura y corrección de antropometría y laboratorios; el nutriólogo B no ve a los pacientes de A (404 manejado con pantalla correcta).

## Fase 6: catálogo de alimentos

Búsqueda (`GET /alimentos`: `q`, `grupo`, `alcance`, paginación) con respuesta al teclear, filtros de grupo, detalle con nutrimentos **agrupados** (macronutrientes, lípidos, vitaminas, minerales, otros), críticos primero, `null` como "Sin dato", unidades y fuente visibles. "Mis alimentos": crear, editar y baja lógica de alimentos propios; el administrador gestiona los globales (`POST/PATCH/DELETE /alimentos`). El formulario de alimento respeta la estructura del esquema (porción, base de 100 g, grupos) sin abrumar: agrupa y muestra lo esencial primero.

**Puerta 6:** e2e de búsqueda y de alta, edición y baja de un alimento propio.

## Fase 7: menús (el elemento memorable)

Aquí se gasta el esfuerzo de diseño. Requisitos de producto:

- **Constructor:** estructura días → comidas → platillos → ingredientes (`/menus`, `/menus/{id}/comidas/...`). Agregar un alimento se hace por búsqueda al teclear: `Enter` lo añade y pasa directo al campo de peso; atajos para duplicar, mover y quitar; deshacer local.
- **Panel nutrimental persistente** que se actualiza en vivo con `POST /calculos/preview` (con _debounce_, cancelación de peticiones obsoletas y `aria-live`), agrupado por tipo, críticos primero. **Sin metas ni límites clínicos inventados** (llegan en la Fase 2 del producto).
- **Datos faltantes:** "Sin dato" distinto de 0; si un total depende de alimentos sin dato en un crítico, se marca **incompleto** y se indica cuáles alimentos faltan con enlace a ellos.
- **Ciclo de vida:** `borrador` → `calculado` (`POST /menus/{id}/calcular`) → `archivado`. Cualquier edición vuelve el menú a borrador y muestra **"Cálculo desactualizado"**; "Asignar menú" queda desactivado hasta recalcular. Maneja `409` por versión: explica que cambió y ofrece recargar sin perder el borrador. Aviso al salir con cambios sin guardar.
- **Ajustes manuales** (`PATCH /menus/{id}/ajustes`): edición en el propio total, **motivo obligatorio**, valor original siempre visible, historial.
- **Asignar** (`POST /menus/{id}/asignar`): elegir paciente con vínculo activo y fechas; la confirmación dice que el paciente verá una copia fija que no cambiará si se edita el menú. Un menú con asignaciones se archiva, no se borra.
- Aviso de apoyo a la decisión visible en el panel y en el detalle, no repetido por toda la app.

**Puerta 7:** e2e del ciclo completo crear → calcular → ajustar → asignar → editar el menú → comprobar que la copia del paciente no cambió; prueba de rendimiento percibido del panel con un menú semanal grande (sin bloqueos al teclear); capturas.

## Fase 8: zona del paciente

Inicio, **mis menús** y detalle (`GET /pacientes/me/menus[/{id}]`, lee la copia asignada; sin ajustes ni notas internas), **mis datos** (`GET/PATCH /pacientes/me`) y **mi nutriólogo**. Diseñada para móvil y lectura cómoda: tipografía grande, contraste alto, una tarea por pantalla. Con el vínculo revocado, el paciente sigue viendo lo ya entregado.

**Puerta 8:** e2e en un viewport de 360 px y revisión de accesibilidad reforzada.

## Fase 9: cierre y pulido

Pasada de accesibilidad y teclado en todas las zonas; revisión de estados vacíos, errores y mensajes contra el glosario; Lighthouse (accesibilidad y buenas prácticas ≥ 90); capturas finales a 360, 768 y 1280 px; revisión contra la lista de señales de página "vibecodeada" y registro de lo que se quitó; CSP y cabeceras de seguridad; verificación de que no hay tokens en `localStorage`, ni datos de pacientes en consola o analítica.

---

## Reglas de proceso

- Cada fase termina con: `tsc`, ESLint, `next build`, las pruebas e2e de esa fase **contra el backend real**, axe sin hallazgos serios y capturas a 360, 768 y 1280 px, **revisadas y criticadas por ti** (qué quitaste o corregiste tras mirarlas).
- Si una prueba falla, corrige el defecto; no relajes la prueba. Si el defecto está en el backend, reporta el endpoint, la petición y la respuesta, y avisa; no lo parchees en el frontend.
- No inventes límites clínicos, rangos, textos legales ni datos reales.
- Si algo requiere decisión de producto o de diseño no cubierta aquí, **detente y pregunta**.
- Registra decisiones de diseño en `docs/diseno.md` y de arquitectura en la sección 13 de `AGENTS.md`; las entregas, en `docs/historial-frontend.md`.

## Entregable por fase

Resumen breve con: pantallas hechas, endpoints usados, resultados de las comprobaciones, capturas, decisiones propias y desviaciones, defectos del backend hallados y pendientes.
