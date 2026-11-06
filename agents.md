# AGENTS.md — Proyecto NutriSmart

> Documento de contexto para agentes de IA y desarrolladores. Léelo completo antes de escribir código.
> Si algo aquí contradice una instrucción puntual del usuario, pregunta antes de actuar.
> Nombre de trabajo: **NutriSmart** (repositorios `nutrismart-back` y `nutrismart-front`; nombre comercial pendiente de confirmar).

---

## 1. Resumen del proyecto

Aplicación web para **nutriólogos** que integra en una sola plataforma el cálculo nutrimental, la creación de menús (incluidos cíclicos), el registro clínico de pacientes y el seguimiento, con un **asistente de IA supervisado por el profesional**. Pone especial atención en pacientes con enfermedades crónicas (ejemplo guía: enfermedad renal crónica, ERC), donde se deben controlar nutrimentos como potasio, fósforo, sodio y proteína.

### Problema

- Muchos cálculos nutrimentales se hacen de forma manual, repetitiva e ineficiente.
- En enfermedades crónicas el cálculo es más complejo.
- Los nutriólogos suelen necesitar al menos dos herramientas distintas para trabajar bien.
- Los profesionales quieren aprovechar agentes de IA bajo su supervisión.

### Objetivo general

Desarrollar una aplicación web que integre cálculo nutrimental, generación de menús con restricciones clínicas y seguimiento de pacientes, con apoyo de un asistente de IA supervisado por el nutriólogo, para reducir el tiempo y los errores de la elaboración manual de planes alimenticios en pacientes sanos y con enfermedades crónicas.

### Objetivos específicos

1. Autenticación con roles, alta de nutriólogos con aprobación y vínculo nutriólogo-paciente con consentimiento.
2. Registro clínico (generales, antropométricos, laboratorio) con control de acceso por rol.
3. Catálogo de alimentos con nutrimentos (incluidos sodio, potasio, fósforo) ampliable con alimentos propios.
4. Cálculo nutrimental automático, verificable y ajustable por el nutriólogo.
5. Generación de menús y menús cíclicos con reglas y restricciones configurables.
6. Asistente de IA que proponga, sin aplicar nada sin confirmación del nutriólogo.
7. Importación de cálculos desde xls/csv mediante plantilla definida.
8. Seguimiento de la evolución del paciente.

### Criterios de éxito (valores X y N por definir)

- Diferencia de cálculo < X % frente a cálculos manuales de referencia (casos validados por un nutriólogo).
- Elaborar un plan toma al menos X % menos tiempo que el método actual.
- Un nutriólogo asesor valida las reglas del caso clínico elegido (ERC).
- Al menos N nutriólogos prueban el sistema y lo evalúan con encuesta de usabilidad.

---

## 2. Reglas de negocio confirmadas

- Un paciente tiene **un solo nutriólogo** (relación 1:N nutriólogo→pacientes).
- Un usuario tiene **un solo rol**: `nutriologo`, `paciente` o `admin`. No hay roles combinados.
- El **catálogo de alimentos solo es accesible a usuarios autenticados**. El paciente **no** consulta el catálogo; ve los alimentos únicamente dentro de sus menús.
- El registro del paciente es **por invitación** del nutriólogo.
- Un nutriólogo **no opera hasta ser aprobado** por el admin.
- Modificar datos de identidad del nutriólogo (nombre, cédula profesional) requiere **autorización del admin**; los datos de contacto se editan directamente.
- "Compartir menús" = asignarlos al paciente vinculado.
- El administrador gestiona el **catálogo global** de alimentos y **no necesita ver datos clínicos**.
- El asistente de IA **solo propone**; nada se aplica sin confirmación explícita del nutriólogo.
- El sistema es **apoyo a la decisión clínica**, no un dispositivo de diagnóstico. La responsabilidad clínica es del nutriólogo.

---

## 3. Fases del proyecto

| Fase        | Alcance                                                                                                                                                                                                                                                                                                     |
| ----------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **1 (MVP)** | Autenticación y roles, alta/aprobación/suspensión de nutriólogos, vinculación, registro clínico y laboratorios, catálogo de alimentos (global y propio), menús con cálculo nutrimental, verificación y ajuste manual, asignación y consulta de menús, bitácora, recuperación de contraseña, consentimientos |
| **2**       | Reglas y restricciones configurables, generación automática de menús y menús cíclicos, evolución del paciente                                                                                                                                                                                               |
| **3**       | Asistente de IA, importación xls/csv, exportación csv/xlsx/pdf                                                                                                                                                                                                                                              |

Fuera del alcance inicial: IA, generación automática, importación y seguimiento avanzado con gráficas.

---

## 4. Stack y arquitectura

| Capa          | Tecnología                                  | Responsabilidad                                                                               |
| ------------- | ------------------------------------------- | --------------------------------------------------------------------------------------------- |
| Frontend      | **Next.js** (App Router, TypeScript, React) | Solo UI y gestión de sesión. **Sin lógica de negocio**                                        |
| Backend       | **FastAPI** (Python, gestionado con **uv**) | Toda la lógica de negocio, cálculo, reglas clínicas, procesamiento de archivos y agente de IA |
| BD relacional | **PostgreSQL** (+ JSONB, opcional pgvector) | Fuente de verdad clínica y transaccional                                                      |
| BD documental | **MongoDB**                                 | Catálogo de alimentos y memoria del asistente                                                 |
| Caché y colas | Redis (+ ARQ/Celery/RQ)                     | Caché de catálogo y tareas en segundo plano                                                   |
| Contenedores  | Docker + docker-compose                     | Entorno reproducible                                                                          |

**Estilo:** monolito en capas dentro de FastAPI (routers → servicios → repositorios → modelos/esquemas), con un archivo por dominio en cada capa. No es MVC puro ni microservicios. El servicio debe ser **sin estado** para poder escalar horizontalmente (objetivo: miles de usuarios).

### Regla de persistencia políglota

> **PostgreSQL es la fuente de verdad de todo dato clínico y transaccional. MongoDB guarda solo contenido semiestructurado o derivado.**

- No hay llaves foráneas ni transacciones entre bases. Las referencias cruzadas son por ID y se validan en el servicio.
- Orden de escritura: primero PostgreSQL; lo secundario en Mongo con reintentos idempotentes (patrón outbox si hace falta).
- Borrado lógico, no físico, para alimentos.
- La **bitácora vive solo en PostgreSQL**, incluso para acciones sobre Mongo.

### Estructura de los proyectos

Se trabaja con **dos proyectos** (carpetas o repositorios separados): `nutrismart-back` y `nutrismart-front`. El contrato entre ambos es el **OpenAPI** del backend. Si están en repositorios distintos, copia este `AGENTS.md` y el `.claude/agents/` correspondiente en cada uno. No subir `node_modules/`, `.next/`, `.venv/`, `.env`, `__pycache__/`.

**Backend** (`nutrismart-back`, FastAPI, gestionado con **uv**): organizado por tipo técnico y, dentro de cada carpeta, un archivo por dominio con el mismo nombre en cada capa (`api/menus.py` → `services/menus.py` → `repositories/menus.py` → `models/menus.py` → `schemas/menus.py`).

