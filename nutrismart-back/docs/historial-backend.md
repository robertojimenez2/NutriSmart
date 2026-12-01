## Preparación de despliegue en Render (28-11-2026)

- `APP_ENV` acepta `staging` con las mismas validaciones estrictas que producción, pero permite aviso de demostración y `ALLOW_LOG_EMAIL=true` con advertencia; producción los rechaza.
- Nuevas variables `BFF_SHARED_SECRET`, `BFF_SHARED_SECRET_ANTERIOR` y `ALLOW_LOG_EMAIL`. El secreto BFF exige al menos 32 bytes y se compara en tiempo constante.
- `IPConfiableMiddleware` reemplaza `request.client.host` solo si `X-BFF-Secret` es válido; sin secreto ignora `X-Forwarded-For`/`X-Real-IP`. Se retiró la dependencia de `--proxy-headers`/`FORWARDED_ALLOW_IPS` del Dockerfile.
- `/docs`, `/redoc` y `/openapi.json` quedan desactivados en `staging` y `production`. El lifespan tolera fallos de MongoDB y `/health` los reporta.
- PostgreSQL normaliza `postgres://`/`postgresql://` a `postgresql+asyncpg://` y `sslmode` a `ssl`; se añadió `pool_recycle`. MongoDB usa timeouts y `appname`. `CORS_ORIGINS` acepta JSON, una URL suelta (como `RENDER_EXTERNAL_URL`) o una lista separada por comas.
- `crear_admin_inicial` trata como éxito la existencia previa de un administrador para que `scripts/inicializar_remoto.sh` sea idempotente.
- Verificación: `uv run pytest -q` → `223 passed`; Ruff, mypy y Bandit limpios; `pip-audit --skip-editable` sin vulnerabilidades tras actualizar `dnspython` y `opentelemetry-api`; build Docker correcto; `/api/v1/health` devuelve el contrato exacto y `CORS_ORIGINS` acepta una URL suelta.

---

## Reporte de implementación — Restricciones nutrimentales configurables (RF27, 13-11-2026)

- Se añadieron endpoints para administrar una restricción por `(paciente_id, nutrimento)`: `GET/POST /api/v1/pacientes/{id}/restricciones` y `PATCH/DELETE /api/v1/pacientes/{id}/restricciones/{restriccion_id}`, siempre con vínculo activo.
- La migración `0010_restricciones_paciente` crea la tabla con `minimo`/`maximo` opcionales, `estricta`, nota, unicidad por paciente+nutrimento y checks de rango. No se sembraron umbrales ni presets clínicos.
- `domain/calculo/restricciones.py` contiene la evaluación pura. `None` significa “sin dato” y nunca se suma como cero; una restricción estricta sin dato queda `sin_dato` y bloquea.
- `POST /api/v1/menus/{id}/evaluar` evalúa los totales efectivos (incluidos ajustes manuales). La asignación repite la evaluación, devuelve 409 si una restricción estricta no se cumple y guarda `evaluacion_restricciones` en el snapshot.
- Pruebas nuevas: dominio (`tests/domain/test_restricciones.py`), CRUD/validación/autorización, evaluación, bloqueo y snapshot (`tests/test_restricciones_paciente.py`). Matriz de autorización actualizada.
- Verificación final: `181 passed`; `ruff`, `mypy` y `alembic check` sin errores; contrato OpenAPI regenerado y validado.

---

## Reporte de implementación — Evolución del paciente (RF26, 13-11-2026)

- Se añadió `GET /api/v1/pacientes/{id}/evolucion` (nutriólogo con vínculo activo), con filtros opcionales `desde`/`hasta`.
- La respuesta contiene `antropometria` en orden ascendente y `series_laboratorio` agrupadas por analito, con `ref_min`/`ref_max`, unidad y `fuera_de_referencia` por punto. El IMC se calcula en lectura, como en el resto del dominio.
- Repositorios nuevos `listar_evolucion` para antropometría y laboratorios, con carga anticipada de resultados/analitos y límite de 500 registros recientes. La consulta se audita una sola vez (`recurso = evolucion`).
- La regla `fuera_de_referencia` se movió a `domain/calculo/laboratorios.py` y la reutilizan los servicios de laboratorio y evolución.
- Pruebas nuevas en `tests/test_evolucion.py`: orden cronológico, agrupación, referencias, filtros, series vacías, 403 de admin/paciente y 404 entre nutriólogos o con vínculo revocado. Matriz de autorización actualizada.
- Verificación final: `172 passed`; `ruff` y `mypy` sin errores; contrato OpenAPI regenerado y validado.

---

## Reporte de implementación — Tajada A: antropometría y laboratorios

### Archivos creados y modificados

| Archivo                                                                                     | Acción                                                                 |
| ------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| `docker-compose.yml` (raíz)                                                                 | Creado: PostgreSQL 16 (5432) + MongoDB 7 (27018; el host ya usa 27017) |
| `nutrismart-back/.env.example`                                                              | Creado: `TEST_POSTGRES_URL`, `TEST_MONGO_URL` y variables de runtime   |
| `models/antropometria.py`                                                                   | Creado: `Antropometria` (IMC nunca almacenado)                         |
| `models/laboratorios.py`                                                                    | Creado: `Analito`, `Laboratorio`, `ResultadoLaboratorio`               |
| `models/__init__.py`                                                                        | Modificado: registro para metadata/Alembic                             |
| `domain/calculo/antropometria.py`                                                           | Creado: `calcular_imc` (lógica pura)                                   |
| `migrations/versions/0002_clinico.py`                                                       | Creada: 4 tablas, índices (incl. `(paciente_id, fecha DESC)`) y checks |
| `schemas/analitos.py`, `schemas/antropometria.py`, `schemas/laboratorios.py`                | Creados                                                                |
| `repositories/analitos.py`, `repositories/antropometria.py`, `repositories/laboratorios.py` | Creados (filtro de pertenencia en repositorio)                         |
| `services/analitos.py`, `services/antropometria.py`, `services/laboratorios.py`             | Creados (bitácora, RNF17, atomicidad RNF18)                            |
| `api/antropometria.py`, `api/laboratorios.py`, `api/analitos.py`                            | Creados (sub-routers con prefijo `/pacientes` y catálogo `/analitos`)  |
| `core/deps.py`                                                                              | Modificado: proveedores de los 3 repositorios nuevos                   |
| `main.py`                                                                                   | Modificado: registro de los 3 routers                                  |
| `scripts/seed_analitos.py`                                                                  | Creado: 15 analitos, idempotente                                       |
| `tests/conftest.py`                                                                         | Modificado: fixtures `pg_dbs`, `pg_client`, `pg_sesion`, `mongo_db`    |
| `tests/ayudantes.py`                                                                        | Creado: flujo compartido auth + vínculo activo                         |
| `tests/domain/test_antropometria.py`                                                        | Creado: 5 casos de IMC (exactos de dominio)                            |
| `tests/test_migraciones.py`                                                                 | Creado: upgrade/downgrade/upgrade sobre PostgreSQL real                |
| `tests/test_crud_antropometria.py`, `tests/test_crud_laboratorios.py`                       | Creados: 23 pruebas de integración                                     |

