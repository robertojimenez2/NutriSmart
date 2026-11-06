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