```
nutrismart-back/
├── src/nutrismart_back/
│   ├── main.py            # app, routers bajo /api/v1, CORS
│   ├── api/               # routers (solo HTTP): auth, admin, nutriologo, paciente,
│   │                      #   invitaciones, alimentos, menus, calculos, health
│   ├── services/          # lógica de negocio y orquestación
│   ├── repositories/      # único acceso a PostgreSQL y MongoDB
│   ├── models/            # SQLAlchemy (PostgreSQL)
│   ├── schemas/           # Pydantic (Crear / Actualizar / Respuesta) y documentos Mongo
│   ├── db/                # postgres.py, mongo.py
│   ├── core/              # config, seguridad, dependencias de autorización
│   ├── domain/calculo/    # motor de cálculo y reglas clínicas: lógica PURA
│   └── scripts/           # ETL USDA/SMAE, seeds
├── tests/                 # refleja la estructura de src/
├── migrations/            # Alembic
├── pyproject.toml · uv.lock · .python-version · .env.example · Dockerfile
```

Capas permitidas: `api → services → repositories → db/models`. `domain/calculo/` no importa FastAPI, SQLAlchemy, Mongo ni `models/`.

**Frontend** (`nutrismart-front`, Next.js App Router, TypeScript):

```
nutrismart-front/
├── app/
│   ├── (public)/          # landing en "/", login, registro/{nutriologo,paciente},
│   │                      #   recuperar-contrasena, restablecer-contrasena, pendiente-aprobacion
│   ├── nutriologo/        # inicio, pacientes (+ [id] con pestañas), menus, alimentos,
│   │                      #   asistente, archivos, configuracion
│   ├── paciente/          # inicio, mis-menus, mi-nutriologo, mis-datos
│   ├── admin/             # solicitudes, nutriologos, solicitudes-cambio, catalogo-global
│   └── perfil/            # datos, seguridad, privacidad
├── components/            # componentes reutilizables
├── lib/api/ · lib/auth/   # cliente de API único y utilidades de sesión
├── types/                 # tipos generados del OpenAPI
└── proxy.ts               # (middleware.ts en Next.js < 16) redirección por rol
```

Convenciones: rutas en español **sin tildes ni ñ**; la lista de un recurso es su `page.tsx` (no una carpeta `lista/`); cada zona de rol tiene su `layout.tsx`.

### Decisiones técnicas clave

1. **Motor de cálculo y reglas clínicas aislados** como lógica pura (sin depender de BD ni del framework), con pruebas automatizadas y casos validados por un nutriólogo.
2. Next.js protege rutas por rol con middleware, pero **el backend siempre valida**; el frontend solo oculta.
3. Identidad siempre desde el token; **nunca confiar en `nutriologo_id` o `paciente_id` enviados por el cliente** para decidir permisos.
4. Tareas pesadas (importación, menús cíclicos, llamadas largas al LLM) en segundo plano con estado consultable.
5. Menús cíclicos: guardar **el patrón del ciclo** (`ciclo_dias`, p. ej. 28), no años expandidos; las fechas se calculan con `fecha_inicio` y módulo del día.

---

## 5. Roles y vistas

```
/ (público): landing, login, registro (nutriólogo | paciente por invitación),
             recuperar-contraseña, pendiente-aprobación

/nutriologo: inicio · pacientes (lista, invitar, [id] → datos, laboratorios, menús, evolución)
             · menus (lista, nuevo, [id]) · alimentos (catálogo, mis alimentos)
             · asistente (chat, propuestas) · archivos (importar/exportar) · configuración

/paciente:   inicio · mis menús · mi nutriólogo (aceptar/revocar) · mis datos

/admin:      solicitudes de alta · nutriólogos (suspender/reactivar)
             · solicitudes de cambio · catálogo global de alimentos

/perfil (común): datos personales · seguridad · privacidad y consentimientos
```

---

## 6. Requisitos funcionales (RF01–RF30)

| ID   | Requisito                                                                                   | Rol                | Fase |
| ---- | ------------------------------------------------------------------------------------------- | ------------------ | ---- |
| RF01 | Pre-registro de nutriólogos, cuenta en estado pendiente de aprobación                       | Nutriólogo         | 1    |
| RF02 | Inicio de sesión de nutriólogos, pacientes y administradores según su rol                   | Todos              | 1    |
| RF03 | Cerrar y renovar la sesión de forma segura                                                  | Todos              | 1    |
| RF04 | El administrador aprueba o rechaza altas de nutriólogos, con motivo en rechazo              | Admin              | 1    |
| RF05 | Impedir que un nutriólogo opere hasta que su alta sea aprobada                              | Sistema            | 1    |
| RF06 | El nutriólogo solicita modificar sus datos de identidad y profesionales                     | Nutriólogo         | 1    |
| RF07 | El administrador autoriza o rechaza solicitudes de modificación                             | Admin              | 1    |
| RF08 | Todo usuario excepto el administrador consulta y modifica sus datos personales de contacto   | Todos, excepto admin | 1    |
| RF09 | Recuperar y cambiar la contraseña                                                           | Todos              | 1    |
| RF10 | El administrador suspende y reactiva cuentas de nutriólogos                                 | Admin              | 1    |
| RF11 | El nutriólogo invita a un paciente para vincularlo                                          | Nutriólogo         | 1    |
| RF12 | El paciente se registra por invitación y acepta o revoca el vínculo                         | Paciente           | 1    |
| RF13 | Registrar consentimientos del paciente y permitir su revocación                             | Paciente / Sistema | 1    |
| RF14 | El nutriólogo registra y consulta datos generales y antropométricos de pacientes vinculados | Nutriólogo         | 1    |
| RF15 | El nutriólogo registra, consulta y corrige resultados de laboratorio                        | Nutriólogo         | 1    |
| RF16 | El paciente registra y modifica su información personal básica                              | Paciente           | 1    |
| RF17 | El nutriólogo consulta el catálogo global de alimentos                                      | Nutriólogo         | 1    |
| RF18 | El nutriólogo crea, consulta, modifica y elimina alimentos propios                          | Nutriólogo         | 1    |
| RF19 | El administrador gestiona el catálogo global                                                | Admin              | 1    |
| RF20 | El nutriólogo crea, modifica y elimina menús (comidas, alimentos, porciones)                | Nutriólogo         | 1    |
| RF21 | Cálculo automático de la composición nutrimental de comidas y menús                         | Sistema            | 1    |
| RF22 | El nutriólogo verifica y ajusta manualmente los cálculos                                    | Nutriólogo         | 1    |
| RF23 | El nutriólogo asigna menús a pacientes vinculados                                           | Nutriólogo         | 1    |
| RF24 | El paciente consulta los menús que le asignó su nutriólogo                                  | Paciente           | 1    |
| RF25 | Bitácora de acceso y modificación de datos clínicos                                         | Sistema            | 1    |
| RF26 | El nutriólogo consulta la evolución de sus pacientes                                        | Nutriólogo         | 2    |
| RF27 | Generar menús y menús cíclicos aplicando reglas y restricciones configurables               | Nutriólogo         | 2    |
| RF28 | Consultas con el agente de IA y confirmación o rechazo de sus propuestas                    | Nutriólogo         | 3    |
| RF29 | Importar cálculos desde xls y csv mediante plantilla definida                               | Nutriólogo         | 3    |
| RF30 | Exportar menús y cálculos en csv, xlsx y pdf                                                | Nutriólogo         | 3    |

---

## 7. Requisitos no funcionales (resumen)

**Seguridad**

- RNF01 Tokens con expiración (acceso corto + renovación); cierre por inactividad.
- RNF02 Contraseñas con Argon2 o bcrypt y complejidad mínima.
- RNF03 Control de acceso por rol en el backend; el nutriólogo solo accede a pacientes con vínculo activo.
- RNF04 HTTPS (TLS 1.2+). RNF05 Cifrado en reposo de datos sensibles y respaldos.
- RNF06 Límite de intentos de login y rate limiting. RNF07 Validación y saneamiento de entradas (SQLi, XSS, archivos maliciosos).
- RNF08 Tokens de invitación y recuperación de un solo uso, aleatorios, con vigencia limitada (se guarda solo el hash).
- RNF09 Secretos en variables de entorno o gestor de secretos, nunca en el código.