### Endpoints finales (prefijo `/api/v1`, todos con identidad del token)

| Método               | Ruta                                                       | Rol                         |
| -------------------- | ---------------------------------------------------------- | --------------------------- |
| GET / POST           | `/pacientes/{id}/antropometria`                            | Nutriólogo (vínculo activo) |
| PATCH / DELETE       | `/pacientes/{id}/antropometria/{reg_id}`                   | Nutriólogo (vínculo activo) |
| GET / POST           | `/pacientes/{id}/laboratorios` (`?analito=&desde=&hasta=`) | Nutriólogo (vínculo activo) |
| GET / PATCH / DELETE | `/pacientes/{id}/laboratorios/{lab_id}`                    | Nutriólogo (vínculo activo) |
| GET                  | `/analitos`                                                | Nutriólogo o Admin          |

La respuesta de antropometría incluye `imc` calculado en el momento; el detalle
de laboratorios incluye por resultado `analito_clave`, `analito_nombre`,
`unidad` (snapshot del catálogo) y `fuera_de_referencia`.

### Verificación

- `uv run pytest tests` → **43 passed** contra PostgreSQL real (más los unitarios
  de lógica pura; SQLite se conserva solo para esos).
- `uv run alembic upgrade head` / `downgrade base` / re-`upgrade` limpios sobre
  PostgreSQL real, incluyendo `0001_identidad` (sin cambios).
- `uv run python -m compileall -q src tests migrations` → OK.
- `uv run python -m nutrismart_back.scripts.seed_analitos` → idempotente
  ( segunda corrida: 0 nuevos ).

### Cobertura de pruebas

CRUD completo de ambos recursos; IMC con casos exactos y rechazo de dominio
inválido; fecha futura → 422; valor implausible → 422; valor fuera de
referencia → guardado y marcado (`fuera_de_referencia`); unidad incorrecta → 422;
estudio atómico (un resultado inválido no persiste nada); analito duplicado → 422;
analito inexistente → 422; aislamiento entre nutriólogos → 404; vínculo revocado
→ 404; admin sin acceso a datos clínicos → 403 (y sí al catálogo); bitácora
escrita con `paciente_id` en crear/leer/actualizar/eliminar; borrado lógico no
aparece en listados; filtros de listado (`analito`, `desde`, `hasta`).

### Decisiones propias y desviaciones

1. `ResultadosLaboratorio.laboratorio` no usa `cascade` del lado hijo; el
   reemplazo de resultados se hace sustituyendo la lista cargada
   (`delete-orphan` del lado padre). Riesgo idéntico cero en baja lógica.
2. `LaboratorioActualizar` permite `notas: null` explícito para borrar notas
   (distinción por `model_fields_set`).
3. Los tres modelos nuevos usan `__mapper_args__ = {"eager_defaults": True}`:
   con `func.now()` en `onupdate`, PostgreSQL expira `actualizado_en` tras un
   UPDATE y la lectura lazy falla en contextos async (`MissingGreenlet`).
   **Cambio latente detectado en código previo:** los modelos de identidad
   (`pacientes`, `nutriologos`) presentarán el mismo problema al probarse contra
   PostgreSQL real; no se tocaron para no alterar el contrato de esta tajada.
   Pendiente: decidir si se aplica `eager_defaults` ahí (recomendado).
4. `get_paciente_del_nutriologo` intacta; `Paciente.actualizar/Error` sin
   cambios. Ningún endpoint previo cambió de ruta (se añadieron sub-routers).
5. La unidad del resultado es opcional en la solicitud; si se envía y no
   coincide con la del analito → 422 (no se convierten unidades). El snapshot
   siempre lleva la unidad del catálogo.
6. Mensajes de error en español sin exponer datos del paciente.

### Pendientes y limitaciones

- `ref_min`/`ref_max` del seed quedan en `null`: **pendiente de validación por
  el nutriólogo asesor** (no se inventan valores clínicos). Solo se sembraron
  rangos _plausible_ amplios para detectar capturas imposibles (RNF17).
- `rangos_referencia` (por edad/sexo) existe en el modelo pero sin uso aún.
- El catálogo de analitos no tiene CRUD (solo seed); el admin aún no puede
  editar analitos desde endpoints (fase a coordinar con RF19 del catálogo global).
- El texto legal vigente aún no se proporcionó ni aprobó. En desarrollo/pruebas,
  hasta configurar `AVISO_PRIVACIDAD_VERSION` y `AVISO_PRIVACIDAD_TEXTO`, el
  endpoint de aviso y la aceptación del vínculo responden 503; en producción
  la aplicación no inicia sin ambas. Las pruebas usan texto ficticio.
- La recuperación/restablecimiento de contraseña (RF09) y sus límites están implementados en `/auth/recuperar-contrasena` y `/auth/restablecer-contrasena`; la migración `0008_tokens_recuperacion` guarda solo el hash SHA-256 del token.
- Por decisión del usuario, el admin no requiere perfil propio de contacto (RF08) en el producto.
- El flujo para pacientes menores de 18 años y consentimiento de padre/madre/tutor no está definido ni implementado; los menores quedan bloqueados.
- La protección append-only se aplica desde la migración `0006`; debe conservarse al desplegar y la cuenta de ejecución no debe tener privilegios de superusuario.

## Reporte de implementación — Tajadas B y C

### Tajada B: catálogo de alimentos

- Implementados esquemas Pydantic completos, colección MongoDB con JSON Schema estricto, índices de texto/propietario/fuente y CRUD con filtros por rol y propietario.
- Endpoints: `GET /alimentos`, `GET /alimentos/grupos`, `GET /alimentos/{id}`, `POST /alimentos`, `PATCH /alimentos/{id}`, `DELETE /alimentos/{id}`. Nutriólogo ve globales y propios; admin solo globales; paciente recibe 403.
- ETL local en `scripts/importar_usda.py`: lista opcional, CSV de porciones, `--dry-run`, nutrientes faltantes como `null`, reporte de números/unidades/nombres incongruentes y alimentos inactivos mientras falten datos de porción o grupo.
- Pruebas contra MongoDB real: validación, `null` vs `0`, aislamiento, índices únicos, baja lógica, búsqueda, batch lookup, auditoría de globales y ETL idempotente.

### Tajada C: menús, cálculo y asignación

- Migración `0003_menus`; no se creó la tabla `reglas`. Menús y asignaciones quedan en PostgreSQL con estados `borrador|calculado|archivado`.
- Endpoints: `GET/POST /menus`, `GET/PATCH/DELETE /menus/{id}`, `POST /menus/{id}/comidas`, `PUT/DELETE /menus/{id}/comidas/{comida_id}`, `POST /menus/{id}/calcular`, `PATCH /menus/{id}/ajustes`, `POST /menus/{id}/asignar`, `POST /calculos/preview`, `GET /pacientes/{id}/menus`, `GET /pacientes/me/menus` y `GET /pacientes/me/menus/{asignacion_id}`.
- El cálculo usa una consulta Mongo `$in` y el motor `domain/calculo/motor.py`; ajustes se guardan como historial sin sobrescribir los totales y asignaciones congelan snapshots. El paciente solo recibe la vista pública del snapshot, también tras revocar el vínculo.
- Se corrigió el motor para que nutrimentos ausentes no produzcan un total `0`; mantiene `null`, incompletos y advertencias.

### Verificación de B y C

- `uv run pytest -q tests`: **57 passed** contra PostgreSQL y MongoDB reales, además de pruebas unitarias puras del motor.
- `tests/test_migraciones.py`: `upgrade head`, `downgrade 0001`, re-upgrade, `downgrade base` y upgrade final limpios en PostgreSQL efímero.
- `uv run python -m compileall -q src tests migrations`: correcto.
- `crear_coleccion_alimentos.py` es idempotente; el ETL se probó con un JSON local pequeño y su reimportación no duplica documentos.

## Reporte de implementación — Consentimientos (RF13)

- Migración `0004_consentimientos` y modelo PostgreSQL `Consentimiento`: guarda copia exacta/versionada del aviso, SHA-256, afirmaciones separadas de aceptación del aviso y consentimiento expreso de datos sensibles, usuario, paciente, fecha, IP y revocación.
- Rutas: `GET /pacientes/me/consentimientos/aviso-vigente`, `GET /pacientes/me/consentimientos`, `POST /pacientes/me/consentimientos/{id}/revocar`. `POST /pacientes/me/vinculo/aceptar` ahora requiere versión vigente y aceptación expresa; activa vínculo y crea evidencia en la misma transacción.
- La revocación del consentimiento revoca el vínculo; el nutriólogo pierde acceso y las asignaciones existentes del paciente se conservan según la regla de snapshots.
- Se exige fecha de nacimiento y mayoría de edad (18+). Sin fecha → 422; menor → 403. No se implementa todavía consentimiento mediante tutor.
- Los vínculos que ya estaban activos al aplicar la migración pasan a `pendiente` para solicitar consentimiento. El downgrade restaura aquellos que no fueron reaceptados.
- Configuración requerida antes de aceptar en un entorno real: `AVISO_PRIVACIDAD_VERSION` y `AVISO_PRIVACIDAD_TEXTO`. Sin ambas, las rutas de aviso y activación responden 503. El proyecto no inventa el contenido legal; necesita aprobación legal antes del despliegue.
- Se añadió prueba de integración para aceptación/versionado/hash/bitácora, falta de configuración, consentimiento explícito, edad, revocación y aislamiento de registros.
- Verificación final: `uv run pytest -q` → **63 passed** (PostgreSQL y MongoDB reales, además de lógica pura); `tests/test_migraciones.py` → **2 passed**, incluido ciclo upgrade/downgrade y transición de vínculos legados; `compileall` y validación JSON de OpenAPI correctos.

### Decisiones, limitaciones y contratos

- `alcance` omitido en `GET /alimentos` incluye los alimentos globales y propios accesibles; `global` y `propios` filtran explícitamente. El admin siempre queda restringido a globales.
- `POST /menus` requiere una estructura inicial completa. Las ediciones de estructura requieren `version`, incrementan la versión y devuelven el menú a `borrador`. DELETE de comida requiere `?version=`.
- La asignación valida el vínculo activo en el servicio usando el `paciente_id` del cuerpo; no se usa ese ID como autorización sin verificarlo contra la identidad del token.
- No se proporcionó un archivo real de USDA durante la tarea. Por ello no se afirma validación empírica de cada equivalencia contra un archivo concreto; el ETL comprueba `nutrient.number`, nombre y unidad en el archivo local y reporta lo desconocido o incongruente sin mapearlo.
- Se añadió RF09 y el pre-registro de nutriólogos pasó a 202 genérico para reducir enumeración de correo. El registro de pacientes por invitación conserva el contrato anterior por decisión de alcance.
- Continúan pendientes la configuración y aprobación legal del aviso, rangos de referencia clínicos y decisiones de despliegue. El usuario confirmó que no se requiere perfil propio para admin. En fases posteriores quedan asistente, reglas/generación, menús cíclicos, duplicación y evolución. El catálogo de analitos sigue siendo de solo lectura y seed.