**Privacidad y cumplimiento**

- RNF10 Cumplir LFPDPPP: aviso de privacidad, consentimiento expreso para datos sensibles, derechos ARCO.
- RNF11 Bitácora con usuario, acción, recurso y fecha; inalterable por usuarios; retención definida.
- RNF12 Al revocar el vínculo, el nutriólogo pierde acceso de inmediato.
- RNF13 Datos enviados al LLM anonimizados; proveedor sin uso para entrenamiento.
- RNF14 Mostrar que las propuestas y cálculos son apoyo a la decisión.

**Exactitud y confiabilidad**

- RNF15 Diferencia < X % frente a cálculos manuales de referencia. RNF16 Menús asignados conservan sus valores (snapshot).
- RNF17 Impedir valores inválidos (negativos, fuera de rango, unidades incompatibles). RNF18 Operaciones multi-registro atómicas.
- RNF19 Todo contenido de la IA queda como propuesta hasta confirmación.

**Rendimiento y escalabilidad**

- RNF20 Consultas comunes < 2 s (p95). RNF21 Cálculo de menú diario < 1 s.
- RNF22 ≥ 1,000 usuarios concurrentes con escalado horizontal. RNF23 Tareas pesadas en segundo plano. RNF24 Listas paginadas.

**Disponibilidad:** RNF25 99 % mensual · RNF26 respaldo diario con restauración probada · RNF27 endpoint de salud y registro de errores.

**Usabilidad:** RNF28 responsivo · RNF29 crear un menú con cálculo en < X min sin capacitación · RNF30 español y errores claros · RNF31 WCAG 2.1 AA · RNF32 mostrar siempre unidades y fuente del dato.

**Mantenibilidad:** RNF33 módulos por dominio con motor de cálculo aislado · RNF34 pruebas con cobertura mínima X % en cálculo y reglas · RNF35 API versionada (`/api/v1`) y OpenAPI · RNF36 Docker y migraciones · RNF37 compatibilidad con las dos últimas versiones de Chrome, Firefox, Edge y Safari.

**Interoperabilidad:** RNF38 importación .xlsx/.csv con plantilla y errores por fila · RNF39 exportación csv/xlsx/pdf con unidades y valores.

---

## 8. API (FastAPI, prefijo `/api/v1`)

Roles: **N** nutriólogo · **P** paciente · **A** admin · **Pub** público · **Todos** autenticados.

Las rutas de esta sección describen únicamente endpoints implementados. Todas están bajo `/api/v1`.

### Autenticación y cuenta

| Método | Ruta | Rol |
|---|---|---|
| POST | `/auth/registro/nutriologo` | Público; 202 genérico para evitar enumeración |
| POST | `/auth/registro/paciente` | Público, con invitación válida |
| POST | `/auth/login` | Público |
| POST | `/auth/refresh` | Público, con refresh token |
| POST | `/auth/logout` | Público, con refresh token |
| POST | `/auth/recuperar-contrasena` | Público; 202 genérico |
| POST | `/auth/restablecer-contrasena` | Público, token de un solo uso |
| GET | `/auth/me` | Todos |
| PUT | `/auth/me/contrasena` | Todos |

`POST /auth/login` responde con el mismo 401 para correo inexistente,
contraseña incorrecta o cuenta no activa, y 429 con `Retry-After` ante exceso
de intentos. El límite por IP permite 30 intentos en 15 minutos; 5 fallos
consecutivos para la misma combinación de correo e IP bloquean esa combinación
durante 15 minutos. Los buckets HMAC y contadores se guardan en PostgreSQL.

La recuperación responde siempre 202 y el mismo cuerpo; solo las cuentas
activas reciben correo en segundo plano. Los límites configurables por defecto
son 3 solicitudes por correo/hora, 10 solicitudes por IP/hora y 10 canjes por
IP/hora. El token aleatorio de 32 bytes se conserva solo como SHA-256, expira
en 30 minutos por defecto y se invalida al usarlo o emitir otro. Cambiar o
restablecer contraseña revoca refresh tokens, pero los access tokens ya
emitidos siguen vigentes hasta `JWT_ACCESS_MINUTES`; logout revoca únicamente
el refresh token presentado. En despliegues con proxy, Uvicorn debe iniciarse
con `--proxy-headers --forwarded-allow-ips=<IPs/CIDRs confiables>`; nunca usar
`*` salvo que el backend sea inaccesible directamente y el proxy sanee las
cabeceras.

El pre-registro de nutriólogos usa 202 y un cuerpo genérico tanto para correo
nuevo como existente. Por decisión de alcance, el registro de pacientes por
invitación conserva su respuesta 201/409; esa ruta todavía puede revelar si el
correo ya está registrado.

### Nutriólogo

| Método | Ruta | Rol |
|---|---|---|
| GET / PATCH | `/nutriologo/perfil` | N |
| POST | `/nutriologo/solicitudes-cambio` | N |
| GET | `/nutriologo/solicitudes-cambio` | N |
| GET / DELETE | `/nutriologo/solicitudes-cambio/{id}` | N |

### Pacientes y vínculo

| Método | Ruta | Rol |
|---|---|---|
| GET | `/pacientes` | N |
| GET / PATCH / DELETE | `/pacientes/{id}` | N, con vínculo activo |
| GET / PATCH | `/pacientes/me` | P |
| GET | `/pacientes/me/vinculo` | P |
| GET | `/pacientes/me/consentimientos/aviso-vigente` | P |
| GET | `/pacientes/me/consentimientos` | P |
| POST | `/pacientes/me/vinculo/aceptar` | P; exige aceptación expresa del aviso vigente y de datos sensibles |
| POST | `/pacientes/me/consentimientos/{id}/revocar` | P; revoca también el vínculo |
| POST | `/pacientes/me/vinculo/revocar` | P |
| POST / GET | `/invitaciones` | N |
| GET | `/invitaciones/validar/{token}` | Público |
| DELETE | `/invitaciones/{id}` | N |

El registro del paciente se realiza por invitación: `POST /invitaciones` seguido de `POST /auth/registro/paciente`.

### Antropometría, laboratorios y analitos

| Método | Ruta | Rol |
|---|---|---|
| GET / POST | `/pacientes/{id}/antropometria` | N, con vínculo activo |
| PATCH / DELETE | `/pacientes/{id}/antropometria/{reg_id}` | N, con vínculo activo |
| GET / POST | `/pacientes/{id}/laboratorios` | N, con vínculo activo |
| GET / PATCH / DELETE | `/pacientes/{id}/laboratorios/{lab_id}` | N, con vínculo activo |
| GET | `/analitos` | N o A |

### Alimentos

| Método | Ruta | Rol |
|---|---|---|
| GET | `/alimentos?q=&grupo=&alcance=global\|propios&page=&size=` | N o A |
| GET | `/alimentos/grupos` | N o A |
| GET | `/alimentos/{id}` | N o A |
| POST | `/alimentos` | N (propio) o A (global) |
| PATCH / DELETE | `/alimentos/{id}` | Propietario N o A, solo globales |

El paciente no accede al catálogo. La baja de alimentos es lógica (`estado = inactivo`).

### Menús y cálculos