## Reporte de implementación — Rate limiting y bloqueo de login (RNF06)

- Se añadió la migración `0005_limites_autenticacion` y la tabla PostgreSQL `limites_autenticacion`; el UPSERT atómico comparte el estado del límite entre instancias backend.
- `POST /auth/login` permite 30 intentos por IP en una ventana de 15 minutos; el intento 31 activa el bloqueo de IP por 15 minutos. Cinco fallos consecutivos bloquean durante 15 minutos la combinación correo+IP; un login correcto elimina el contador de fallos de esa combinación.
- El rechazo responde HTTP 429 con `Retry-After` y un mensaje genérico. Correo e IP no se guardan directamente: los buckets se identifican mediante HMAC con `JWT_SECRET`. La IP se toma de `request.client.host`; no se confía en `X-Forwarded-For` desde la aplicación.
- Configuración por entorno: `AUTH_LOGIN_IP_MAX_ATTEMPTS` (30), `AUTH_LOGIN_FAILURE_MAX_ATTEMPTS` (5), `AUTH_LOGIN_WINDOW_SECONDS` (900) y `AUTH_LOGIN_LOCK_SECONDS` (900).
- El bloqueo por identidad se limita a la combinación con IP para reducir el riesgo de bloqueo global malicioso de cuentas. La recuperación aplica límites separados por correo, IP y canje de token.
- Los buckets vencidos se eliminan oportunistamente con un índice de fecha. Se mantiene una rama SQLite para las pruebas unitarias legadas; el estado compartido real se valida en PostgreSQL.
- Verificación final: `uv run pytest -q` → **68 passed** (incluye las pruebas de PostgreSQL y MongoDB reales); `tests/test_migraciones.py` pasa dentro de la suite con upgrade/downgrade en bases PostgreSQL efímeras; `compileall` correcto y `openapi.json` contiene la respuesta 429 con `Retry-After`.

## Reporte de implementación — Bitácora inalterable, limpieza y CI

- La migración `0006_bitacora_inmutable` revoca a `PUBLIC` los permisos `UPDATE`, `DELETE` y `TRUNCATE` sobre `bitacora`; triggers PostgreSQL rechazan cambios de filas o truncados, incluso si accidentalmente se ejecutan con el usuario propietario. Los `INSERT` de bitácora y consultas continúan funcionando. Solo un administrador de base de datos puede retirar los triggers.
- `RefreshTokenRepository.eliminar_expirados_o_revocados` elimina, en lotes con `FOR UPDATE SKIP LOCKED`, tokens cuyo vencimiento ya pasó o que fueron revocados. Comando: `uv run python -m nutrismart_back.scripts.limpiar_refresh_tokens`; admite `--batch-size` (por defecto 1000). Programar como tarea diaria externa.
- Se añadió `.github/workflows/backend-ci.yml` en la raíz del repositorio. Usa PostgreSQL 16 y MongoDB 7 como servicios, sincroniza dependencias con `uv.lock`, ejecuta toda la suite y compila el código Python en push/PR que afecte al backend o al propio workflow.
- Verificación: la suite completa ejecutada con PostgreSQL y MongoDB reales dio **81 passed**. Las pruebas PostgreSQL de inmutabilidad (`UPDATE`, `DELETE`, `TRUNCATE`) y la invocación del comando de limpieza con lote de 1 confirman que elimina solo expirados/revocados y conserva el token vigente; el ciclo completo de migraciones incluye el upgrade/downgrade de `0006`. `compileall`, la carga YAML del workflow y `git diff --check` pasaron.

## Reporte de implementación — Bootstrap admin, configuración y salud

- `scripts/crear_admin_inicial.py` crea un administrador activo mediante variables temporales `BOOTSTRAP_ADMIN_EMAIL` y `BOOTSTRAP_ADMIN_PASSWORD`. Se ejecuta tras migrar PostgreSQL: `uv run python -m nutrismart_back.scripts.crear_admin_inicial`.
- El comando rechaza contraseñas inválidas, correo ya usado o cualquier base que ya tenga un administrador. Usa un advisory lock transaccional de PostgreSQL para evitar carreras entre ejecuciones y no imprime ni persiste la contraseña en claro.
- La configuración se valida en el lifespan antes de servir tráfico: URLs PostgreSQL/MongoDB, nombre de base, expiraciones y límites positivos, JWT de al menos 32 bytes, secreto de ejemplo prohibido en producción y las dos variables de aviso configuradas juntas. Producción también requiere el aviso configurado y rechaza `*` en `CORS_ORIGINS`; desarrollo/pruebas puede omitir el aviso, pero las rutas de consentimiento responden 503. La aprobación legal del texto sigue siendo responsabilidad del proyecto.
- `GET /health` ejecuta una consulta liviana `SELECT 1` y `ping` MongoDB. Responde 200 si ambas bases están accesibles; en caso contrario, 503 e indica el componente fallido sin incluir detalles de conexión. El fallo queda registrado en el log del servidor.
- Se documentaron `APP_ENV` y las variables de bootstrap en `.env.example`. El bootstrap no está pendiente; siguen pendientes recuperación de contraseña y controles de recuperación. Por decisión del usuario, no se requiere perfil propio para admin.
- Verificación final de la iteración de bootstrap y salud: la suite completa en ese momento dio **79 passed** con PostgreSQL y MongoDB reales; pruebas de salud para disponibilidad y caída de cada base, startup con y sin configuración válida, bootstrap y login del admin creado. `compileall` correcto y OpenAPI contiene la respuesta 503 de `/health`.

## Reporte histórico de verificación del backend (29-10-2026)