| Método | Ruta | Rol |
|---|---|---|
| GET / POST | `/menus` | N |
| GET / PATCH / DELETE | `/menus/{id}` | N, propietario |
| POST | `/menus/{id}/comidas` | N, propietario |
| PUT / DELETE | `/menus/{id}/comidas/{comida_id}` | N, propietario |
| POST | `/menus/{id}/calcular` | N, propietario |
| PATCH | `/menus/{id}/ajustes` | N, propietario |
| POST | `/menus/{id}/asignar` | N, con vínculo activo |
| GET | `/pacientes/{id}/menus` | N, con vínculo activo |
| GET | `/pacientes/me/menus` | P |
| GET | `/pacientes/me/menus/{asignacion_id}` | P |
| POST | `/calculos/preview` | N |

El paciente consulta el snapshot asignado, incluso después de revocar el vínculo. Las rutas `/pacientes/me/...` se registran antes de las rutas dinámicas `/pacientes/{id}`.

### Administración y sistema

| Método | Ruta | Rol |
|---|---|---|
| GET | `/admin/nutriologos` | A |
| GET / PATCH / DELETE | `/admin/nutriologos/{id}` | A |
| POST | `/admin/nutriologos/{id}/aprobar` | A |
| POST | `/admin/nutriologos/{id}/rechazar` | A |
| POST | `/admin/nutriologos/{id}/suspender` | A |
| POST | `/admin/nutriologos/{id}/reactivar` | A |
| GET | `/admin/solicitudes` | A |
| GET | `/admin/solicitudes-cambio` | A |
| GET | `/admin/solicitudes-cambio/{id}` | A |
| POST | `/admin/solicitudes-cambio/{id}/aprobar` | A |
| POST | `/admin/solicitudes-cambio/{id}/rechazar` | A |
| GET | `/health` | Público |

`GET /health` prueba `SELECT 1` en PostgreSQL y `ping` en MongoDB. Devuelve
200 con el estado de cada base si ambas responden, o 503 e identifica el
componente no disponible sin exponer detalles de conexión.

### Endpoints aún no implementados

No existen todavía endpoints de evolución, reglas, generación automática,
menús cíclicos, asistente, importación o exportación. No documentarlos como
parte del contrato OpenAPI disponible hasta implementarlos.

**Convenciones:** las listas paginadas usan `?page=1&size=20` → `{items,total,page,size}`. Respuestas esperadas: 401 sin sesión, 403 para rol no permitido, 404 para recurso inexistente o ajeno y 422 para validación. Los esquemas no exponen hashes ni campos internos.

**Dependencias reutilizables:** `get_current_user`, `require_role("nutriologo")`, `get_paciente_del_nutriologo` (verifica pertenencia y vínculo `activo`).

**Autorización:** el nutriólogo solo ve pacientes propios con vínculo activo; el paciente solo sus datos y menús; el admin gestiona altas y catálogo global sin acceder a datos clínicos; toda consulta filtra por el usuario del token.

---

## 9. Modelo de datos

### 9.1 MongoDB

| Colección                  | Contenido                                                                                      |
| -------------------------- | ---------------------------------------------------------------------------------------------- |
| `alimentos`                | Catálogo global y alimentos propios (`propietario_id` null = global)                           |
| `conversaciones_asistente` | **Prevista para fase 3; no creada.** Hilos de chat con el agente (TTL con `expira_en`)         |
| `propuestas_asistente`     | **Prevista para fase 3; no creada.** Propuestas y decisión del nutriólogo                     |
| `memoria_asistente`        | **Prevista para fase 3; no creada.** Hechos breves y revisables por nutriólogo                |

La única colección Mongo implementada actualmente es `alimentos`. Las otras colecciones de la tabla son diseño previsto, no existen todavía.

**Colección `alimentos`** — basada en USDA FoodData Central, con datos de alimentos propios; no se copian tablas protegidas del SMAE.

- **Nutrimentos por 100 g de porción comestible** (`base_nutrimental: {cantidad:100, unidad:"g"}`). La porción SMAE es dato aparte; el sistema calcula con regla de tres: `valor_100g × peso_g / 100`.
- **Unidad en el nombre del campo** (`potasio_mg`, `vitamina_a_mcg_rae`); sin conversión de unidades en el motor.
- **`null` = sin dato; `0` = cero real.** El motor **nunca** suma `null` como 0 y advierte cuando un menú incluye alimentos con datos faltantes en nutrimentos críticos (potasio, fósforo, sodio, proteína).
- Borrado lógico con `estado` (`activo|inactivo`).
- Sin `restricciones_clinicas` ni `etiquetas_ia` dentro del alimento: las reglas viven en el motor de reglas.
- `extra`: campo libre para lo heterogéneo (alérgenos, aminoácidos, sellos, ácido fólico sintético, marca).
- La carga glicémica puede quedar `null` cuando no exista dato.

Estructura (campos obligatorios):

```
nombre, nombre_en, grupo_smae, categoria_usda,
fuente {tipo, id_externo, dataset, version}, propietario_id, estado,
porcion {cantidad_sugerida, unidad, peso_bruto_g, peso_neto_g},
base_nutrimental {cantidad:100, unidad:"g"},
macronutrientes {energia_kcal, proteina_g, lipidos_g, hidratos_carbono_g},
lipidos {ag_saturados_g, ag_monoinsaturados_g, ag_poliinsaturados_g, colesterol_mg},
vitaminas {vitamina_a_mcg_rae, vitamina_b1_mg, b2_mg, b3_mg, b5_mg, b6_mg, folato_b9_mcg,
           vitamina_b12_mcg, vitamina_c_mg, vitamina_d_mcg, vitamina_e_mg, vitamina_k_mcg},
minerales {calcio_mg, hierro_mg, potasio_mg, sodio_mg, fosforo_mg, selenio_mcg, zinc_mg},
otros {agua_g, azucar_g, fibra_g, alcohol_g},
indices {carga_glicemica},
extra {}, auditoria {creado_en, creado_por, actualizado_en, version}
```

Decisiones de depuración: potasio y sodio sin duplicar; ácido ascórbico = vitamina C; etanol = `alcohol_g`; ácido fólico y B9 fusionados en `folato_b9_mcg`; azúcar y alcohol en `otros`.

Validación: JSON Schema en Mongo (`validationLevel: strict`) **y** Pydantic en FastAPI. `minerales` exige siempre `sodio_mg`, `potasio_mg`, `fosforo_mg` (pueden ser null). Índices: texto en `nombre`/`nombre_en`; `{propietario_id, estado, grupo_smae}`; único parcial en `{fuente.tipo, fuente.id_externo}`.

**Equivalencias USDA (`nutrient.number`, verificar contra la lista oficial antes de importar):**
energía 208 · proteína 203 · lípidos 204 · HC 205 · AG sat/mono/poli 606/645/646 · colesterol 601 · vit. A (RAE) 320 · B1 404 · B2 405 · B3 406 · B5 410 · B6 415 · folato 417 · B12 418 · C 401 · D 328 · E 323 · K 430 · calcio 301 · hierro 303 · fósforo 305 · potasio 306 · sodio 307 · zinc 309 · selenio 317 · agua 255 · azúcar 269 · fibra 291 · alcohol 221.

**Privacidad en Mongo:** guardar solo `paciente_ref` (UUID), nunca datos identificables. Los datos clínicos se traen de PostgreSQL al armar el prompt y se anonimizan antes de enviarse al modelo.

### 9.2 PostgreSQL