- Archivos actualizados en esta verificación: migración `0007_alineacion_indices_clinicos.py`; metadata de los modelos clínicos y `eager_defaults` de identidad; servicios `antropometria.py`, `menus.py` y script `importar_usda.py`; pruebas de migración, identidad, menús y matriz OpenAPI; `pyproject.toml`, `uv.lock`, workflow CI, export `openapi.json` y documentación raíz/backend.
- La exportación OpenAPI debe incluir RF09 y el contrato genérico del pre-registro. `tests/test_matriz_autorizacion.py` exige una política para cada operación; el test de contrato exige regenerar el archivo si difiere de `app.openapi()`.
- Verificación de bases: contenedores PostgreSQL 16 y MongoDB 7 saludables. `tests/test_migraciones.py` → **2 passed**, incluyendo `upgrade head → downgrade base → upgrade head` en base efímera y conservación de datos de vínculos durante `0004_consentimientos`. `alembic check` → sin operaciones pendientes.
- En esa ejecución histórica, la suite dio **84 passed** y 76.42% global. La verificación posterior de cierre, registrada en el `agents.md` raíz, sustituyó esas cifras.
- Las regresiones confirman admin sin acceso clínico (403), paciente sin acceso al catálogo (403), snapshots inmutables ante edición/desactivación, rechazo de replay de refresh tokens, un solo `$in` para recuperar ingredientes del catálogo y cálculo diario bajo 1 s en el caso probado.
- En la verificación posterior: Ruff, mypy y Bandit pasan; `pip-audit --skip-editable` no encontró vulnerabilidades conocidas (omite el paquete local editable).
- La imagen Docker se construyó y arrancó como usuario sin privilegios; `/api/v1/health` respondió 200 con las dos bases reales. CI incorpora gitleaks, Bandit, compilación y build Docker.
- El respaldo/restauración se ejecutó en bases aisladas PostgreSQL 16 y MongoDB 7 y comparó correctamente una fila y un documento sintéticos. RNF21 registró 0.029428 s para 7×6×5 ingredientes.
- B8 y la cobertura global mínima se completaron en la verificación de cierre; el detalle final está en el reporte siguiente y en `../agents.md`, sección 13.
- Por decisión del usuario, el administrador no requiere perfil propio de contacto; no se implementa esa vista de RF08. RF09 está implementado; la verificación global restante se informa en el reporte de cierre, sin marcar como cerrados puntos no ejecutados.

## Reporte de cierre de verificación B (29-10-2026)

- Suite completa: `139 passed`, cobertura global `83.98%` y `domain/calculo/` `96.97%`. CI exige 80% global y 90% en cálculo. `pyproject.toml` usa `[tool.coverage.run] concurrency = ["greenlet"]` para que Coverage no pierda las líneas ejecutadas después de un `await` de SQLAlchemy async.
- B8: con 1,000 pacientes, 10,000 alimentos y 50,000 resultados, PostgreSQL usó `ix_nutriologos_usuario_id` + `ix_pacientes_nutriologo_id`, `ix_laboratorios_paciente_fecha`, `ix_analitos_clave` e `ix_resultados_analito_laboratorio`; MongoDB usó `ix_alimentos_texto`. Con 100 solicitudes y concurrencia 10, p50/p95 fueron: login 676.0/825.6 ms; lista de pacientes 77.1/102.6 ms; búsqueda de alimentos 50.9/91.9 ms; cálculo preview 36.1/70.7 ms. Todos bajo los umbrales (2,000 ms y 1,000 ms).
- B9: la imagen Docker construyó y arrancó como `nutrismart:nutrismart`. `/api/v1/health` respondió 200 con ambas bases; 503 con `mongo: no_disponible` al detener MongoDB; 503 con `postgres: no_disponible` al detener PostgreSQL; y volvió a 200 al restaurarlas. Se ajustó `api/health.py` para tratar también `OSError`/`ConnectionRefusedError`, no solo `SQLAlchemyError`, con prueba de regresión parametrizada. Gitleaks local no encontró secretos.
- RNF21: el menú 7×6×5 se calculó en `0.038763 s` en la corrida final, dentro del límite de 1 s.
- Módulos bajo 85%: `core/deps.py` 73%, `db/postgres.py` 75%, `repositories/analitos.py` 74%, `repositories/base.py` 77%, y varios scripts CLI/ETL (`benchmark_rendimiento.py` 0%, `crear_coleccion_alimentos.py` 84%, `importar_usda.py` 63%, `limpiar_refresh_tokens.py` 69%, `respaldar_y_verificar.py` 33%, `seed_analitos.py` 0%), además de `services/email.py` 81% y `services/pacientes.py` 78%. Plan: pruebas de integración para repositorios y caminos de error de dependencias, y pruebas de CLI/ETL; sin exclusiones.
- Sigue pendiente la decisión de producto sobre la diferencia 201/409 en el registro de pacientes por invitación. Confirmar migraciones anteriores a `0007` con historial Git no es posible en este workspace: ambos repositorios locales no tienen commits y el remoto `origin` no expone referencias.

## Reporte de implementación — ETL de la Base de Alimentos de México (BAM) (08-11-2026)

- Se añadió `scripts/importar_bam.py` para xlsx locales de BAM 18.1.1. Detecta la hoja y el encabezado por `codigomex2` + `nombre_del_alimento`, normaliza números, omite filas sin nombre/código y reporta valores inválidos o negativos sin convertirlos en `0`.
- Mapeo al esquema del catálogo: energía, macronutrientes, lípidos, vitaminas, calcio, hierro, zinc y fibra. La vitamina D se convierte de UI a µg (÷40); el folato usa `folate_dfe`. Hierro hem/no hem, ácido fólico, folato natural, folato DFE y vitamina D en UI se conservan en `extra`.
- Por decisión del usuario, cada alimento se carga como fuente independiente `bam` con `id_externo = codigomex2`, `nombre_en` igual al español, porción por defecto de 100 g y estado `activo`. La BAM no publica sodio, potasio ni fósforo: esos campos quedan `null` y el informe lo advierte. `grupo_smae` y `categoria_usda` quedan `null`.
- Importación idempotente con el índice único `fuente.tipo + fuente.id_externo`; `--dry-run` analiza sin escribir. Se añadió `openpyxl` como dependencia y `pandas-stubs` para mypy.
- Verificación: archivo real con `2,045` alimentos procesados e insertados; segunda ejecución `0` insertados. `tests/test_importar_bam.py` → `3 passed` (mapeo, `null` vs `0`, conversión de vitamina D, porción por defecto, duplicados, dry-run e idempotencia). Ruff y mypy sin errores.