| Grupo                    | Tablas                                                                               |
| ------------------------ | ------------------------------------------------------------------------------------ |
| Identidad y autenticación | `usuarios`, `nutriologos`, `pacientes`, `refresh_tokens`, `limites_autenticacion`, `tokens_recuperacion` |
| Aprobación               | `solicitudes_cambio`                                                                 |
| Vinculación              | `invitaciones`                                                                       |
| Privacidad               | `consentimientos`                                                                    |
| Clínico                  | `antropometria`, `analitos`, `laboratorios`, `resultados_laboratorio`                |
| Menús                    | `menus`, `asignaciones_menu`                                                         |
| Transversal              | `bitacora` (append-only)                                                             |

Estas son las tablas presentes en las migraciones implementadas (`0001_identidad` a `0008_tokens_recuperacion`). No están creadas las tablas `reglas` ni `importaciones`.

Enums implementados: `rol_usuario`, `estado_usuario` (`activo|suspendido|pendiente|rechazado`), `estado_vinculo` (`sin_vincular|pendiente|activo|revocado`), `estado_invitacion`, `estado_solicitud`, `tipo_menu` (`diario|semanal`) y `estado_menu` (`borrador|calculado|archivado`).

Puntos clave:

- `usuarios`: correo único, hash de contraseña, rol, estado. `nutriologos` y `pacientes` son perfiles 1:1 con `usuarios`.
- `pacientes.nutriologo_id` garantiza un solo nutriólogo; CHECK: vínculo `activo|pendiente` exige nutriólogo. Toda consulta del nutriólogo exige vínculo `activo`.
- `invitaciones`, `refresh_tokens` y `tokens_recuperacion` guardan **hash** de
  los tokens, no los tokens. La migración `0008_tokens_recuperacion` agrega
  expiración, uso e invalidación de enlaces de recuperación.
- `limites_autenticacion` almacena contadores temporales identificados por HMAC (no conserva correo ni IP en claro); PostgreSQL permite compartirlos entre instancias.
- La migración `0006_bitacora_inmutable` revoca a `PUBLIC` los permisos `UPDATE`, `DELETE` y `TRUNCATE`, y agrega triggers que rechazan esas operaciones incluso cuando la aplicación conecta como propietaria de las tablas. La aplicación puede seguir insertando y consultando eventos. Solo un administrador privilegiado de la base puede retirar estos controles.
- Refresh tokens expirados o revocados se purgan en lotes acotados mediante `uv run python -m nutrismart_back.scripts.limpiar_refresh_tokens`; programar su ejecución diaria en el scheduler de despliegue. Los tokens vigentes se conservan.
- `consentimientos` conserva cada aceptación expresa del aviso de privacidad y del tratamiento de datos sensibles: usuario y paciente, versión, texto íntegro, SHA-256, fecha, IP y fecha de revocación. La revocación es una marca temporal que conserva la evidencia histórica.
- La migración `0004_consentimientos` pone en estado `pendiente` los vínculos que estaban activos antes de tener evidencia; el paciente debe volver a aceptar para reactivar el acceso clínico.
- `laboratorios` normalizados mediante la tabla hija `resultados_laboratorio`, relacionada con `analitos` (clave, unidad y rangos).
- `menus.estructura` (JSONB): días → comidas → platillos → ingredientes, con `alimento_id` (apunta a Mongo) y `nutrimentos_snapshot` (solo los nutrimentos usados). `menus.totales` guarda el cálculo; `ajustes_manuales` registra quién, qué y por qué.
- `asignaciones_menu.snapshot` congela estructura y totales al asignar (RNF16).
- `estado_menu` no incluye `asignado`: la asignación se representa mediante `asignaciones_menu`.

### 9.3 Consistencia entre bases

| Situación                         | Acción                                                                                      |
| --------------------------------- | ------------------------------------------------------------------------------------------- |
| Crear menú con alimentos de Mongo | Validar que cada `alimento_id` exista y esté activo; luego escribir en Postgres             |
| Alimento eliminado                | Borrado lógico; los snapshots mantienen intactos los menús                                  |
| Aceptar propuesta del asistente (fase 3, futuro) | 1) Crear menú en Postgres. 2) Marcar propuesta `aceptada` en Mongo (idempotente) |
| Aislamiento por nutriólogo        | Repositorio común que siempre añade el filtro de `propietario_id`/`nutriologo_id` del token |
| Baja de cuenta (ARCO; pendiente de definir/implementar) | Rutina futura que borra o anonimiza datos en ambas bases, incluidas conversaciones y memoria |

---

## 10. Fuentes de datos y licencias

- **USDA FoodData Central:** dominio público; fuente principal de valores nutrimentales. Cargar un **subconjunto** de alimentos de consumo habitual en México, no el dataset completo.
- **SMAE** (Pérez-Lizaur et al., Fomento de Nutrición y Salud A.C.): obra con derechos de autor, **no hay versión abierta**. **No copiar sus tablas** sin autorización escrita. Alternativas: solicitar licencia a la editorial; usar su metodología (cada grupo se define por un aporte de referencia por equivalente) para **calcular pesos de equivalente propios** a partir de USDA:
  `gramos_por_equivalente = (HC_objetivo_del_grupo / HC_por_100g_del_alimento) × 100`;
  capturar medidas caseras y pesos bruto/neto con el nutriólogo asesor. Validar los valores de referencia de cada grupo con el libro y con el asesor.
- Otras fuentes a verificar (licencia sin confirmar): tablas del INCMNSZ, LATINFOODS/INFOODS (FAO), Open Food Facts (ODbL, requiere atribución).
- Registrar la fuente de cada dato en el campo `fuente` y atribuir a USDA y al SMAE como referencia.

---

## 11. Agentes del proyecto

Cada agente trabaja dentro de su carpeta y alcance. Si una tarea cruza fronteras (p. ej. cambiar un contrato de API), coordina con el agente dueño del otro lado y actualiza este documento.

### 11.1 Agente Coordinador / Arquitecto

- **Alcance:** decisiones de arquitectura, contratos entre módulos, mantenimiento de este `AGENTS.md`, priorización por fases.
- **Reglas:** no introducir tecnologías nuevas sin justificar; respetar la regla de persistencia políglota; registrar decisiones nuevas en la sección 13.

### 11.2 Agente Backend (FastAPI)

- **Alcance:** `nutrismart-back/src/nutrismart_back/` salvo `domain/calculo/` y el asistente. Routers (`api/`), `services/`, `repositories/`, `models/`, `schemas/`, `core/`, autenticación y dependencias de autorización. Definición detallada en `.claude/agents/backend-agent.md`.
- **Debe:** seguir la estructura router → service → repository; paginar listas; versionar bajo `/api/v1`; filtrar siempre por identidad del token; escribir en bitácora toda operación sobre datos clínicos.
- **No debe:** poner lógica de negocio en routers; aceptar IDs de propietario desde el cliente para autorizar.

### 11.3 Agente Frontend (Next.js)

- **Alcance:** `nutrismart-front/`. Vistas por rol, formularios, manejo de sesión, protección de rutas. Definición detallada en `.claude/agents/frontend-agent.md`.
- **Debe:** consumir la API de FastAPI; UI en español, responsiva, accesible (WCAG 2.1 AA); mostrar unidades y fuente de los datos nutrimentales; mostrar el aviso de apoyo a la decisión.
- **No debe:** replicar lógica de negocio ni cálculos; confiar en el ocultamiento de rutas como mecanismo de seguridad.

### 11.4 Agente de Datos (PostgreSQL + MongoDB)

- **Alcance:** esquemas, migraciones (Alembic), índices, validaciones JSON Schema, scripts de seed, respaldos.
- **Debe:** respetar el modelo de la sección 9; usar `null` vs `0` con el significado definido; aplicar borrado lógico en alimentos; mantener la bitácora solo en PostgreSQL.