## Reporte de implementación — ETL de ingredientes USDA FNDDS 2021-2023 (08-11-2026)

- Se añadió `scripts/importar_usda_fndds.py` para el xlsx local `2021-2023 FNDDS At A Glance - Ingredient Nutrient Values.xlsx`. Detecta la hoja y el encabezado por `Ingredient code`, `Nutrient code` y `Nutrient value`; normaliza códigos y números, omite códigos fuera de la selección curada y reporta valores inválidos o negativos sin convertirlos en `0`.
- La selección curada vive en `CODIGOS_MEXICO` dentro del script: 261 códigos únicos de ingredientes de consumo habitual en México (incluye nopales, chayote, jícama, tortillas, tamales, quesos frescos, chorizo, pan dulce, salsas y especias). Se validó que los 261 existen en el archivo y que todos tienen energía, proteína, sodio, potasio y fósforo.
- Por decisión del usuario cada ingrediente se carga como fuente independiente `usda_fndds` con `id_externo = código de ingrediente`, `nombre_en` igual al nombre FNDDS, porción por defecto de 100 g, `grupo_smae`/`categoria_usda` en `null` y estado `activo`. El tipo separado evita colisiones con los `fdcId` de la importación USDA JSON.
- Mapeo al esquema del catálogo: energía, macronutrientes, lípidos, vitaminas, minerales, agua, azúcar, fibra y alcohol. El folato usa `Folate, DFE` (435), no `Folate, total` (417). Se conservan en `extra` folato total, ácido fólico, folato natural, retinol, colina, magnesio, cobre, cafeína y teobromina. FNDDS no publica B5: `vitamina_b5_mg` queda `null` y el informe lo advierte.
- Importación idempotente con el índice único `fuente.tipo + fuente.id_externo`; `--dry-run` analiza sin escribir. Se añadieron `tests/test_importar_usda_fndds.py` con 3 pruebas (mapeo/DFE/`null` vs `0`, porción 100 g, exclusión de códigos no curados, dry-run e idempotencia, archivo sin encabezado).
- Verificación: archivo real con `261` ingredientes procesados e insertados; segunda ejecución `0` insertados. Total del catálogo `2,306` (2,045 BAM + 261 FNDDS). Suite completa `151 passed`; `ruff` y `mypy` sin errores.

## Reporte de extracción OCR del SMAE (08-11-2026)

- Se reescribió `scripts/extraer_smae.py` para extraer localmente las tablas escaneadas del SMAE con Tesseract HOCR y OpenCV. Detecta las líneas verticales de la tabla, escala la plantilla de columnas según el DPI, agrupa palabras por línea, une continuaciones del nombre del alimento y separa celdas numéricas pegadas.
- El renderizado por defecto es a 300 dpi; `--paginas` permite rangos/listas y `--excluir-paginas` omite páginas de encabezados rotados. `--filtrar` conserva solo filas con nombre de alimento, confianza mínima y algún dato nutrimental, y descarta encabezados repetidos.
- Comando usado para el archivo limpio: `uv run python -m nutrismart_back.scripts.extraer_smae --pdf data/raw/smae.pdf --salida data/processed/smae_pasada_1_limpio.xlsx --paginas 16-214 --excluir-paginas 131,132,143,162,189,202,203,206 --filtrar`.
- Resultado: `2,871` filas de `180` páginas, confianza OCR media `66.3`; `649` filas quedaron por debajo de 60 de confianza y requieren revisión. Las páginas 1-15 y 215-232 contienen portada, índices y ejemplos de menús, no tablas de composición; se excluyeron del archivo limpio.
- Verificación: `tests/test_extraer_smae.py` → `5 passed` (normalización, tokens, fracciones, páginas y filtros); suite completa `156 passed`; `ruff` y `mypy` sin errores.

## Reporte de importación SMAE en cuarentena (09-11-2026)

- El usuario confirmó autorización escrita para cargar las tablas del SMAE. Por decisión del usuario, y ante la pérdida de puntos decimales del OCR, las filas se importan **inactivas** y no aparecen en el catálogo hasta revisión clínica.
- `scripts/importar_smae.py` usa el xlsx limpio, convierte los valores por porción a 100 g con `valor × 100 / peso_neto_g` (usa el peso bruto si falta el neto), asigna `fuente.tipo = "smae"`, `id_externo = "smae-2024-p{page}-f{row}"` y conserva los valores originales por porción en `extra.valores_porcion`.
- Decisiones de mapeo: la vitamina A y el ácido fólico se interpretan como **mcg** (no mg); el índice glicémico se guarda en `extra`; la carga glicémica se convierte a 100 g; `grupo_smae` queda `null`; `unidad` usa `"pendiente"` si falta.
- Resultado: `2,871` procesadas e insertadas, `0` activas, `2,871` inactivas; `2,778` con peso de conversión y `93` sin peso. `2,273` filas tenían al menos un nutrimento fuera del rango plausible; esos valores se anularon y se registraron en `extra.valores_fuera_de_rango`. La segunda ejecución insertó `0`. Catálogo total: `5,177` (`2,045` BAM + `261` FNDDS + `2,871` SMAE).
- La importación imprime `1,986` advertencias de valores OCR ignorados. No se activó ninguna fila: falta corregir decimales/columnas contra el PDF y validar clínicamente.
- Verificación: `tests/test_importar_smae.py` → `3 passed` (conversión, cuarentena, peso bruto, valores fuera de rango, dry-run e idempotencia, archivo sin encabezado); suite completa `159 passed`; `ruff` y `mypy` sin errores.

## Filtro por fuente, muestra SMAE y menús de prueba (09-11-2026)