### 11.5 Agente de Cálculo Nutrimental y Reglas Clínicas

- **Alcance:** `src/nutrismart_back/domain/calculo/` (motor de cálculo y reglas). Lógica **pura**, sin dependencias de BD ni framework.
- **Debe:** calcular por regla de tres desde valores por 100 g; propagar `null` como "sin dato" y emitir advertencias en nutrimentos críticos; congelar snapshots; ser determinista y reproducible; tener pruebas con casos de referencia validados por un nutriólogo (RNF15, RNF34).
- **No debe:** inventar valores faltantes ni redondear de forma que altere resultados clínicos.

### 11.6 Agente de Importación de Alimentos (USDA / SMAE)

- **Alcance:** scripts de ETL que filtran USDA, mapean `nutrient.number` al esquema de `alimentos`, calculan pesos por equivalente y cargan en Mongo.
- **Debe:** respetar licencias (sección 10); no copiar tablas del SMAE; evitar duplicados con el índice único de `fuente`; dejar trazabilidad en `fuente`.

### 11.7 Agente de Asistente de IA (fase 3)

- **Alcance:** servicios y repositorios del asistente en el backend (`services/asistente.py`, `repositories/asistente.py`). Construcción de contexto, llamadas al LLM, memoria, propuestas.
- **Debe:** anonimizar todo dato de paciente antes de enviarlo al modelo; guardar solo `paciente_ref`; generar **propuestas**, nunca aplicar cambios; registrar la decisión y justificación del nutriólogo; permitir al nutriólogo ver, editar y borrar su memoria; filtrar siempre por `nutriologo_id`.
- **No debe:** entrenar con datos de pacientes, ni afirmar valores nutrimentales que no provengan del catálogo; los datos nutrimentales se obtienen siempre del motor de cálculo.

### 11.8 Agente de Seguridad y Privacidad

- **Alcance:** revisión transversal de autenticación, autorización, cifrado, secretos, rate limiting, bitácora, consentimientos, cumplimiento LFPDPPP.
- **Debe:** revisar que ningún endpoint omita validación de rol y vínculo; verificar aislamiento entre nutriólogos con pruebas; vigilar que no se filtren datos identificables a Mongo ni al LLM.

### 11.9 Agente de Pruebas (QA)

- **Alcance:** pruebas unitarias, de integración y de aislamiento por rol; pruebas del motor de cálculo con casos de referencia; pruebas de usabilidad.
- **Debe:** cubrir como mínimo autenticación, autorización por rol y vínculo, cálculo nutrimental, manejo de `null`, snapshots y consistencia entre bases.

### 11.10 Agente DevOps

- **Alcance:** Docker, `docker-compose.yml`, variables de entorno, CI, despliegue, respaldos y monitoreo (`/health`).
- **Debe:** servicio backend sin estado; secretos fuera del repositorio; respaldos diarios de ambas bases con restauración probada.

### 11.11 Agente de Documentación

- **Alcance:** `README.md`, OpenAPI, diagramas (arquitectura, entidad-relación), documento de propuesta y requisitos.
- **Debe:** mantener la correspondencia RF/RNF ↔ endpoints ↔ vistas.

---

## 12. Reglas generales para todos los agentes

**Seguridad y datos de salud**

1. Los datos clínicos son **datos personales sensibles** (LFPDPPP). Trátalos con el mínimo acceso necesario.
2. Nunca registres datos de pacientes en logs, mensajes de error ni en prompts sin anonimizar.
3. Nunca pongas secretos en el código ni en el repositorio.
4. El backend es quien protege; el frontend solo oculta.
5. Responde 404 (no 403) cuando un recurso no pertenece al usuario, para no revelar su existencia.

**Datos y cálculo**

6. `null` ≠ `0`. Nunca sumes un dato faltante como cero.
7. Los menús asignados conservan snapshot; cambiar un alimento no altera lo ya entregado.
8. Nada generado por IA se aplica sin confirmación explícita del nutriólogo.
9. Toda referencia entre bases se valida en el servicio.

**Calidad**

10. Cada función nueva debe mapearse a un RF/RNF; si no existe, propónlo antes de implementarlo.
11. Código y comentarios técnicos en inglés o español de forma consistente por módulo; **textos de interfaz y mensajes al usuario en español**.
12. Pruebas obligatorias para el motor de cálculo y las reglas clínicas.
13. No añadir dependencias sin justificarlas; priorizar el stack definido.
14. Ante ambigüedad clínica, **no asumas**: pregunta al usuario o marca la decisión como pendiente.

---

## 13. Decisiones y puntos abiertos

**Decisiones registradas**

- Arquitectura: monolito en capas (api → services → repositories) con un archivo por dominio en cada capa; motor de cálculo aislado en `domain/calculo/`; no MVC puro ni microservicios.
- Dos proyectos separados (`nutrismart-back` y `nutrismart-front`) unidos por el contrato OpenAPI; si se prefiere un monorepo, colocarlos bajo una raíz común.
- Persistencia híbrida: PostgreSQL (fuente de verdad) + MongoDB (catálogo de alimentos y memoria del asistente). Los menús asignados a pacientes **no** van en Mongo.
- Catálogo basado en USDA, valores por 100 g, con campos de porción SMAE.
- La carga glicémica puede ser `null`.
- Clínico (iteración Tajada A): los resultados de laboratorio van en tabla hija `resultados_laboratorio` (normalizados sobre catálogo `analitos`); antropometría y laboratorios son rutas anidadas bajo `/pacientes/{id}/...` (no existe `/laboratorios/{id}` suelto); el IMC nunca se guarda, se calcula con función pura de `domain/calculo/antropometria.py`; antropometría, laboratorios y sus registros se eliminan con baja lógica (`eliminado_en`); valores fuera del rango *plausible* → 422, fuera del rango de *referencia* → se guardan marcados; no se convierten unidades (mismatch → 422). `ref_min`/`ref_max` del seed quedan en `null` pendientes de validación por el nutriólogo asesor. Pruebas de integración contra PostgreSQL y MongoDB reales vía `docker-compose.yml` (raíz) con `TEST_POSTGRES_URL`/`TEST_MONGO_URL`; los modelos de identidad y clínicos usan `eager_defaults=True`, verificado con PostgreSQL real.
- Catálogo de alimentos (Tajada B): MongoDB valida la colección `alimentos` con JSON Schema estricto; el ID de propietario procede del usuario autenticado y `null` identifica los registros globales. La eliminación lógica cambia `estado` a `inactivo`. El ETL procesa únicamente archivos USDA locales y deja inactivos los alimentos sin porción y grupo SMAE completos; no descarga datos ni copia tablas del SMAE.
- Menús (Tajada C): PostgreSQL guarda los menús y asignaciones; estados `borrador|calculado|archivado` (no existe estado `asignado`). Cada cambio de estructura requiere versión vigente e invalida el cálculo. La suma conserva `null` como dato faltante; los snapshots de asignación son independientes del catálogo y conservan sus ajustes. El paciente sigue consultando asignaciones existentes tras revocar el vínculo, mientras el nutriólogo pierde acceso.
- Consentimientos (RF13): la aceptación del vínculo registra en PostgreSQL el texto exacto y la versión del aviso presentado, su hash SHA-256, las dos afirmaciones expresas (aviso y datos sensibles), fecha e IP. La aceptación y activación del vínculo son atómicas; revocar el consentimiento revoca el vínculo y el acceso clínico del nutriólogo. El paciente conserva acceso a menús ya asignados.
- Política de consentimiento: no se inventa el aviso legal. La API solo opera con `AVISO_PRIVACIDAD_VERSION` y `AVISO_PRIVACIDAD_TEXTO` configurados; si faltan en desarrollo/pruebas responde 503 y no activa vínculos. En producción, el lifespan impide arrancar sin ambos valores. El texto y la versión definitivos requieren validación legal.
- MongoDB de alimentos: el lifespan asegura idempotentemente la colección, su validador y sus índices antes de aceptar tráfico. En desarrollo, `docker compose up -d` también ejecuta `mongo-init`, que prepara esos objetos desde una base vacía. En producción, el arranque rechaza `AVISO_PRIVACIDAD_DEMO=true` o texto con `SIN VALOR LEGAL`, sin distinguir mayúsculas.
- Política de edad: no se habilita el flujo para menores de 18 años ni consentimiento por tutor. Para aceptar se exige fecha de nacimiento válida; ausencia → 422, menor → 403. La fecha se puede completar antes en el perfil del paciente.
- Rate limiting de login (RNF06): PostgreSQL comparte los contadores entre instancias; se limita a 30 intentos por IP cada 15 minutos y se bloquea por 15 minutos la combinación correo+IP tras 5 fallos. Las claves se almacenan como HMAC, sin guardar correo ni dirección IP en esa tabla. La IP proviene de `request.client.host`; no se confía en `X-Forwarded-For` desde la aplicación.
- Bootstrap de primer administrador: `uv run python -m nutrismart_back.scripts.crear_admin_inicial`, después de migrar la base y configurar temporalmente `BOOTSTRAP_ADMIN_EMAIL` y `BOOTSTRAP_ADMIN_PASSWORD`. El comando solo crea la cuenta si no existe ningún admin y usa un advisory lock transaccional para impedir dos inicializaciones concurrentes.
- Configuración de arranque: el lifespan valida esquemas/hosts de PostgreSQL y MongoDB, nombre de Mongo, límites positivos, JWT de al menos 32 bytes, rechazo del secreto de ejemplo en producción y configuración conjunta de las dos variables del aviso. Una configuración inválida detiene el arranque.
- Bitácora append-only: privilegios revocados y triggers bloquean `UPDATE`, `DELETE` y `TRUNCATE`; escrituras `INSERT` siguen disponibles. La restricción de triggers no protege contra un administrador de PostgreSQL con privilegios para quitarlos.
- Limpieza de refresh tokens: proceso CLI idempotente por lotes de hasta 1000, elimina tokens expirados y revocados; debe ejecutarse periódicamente (recomendado: diario).
- Alineación de esquema (migración `0007_alineacion_indices_clinicos`): elimina una constraint única duplicada del catálogo de analitos y declara en metadata los índices clínicos con orden descendente. `alembic check` no detecta deriva después de aplicarla.
- API/OpenAPI: `nutrismart-back/openapi.json` es la exportación verificada; `nutrismart-back/tests/test_matriz_autorizacion.py` exige una política explícita para cada operación y falla ante rutas/métodos nuevos sin documentar.
- Herramientas de calidad: Ruff, mypy, pytest-cov, Bandit y pip-audit son dependencias de desarrollo. El valor JWT de ejemplo rechazado en producción tiene `# nosec B105` con justificación; los identificadores de tablas usados en consultas de respaldo tienen supresiones B608 justificadas.
- CI: `.github/workflows/backend-ci.yml` inicia PostgreSQL 16 y MongoDB 7, instala dependencias bloqueadas, ejecuta gitleaks, Ruff, Bandit, mypy, pytest con cobertura, cobertura de cálculo, `compileall`, build Docker y `pip-audit`. La cobertura observada es `83.98%` con el piso de CI en 80% global; `domain/calculo/` conserva el piso de 90% (observado `96.97%`). `pyproject.toml` configura `coverage` con `concurrency = ["greenlet"]`; sin ello, SQLAlchemy async subestima las líneas ejecutadas después de un `await`.
- RF08: por decisión del usuario, el rol admin no requiere perfil propio de contacto en esta Fase 1; sus endpoints administrativos siguen protegidos por autenticación y rol.
- RF09: recuperación y restablecimiento implementados. Los tokens de recuperación son aleatorios, de un solo uso, SHA-256 en PostgreSQL y expiran; las sesiones refresh se revocan al restablecer. SMTP es obligatorio en producción; el remitente de consola solo se permite fuera de producción.
- Respaldo: `nutrismart-back/src/nutrismart_back/scripts/respaldar_y_verificar.py` genera `pg_dump` y `mongodump`, restaura en destinos vacíos y compara conteos y hasta cinco muestras por tabla/colección. Requiere `BACKUP_DIR`, `RESTORE_POSTGRES_URL`, `RESTORE_MONGO_URL` y `RESTORE_MONGO_DB`; no elimina bases. La operación y sus precauciones están en el `README.md` raíz.
- Las rutas de confianza de proxy se configuran en Uvicorn mediante `FORWARDED_ALLOW_IPS` y `--proxy-headers`; sin una lista de proxies controlada el servicio debe usar la IP de conexión y no confiar en `X-Forwarded-For`.
- Documentación de agente: `agents.md` es la fuente de verdad; `nutrismart-back/AGENTS.md` contiene instrucciones operativas y remite a este archivo. `.claude/agents/backend-agent.md` se actualizó con las rutas reales (`/auth/me`, `/nutriologo/perfil`, `/pacientes/me/...`, admin, catálogo, menús, cálculo, invitaciones y salud).
- Frontend, Fase 0 (03-11-2026): se aprueba la dirección de diseño "Etiqueta y báscula". Tokens en variables CSS y Tailwind v4, tipografías Archivo y Atkinson Hyperlegible con `next/font`, sin modo oscuro en la Fase 1 y sin dependencias nuevas para los componentes (diálogo nativo, pestañas y toasts propios). La página `/dev/estilos` no se publica en producción. Detalle en `nutrismart-front/docs/diseno.md` y bitácora en `nutrismart-front/docs/historial-frontend.md`.
- Frontend, base de Fase 1 (03-11-2026): tipos generados desde `nutrismart-back/openapi.json`; cliente único de API y errores normalizados (401/403/404/429/503). La sesión vive en cookies `httpOnly` emitidas por Route Handlers de Next.js (`ns_access`, `ns_refresh`) y el navegador usa un BFF `/api/gateway` que reenvía el bearer, refresca una vez ante 401 y bloquea login/refresh/logout. `proxy.ts` solo redirige por sesión/rol; los layouts validan `/auth/me` y el estado de la cuenta. El login, la barra de sesión, los límites de error/carga y Playwright + axe quedaron implementados; el sembrado demo solo crea nutriólogos porque pacientes y consentimientos requieren el aviso de privacidad aprobado. Detalle en `nutrismart-front/docs/diseno.md` y `nutrismart-front/docs/historial-frontend.md`.

- Frontend, cierre previo a Fase 2 (04-11-2026): el BFF envía al backend una sola IP de cliente tomada de `X-Forwarded-For`/`X-Real-IP` y el backend solo la acepta desde el BFF (`FORWARDED_ALLOW_IPS`); login y recuperación tienen pruebas con dos IPs. El gateway usa allowlist de rutas y métodos, límite de cuerpo de 1 MiB configurable, cabeceras de seguridad y conserva la query string. En producción las cookies pasan a `__Host-ns_access` y `__Host-ns_refresh`. CSP se activa en `Report-Only`; `/login` usa `Suspense` en vez de `instant = false`. El seed de desarrollo crea tres pacientes ficticios con consentimiento, antropometría y laboratorios plausibles usando un aviso FICTICIO marcado "SIN VALOR LEGAL"; producción sigue exigiendo el aviso aprobado. Propuesta de formularios/combobox en `nutrismart-front/docs/propuesta-formularios.md`.