- Se añadió `fuente=usda|smae|bam` a `GET /api/v1/alimentos`; `usda` se traduce a `fuente.tipo ∈ {usda, usda_fndds}`. El filtro se propaga por API, servicio y repositorio, y se cubrió con `test_filtro_por_fuente_agrupa_usda_y_fndds`.
- Para poder verificar el catálogo sin activar filas dudosas, `scripts/activar_muestra_smae.py` activa 6 alimentos SMAE con valores internamente consistentes y sin `extra.valores_fuera_de_rango`: papa cocida, agua de coco, galletas danesas, kibis, Activia natural y frijol xpelón. Cada fila conserva `extra.requiere_revision = true` y recibe `extra.muestra_prueba = true`; no es validación clínica.
- Estado tras la activación: `261` alimentos USDA (`usda_fndds`), `2,045` BAM y `6` SMAE activos; el total del catálogo sigue en `5,177`. Las 2,865 filas SMAE restantes permanecen inactivas.
- OpenAPI se regeneró y el contrato se actualizó. `openapi.json` incluye el parámetro `fuente` como enum.
- Verificación: suite completa `160 passed`; `ruff` y `mypy` sin errores; `tests/test_importar_smae.py` cubre también la activación curada, omisión de filas con valores fuera de rango e idempotencia básica.

## Validación automática de filas SMAE (09-11-2026)

- Por decisión del usuario se aplicó validación automática con corrección heurística de decimales a las filas SMAE en cuarentena; la activación no equivale a validación clínica.
- `scripts/validar_smae.py` evalúa cada fila inactiva: exige confianza OCR ≥ 60, peso utilizable (neto, bruto o bruto cuando el neto es menor a la mitad) y coherencia energética de Atwater `4P + 9L + 4C` con tolerancia `max(10 kcal, 30%)`. Para corregir la pérdida de puntos decimales prueba escalas `1, 0.1 y 0.01` solo sobre valores enteros, prefiere una escala común para los tres macronutrientes y luego permite escalas por campo. Anula nutrimentos opcionales fuera de límites plausibles y aplica límites cruzados (saturados/mono/poli ≤ lípidos; azúcar/fibra ≤ hidratos).
- Las filas activadas conservan `extra.requiere_revision = true`, reciben `extra.validacion_automatica = true`, `extra.motivo_activacion`, `extra.correcciones_decimales`, `extra.error_atwater_rel`, `extra.omitidos_validacion` y `extra.valores_100g_validados`; la corrección de peso queda en `extra.peso_neto_corregido_de_bruto` y `extra.peso_neto_original_g`.
- Resultado de la ejecución: `1,726` activadas y `1,139` no válidas. Motivos agrupados: `649` por confianza OCR menor al mínimo, `435` por falta de combinación consistente de energía y macronutrientes y `55` por falta de peso neto/bruto válido. Estado SMAE: `1,732` activas (1,726 automáticas + 6 curadas) y `1,139` inactivas; catálogo total sin cambios en `5,177`.
- Verificación: `tests/test_validar_smae.py` → `6 passed` (corrección de decimales, confianza baja, inconsistencia de macros, peso bruto por neto absurdo, anulación de opcionales imposibles, dry-run/escritura e idempotencia); `ruff` y `mypy` sin errores.


## Generación automática de menús diarios (RF27) — 13-11-2026

- Se añadió el dominio puro `domain/calculo/generador.py`: recibe alimentos candidatos con sus nutrimentos por 100 g, comidas con porcentaje de energía y un objetivo diario; filtra candidatos sin datos para el objetivo o las restricciones estrictas, prueba combinaciones y resuelve porciones con descenso por coordenadas. No conoce HTTP, MongoDB ni umbrales clínicos.
- `POST /api/v1/menus/generar` valida rol N, vínculo activo, acceso a los alimentos, objetivos, distribución de comidas y límites de porción. Ejecuta 40 intentos, evalúa cada uno con las restricciones del paciente y conserva el de menor error no bloqueado. Si ningún intento cumple las restricciones estrictas responde 409 y no persiste nada; si faltan datos para una restricción estricta responde 422.
- El menú se guarda en PostgreSQL como `diario`, estado `calculado`, versión 1 y `calculado_version` 1, con estructura, snapshots por ingrediente, totales y metadatos de generación en `totales.generacion`. La respuesta incluye `menu`, `evaluacion_restricciones`, `objetivo`, `logrado` y `error_objetivo`. La operación se audita como `generar`.
- Se agregaron pruebas puras en `tests/domain/test_generador.py` y de integración en `tests/test_generacion_menus.py` (éxito, bloqueo por restricción estricta, datos incompletos y acceso a paciente/alimentos). Se actualizó la matriz de autorización y `openapi.json`.
- Verificación: `uv run pytest -q` → `190 passed`; `ruff` y `mypy` sin errores; contrato OpenAPI regenerado.

## Menús cíclicos manuales (RF27) — 13-11-2026

- Migración `0011_menus_ciclicos`: agrega el valor `ciclico` al enum `tipo_menu` y la restricción `ciclo_dias_en_rango` (`NULL` o 1–28). El downgrade elimina la restricción; el valor del enum se conserva por la limitación de PostgreSQL para quitar valores.
- `MenuCrear` y `MenuActualizar` aceptan `fecha_inicio`; solo los menús cíclicos pueden usarla. `EstructuraMenu` y los endpoints de comidas aceptan hasta 28 días. El servicio exige días consecutivos desde 1 en cíclicos y mantiene el máximo de 7 para semanales.
- `ciclo_dias` se deriva de `len(estructura.dias)` al crear, extender o recortar el patrón; nunca lo envía el cliente. Cambiar la estructura invalida el cálculo y actualiza el ciclo. Cambiar solo la fecha de referencia no invalida totales.
- La asignación guarda `ciclo_dias` y `fecha_inicio_referencia` en el snapshot. `MenuPacienteRespuesta` expone `ciclo_dias` y `dia_ciclo_actual`; este último usa la fecha de inicio de la asignación y el módulo del ciclo. No se expanden años ni se generan fechas diarias.
- Pruebas nuevas en `tests/test_menus_ciclicos.py`: alta/edición del patrón, validación de fecha y días consecutivos, límites de 28 días/semanal, asignación y snapshot, y día actual del paciente.
- Verificación: `uv run pytest -q` → `193 passed`; `ruff`, `mypy` y `alembic check` sin errores; `openapi.json` regenerado y contrato validado.

## Exportación de planes y cálculos (RF30) — 16-11-2026

- Se añadió `services/exportacion.py` con un modelo de plan independiente de la persistencia y serializadores CSV, XLSX (`openpyxl`) y PDF (`reportlab`). Los nutrimentos conservan la semántica de `None`: se muestran como “Sin dato” y nunca se suman como cero.
- Endpoints nuevos: `GET /api/v1/menus/{menu_id}/exportar`, `GET /api/v1/pacientes/me/menus/{asignacion_id}/exportar` y `GET /api/v1/pacientes/{paciente_id}/menus/{asignacion_id}/exportar`, con `formato=csv|xlsx|pdf`. Los dos últimos exportan la copia fija del snapshot asignado, no el menú original.
- El PDF es imprimible en A4 e incluye paciente, fechas, resumen nutrimental, ajustes, advertencias, totales por día y detalle por ingrediente. XLSX genera las hojas `Resumen`, `Plan` y `Cálculos`; CSV conserva una tabla plana con filas de totales y notas. El PDF responde `inline`; CSV y XLSX, `attachment`.
- Se añadieron `reportlab` y los stubs `types-reportlab`/`types-openpyxl`. La matriz de autorización, el contrato OpenAPI y los tipos del frontend se actualizaron.
- Pruebas nuevas en `tests/test_exportacion_menus.py`: CSV, XLSX y PDF del menú, exportación del snapshot por nutriólogo y paciente, formato inválido y aislamiento de propiedad.
- Verificación: `uv run pytest -q` → `196 passed`; `ruff`, `mypy` y `alembic check` sin errores; `openapi.json` regenerado y contrato validado.

## Importación de menús (RF29) — 17-11-2026

- Se añadió la migración `0012_importaciones_menus` y el modelo `importaciones`: archivo diferido, estado (`pendiente|procesando|completada|con_errores|fallida`), errores/resumen JSONB, `menu_ids` y marcas de tiempo. La importación no crea menús parciales: si una fila falla, no persiste ningún menú y deja los errores para corregir el archivo.
- `domain/importacion/plantilla.py` es puro: acepta `.xlsx` y `.csv`, detecta delimitador/BOM, valida encabezados, agrupa filas por menú, exige días consecutivos y fechas válidas, y reporta fila/columna. Límites: 900 KB (por debajo del cuerpo de 1 MiB del BFF), 2,000 filas, 10 menús y 500 ingredientes por menú.
- `services/plantillas_importacion.py` genera una plantilla CSV con BOM y otra XLSX con hojas `Cálculos` e `Instrucciones`. `services/importaciones.py` resuelve alimentos por ID o nombre exacto con colación española, prefiere los propios, rechaza ambigüedades, construye menús `calculado` versión 1 con snapshots y totales, audita `importar` y comparte la resolución de IDs con la edición normal de menús.
- Redis + ARQ procesa la cola `importacion:{id}`. `POST /api/v1/importaciones` responde 202; si Redis falla responde 503 y deja la importación `fallida`. Endpoints de plantilla, alta, listado y detalle en `/api/v1/importaciones`; el worker se ejecuta con `uv run arq nutrismart_back.workers.WorkerSettings`. `docker-compose.yml` incluye Redis y el servicio `worker`.
- Pruebas: `tests/domain/test_importacion_plantilla.py` y `tests/test_importaciones_menus.py` cubren plantillas, CSV/XLSX, agrupación, errores por fila, extensión rechazada, cola caída, snapshots, totales y auditoría. Verificación: `uv run pytest -q` → `208 passed`; `ruff`, `mypy`, `alembic check` y contrato OpenAPI correctos.

## Asistente de IA supervisado (RF28) — 18-11-2026

- Se agregaron `domain/asistente/anonimizacion.py` (lógica pura), `schemas/asistente.py`, `repositories/asistente.py`, `services/asistente.py`, `services/asistente_llm.py` y `api/asistente.py`. El asistente nunca aplica cambios: aceptar una propuesta crea un menú `borrador` con `MenuService`, no lo asigna ni recalcula.
- MongoDB incorpora `conversaciones_asistente`, `propuestas_asistente` y `memoria_asistente`, con `_id` UUID, filtro por `nutriologo_id`, `paciente_ref` en lugar de datos identificables y TTL configurable de 30 días en conversaciones (`expira_en`, refrescado al actualizar). `scripts/configurar_asistente.py` y el arranque aseguran colecciones, validadores e índices de forma idempotente.
- La anonimización reemplaza primero correos y teléfonos genéricos y después el nombre completo, correo y teléfono conocidos del paciente por `[paciente]`, `[correo]` y `[teléfono]`. Se aplica antes de guardar y antes de enviar al modelo. El contexto incluye edad, sexo, última antropometría/IMC, hasta 40 resultados, restricciones, alimentos accesibles y memoria; excluye nombres, fechas y notas.
- El proveedor es compatible con OpenAI y está deshabilitado por defecto (`ASISTENTE_LLM_PROVEEDOR=disabled`). Con `openai_compatible` exige `ASISTENTE_LLM_BASE_URL` y `ASISTENTE_LLM_MODELO`; sin proveedor, los mensajes responden 503. El modelo devuelve JSON y la propuesta se valida con `MenuService.previsualizar` y el motor determinista; no se aceptan totales calculados por la IA.
- Aceptación idempotente: reclama con estado `procesando` (bloqueo de 5 minutos), valida que los alimentos sigan activos y accesibles, crea el menú y marca `aceptada` con `menu_id`; si falla antes del menú, revierte a `pendiente`. Rechazar es idempotente y no crea menú. Ambas decisiones se auditan.
- API: 9 rutas/13 operaciones bajo `/api/v1/asistente` para conversaciones, mensajes, propuestas, aceptar/rechazar y memoria. La matriz de autorización y `openapi.json` se actualizaron.
- Pruebas: `tests/test_anonimizacion_asistente.py` y `tests/test_asistente.py` cubren anonimización, propuestas, aceptación/rechazo, memoria, aislamiento por nutriólogo, 503 sin proveedor y configuración de colecciones. Verificación: `uv run pytest -q` → `217 passed`; `ruff`, `mypy`, `alembic check` y contrato OpenAPI correctos.
- Límite: no se configuró un proveedor LLM real en este entorno; el flujo con modelo se verificó con un proveedor falso.