**Verificación final del backend (29-10-2026)**

- PostgreSQL 16 y MongoDB 7 reales estuvieron saludables. La suite completa dio `139 passed`; cobertura global observada `83.98%`, `domain/calculo/` `96.97%` y `calcular_imc` `100%`.
- Las migraciones completaron `upgrade head → downgrade base → upgrade head` en bases efímeras, incluida una actualización con vínculos existentes; `alembic check` terminó sin deriva.
- La matriz comprueba las 74 operaciones de 53 rutas del OpenAPI. El archivo exportado `nutrismart-back/openapi.json` coincide con `app.openapi()`.
- La regresión de cálculo comprueba un único `$in` contra MongoDB real; RNF21 midió `0.038763 s` para el menú 7×6×5 en la corrida final, por debajo de 1 s.
- B1: `tests/test_proxy_headers.py` verifica que solo un proxy confiable use `X-Forwarded-For`, que un origen no confiable se ignore y que el contador por IP se comparta en PostgreSQL.
- B2: `tests/test_crud_identidad.py` y `tests/test_security.py` cubren JWT inválido/expirado/`alg=none`, rotación y replay de refresh, y autorización por rol/estado.
- B4: `tests/test_rate_limiting.py`, `tests/test_recuperacion_contrasena.py` y `tests/test_security.py` cubren Argon2, hashes de tokens, límites de login/recuperación y canje único.
- B5: `tests/test_higiene_http.py` cubre límite de cuerpo (413), CORS restringido, error 500 sin traza y ausencia de datos sensibles en logs; el contrato OpenAPI se valida en `tests/test_openapi_contrato.py`.
- B6: `tests/test_alimentos.py` cubre operadores MongoDB rechazados, consulta tratada como texto, `null` distinto de `0`, valores negativos, unicidad y aislamiento por propietario.
- B7: `nutrismart-back/tests/domain/casos_referencia.md` contiene 10 casos aritméticos sintéticos pendientes de firma clínica; `tests/domain/test_motor_propiedades.py` cubre orden, determinismo y propagación de `null`; RNF21 se mide en `tests/test_menus.py`.
- B8 (rendimiento): `nutrismart-back/src/nutrismart_back/scripts/benchmark_rendimiento.py` crea bases efímeras, aplica migraciones, siembra los volúmenes y ejecuta `EXPLAIN` + carga contra Uvicorn; `--keep` conserva las bases. Con 1,000 pacientes, 10,000 alimentos y 50,000 resultados, `EXPLAIN` usó `ix_nutriologos_usuario_id` + `ix_pacientes_nutriologo_id` (lista de pacientes), `ix_laboratorios_paciente_fecha` (historial y filtro por analito) e `ix_analitos_clave` + `ix_resultados_analito_laboratorio`; MongoDB usó `ix_alimentos_texto`. Con 100 solicitudes y concurrencia 10: login p50 676.0 ms / p95 825.6 ms; lista de pacientes 77.1 / 102.6 ms; búsqueda de alimentos 50.9 / 91.9 ms; cálculo preview 36.1 / 70.7 ms. Todos por debajo de los umbrales B8 (2,000 ms listados/búsqueda/login y 1,000 ms cálculo). El comando está documentado en el `README.md` raíz.
- Ruff, mypy, Bandit (sin hallazgos), `compileall`, Docker Compose y `pip-audit --skip-editable` pasan; la auditoría no encontró vulnerabilidades conocidas y omite el paquete local editable.
- La imagen Docker se construyó y arrancó como `nutrismart:nutrismart`; `/api/v1/health` devolvió 200 con PostgreSQL y MongoDB reales. Con MongoDB detenido respondió 503 y `mongo: no_disponible`; con PostgreSQL detenido respondió 503 y `postgres: no_disponible`; al restaurar ambas volvió a 200. Se corrigió `api/health.py` para tratar `OSError`/`ConnectionRefusedError` además de `SQLAlchemyError`, con regresión parametrizada en `tests/test_health.py`. La imagen no incluye `.env` y la búsqueda en `docker history` no mostró claves SMTP/JWT.
- `gitleaks` (imagen oficial, escaneo local sin historial Git) no encontró secretos.
- El respaldo y restauración se ejecutaron sobre bases aisladas: comparación correcta de una fila PostgreSQL y un documento MongoDB sintéticos (con `null` y `0` distintos).

**Pendientes de producto, operación y validación**

- Validar los rangos de referencia de analitos con el nutriólogo asesor; los valores `ref_min`/`ref_max` sembrados siguen en `null`.
- Aprobar legalmente el texto vigente del aviso y configurar `AVISO_PRIVACIDAD_VERSION` y `AVISO_PRIVACIDAD_TEXTO`; sin ambas, la aplicación de producción no arranca.
- Definir el flujo legal y funcional para menores de edad/tutores; mientras tanto, menores de 18 no pueden activar un vínculo.
- El registro de pacientes por invitación conserva una respuesta 409 para correo ya registrado. Por decisión del usuario (29-10-2026) queda **pendiente de diseño**: no se cambia el contrato hasta definir el flujo de invitación; eliminar la señal requiere respuesta genérica y ajustar pruebas/OpenAPI.
- Validar y firmar los casos aritméticos de `nutrismart-back/tests/domain/casos_referencia.md`, pendientes de revisión clínica.
- Cobertura global ya ≥80%. Módulos por debajo de 85% en la última corrida: `core/deps.py` (73%), `db/postgres.py` (75%), `repositories/analitos.py` (74%), `repositories/base.py` (77%), `scripts/benchmark_rendimiento.py` (0%), `scripts/crear_coleccion_alimentos.py` (84%), `scripts/importar_usda.py` (63%), `scripts/limpiar_refresh_tokens.py` (69%), `scripts/respaldar_y_verificar.py` (33%), `scripts/seed_analitos.py` (0%), `services/email.py` (81%) y `services/pacientes.py` (78%). Plan: ampliar pruebas de integración de repositorios y de rutas de error de dependencias, y añadir pruebas de CLI/ETL para semillas, importación, limpieza y respaldo; no usar exclusiones de cobertura.
- Confirmar migraciones anteriores a `0007` contra un historial Git confiable; ambos repositorios locales no tienen commits y `origin` no expone referencias, por lo que `git diff` no permite probar si cambiaron respecto de una versión desplegada.
- No marcar el backend como cerrado hasta completar los pendientes técnicos y humanos; RF09 está implementado, pero quedan tareas operativas y de cobertura.
RF09 se considera implementado técnicamente, pero el cierre completo del
backend queda condicionado a resolver los pendientes operativos y humanos.

---

## 14. Glosario

- **SMAE:** Sistema Mexicano de Alimentos Equivalentes.
- **USDA FoodData Central:** base pública de composición de alimentos del Departamento de Agricultura de EE. UU.
- **ERC:** enfermedad renal crónica.
- **Equivalente:** porción de un alimento que aporta una cantidad de referencia de energía y nutrimentos definida por su grupo.
- **Snapshot:** copia congelada de valores nutrimentales usada para que un menú no cambie al modificarse el catálogo.
- **ARCO:** derechos de acceso, rectificación, cancelación y oposición (LFPDPPP).
- **RAG:** recuperación aumentada por búsqueda, técnica para dar contexto al LLM.
