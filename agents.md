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
| **3**       | Asistente de IA, importación xlsx/csv, exportación csv/xlsx/pdf                                                                                                                                                                                                                                              |

Estado: RF26 (evolución con gráficas), RF27 (restricciones configurables, evaluación, generación automática de menús diarios y menús cíclicos), RF28 (asistente de IA con propuestas supervisadas, memoria y anonimización), RF29 (importación XLSX/CSV con plantilla, validación por fila y procesamiento en segundo plano con Redis/ARQ) y RF30 (exportación CSV/XLSX/PDF, adelantada a la Fase 2 para imprimir el plan del paciente) están implementados. Fuera de la Fase 1: baja de cuenta (ARCO).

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
5. Menús cíclicos: guardar **el patrón del ciclo** (`ciclo_dias`, p. ej. 28), no años expandidos; la fecha de referencia del menú ancla el patrón y el día actual del paciente se calcula desde la fecha de inicio de la asignación con módulo del ciclo.

---

## 5. Roles y vistas

```
/ (público): landing, login, registro (nutriólogo | paciente por invitación),
             recuperar-contraseña, pendiente-aprobación

/nutriologo: inicio · pacientes (lista, invitar, [id] → datos, laboratorios, menús, evolución)
             · menus (lista, nuevo, generar, [id]) · alimentos (catálogo, mis alimentos)
             · asistente (chat, propuestas, memoria) · archivos (importar/exportar) · configuración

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
| RF29 | Importar menús y recalcular desde xlsx y csv mediante plantilla definida                    | Nutriólogo         | 3    |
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
emitidos siguen vigentes hasta `JWT_ACCESS_MINUTES`, con un límite absoluto de
sesión de cuatro horas (`JWT_SESSION_HOURS`); rotar el refresh token no reinicia
ese plazo. Al vencer, el frontend cierra la sesión y redirige al login. Logout
revoca únicamente el refresh token presentado. En despliegues detrás del BFF,
la IP reenviada solo se acepta con `X-BFF-Secret` válido
(`BFF_SHARED_SECRET` o `BFF_SHARED_SECRET_ANTERIOR`); sin ese secreto se ignora
`X-Forwarded-For`/`X-Real-IP`. No se usa `--proxy-headers` ni
`FORWARDED_ALLOW_IPS`.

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
| GET | `/pacientes/{id}/evolucion?desde=&hasta=` | N, con vínculo activo |
| GET / POST | `/pacientes/{id}/restricciones` | N, con vínculo activo |
| PATCH / DELETE | `/pacientes/{id}/restricciones/{restriccion_id}` | N, con vínculo activo |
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
| POST | `/menus/generar` | N, con vínculo activo |
| GET / PATCH / DELETE | `/menus/{id}` | N, propietario |
| POST | `/menus/{id}/comidas` | N, propietario |
| PUT / DELETE | `/menus/{id}/comidas/{comida_id}` | N, propietario |
| POST | `/menus/{id}/calcular` | N, propietario |
| PATCH | `/menus/{id}/ajustes` | N, propietario |
| POST | `/menus/{id}/asignar` | N, con vínculo activo |
| GET | `/menus/{id}/exportar?formato=csv\|xlsx\|pdf` | N, propietario |
| GET | `/pacientes/{id}/menus` | N, con vínculo activo |
| GET | `/pacientes/{id}/menus/{asignacion_id}/exportar?formato=csv\|xlsx\|pdf` | N, con vínculo activo |
| GET | `/pacientes/me/menus` | P |
| GET | `/pacientes/me/menus/{asignacion_id}` | P |
| GET | `/pacientes/me/menus/{asignacion_id}/exportar?formato=csv\|xlsx\|pdf` | P |
| GET / POST | `/comidas` | N |
| GET / PATCH / DELETE | `/comidas/{id}` | N, propietario |
| GET | `/importaciones/plantilla?formato=csv\|xlsx` | N |
| GET / POST | `/importaciones` | N, propietario |
| GET | `/importaciones/{importacion_id}` | N, propietario |
| POST | `/calculos/preview` | N |

Las comidas guardadas son plantillas del nutriólogo (nombre, platillos e ingredientes con porciones) para insertarlas como copia editable en cualquier menú; no son asignaciones ni conservan vínculo con el menú de origen.

Un menú `ciclico` guarda el patrón de días (máximo 28, consecutivos desde 1) y una `fecha_inicio` de referencia. El backend deriva `ciclo_dias` de la estructura; el cliente no lo envía. Al asignarlo, el snapshot conserva `ciclo_dias` y `fecha_inicio_referencia`. La consulta del paciente expone `ciclo_dias` y `dia_ciclo_actual`, calculado desde la fecha de inicio de la asignación. No se expanden años ni se generan ciclos automáticamente.

El paciente consulta el snapshot asignado, incluso después de revocar el vínculo. Las rutas `/pacientes/me/...` se registran antes de las rutas dinámicas `/pacientes/{id}`.

### Asistente de IA

| Método | Ruta | Rol |
|---|---|---|
| GET / POST | `/asistente/conversaciones` | N |
| GET / DELETE | `/asistente/conversaciones/{id}` | N, propietario |
| POST | `/asistente/conversaciones/{id}/mensajes` | N, propietario; 503 si el proveedor está deshabilitado |
| GET | `/asistente/propuestas` | N, propias |
| GET | `/asistente/propuestas/{id}` | N, propietaria |
| POST | `/asistente/propuestas/{id}/aceptar` | N, propietaria; idempotente |
| POST | `/asistente/propuestas/{id}/rechazar` | N, propietaria; idempotente |
| GET / POST | `/asistente/memoria` | N |
| PUT / DELETE | `/asistente/memoria/{id}` | N, propietaria |

El asistente **solo propone**. Aceptar crea un menú `borrador` en PostgreSQL y marca la propuesta como `aceptada`; no asigna ni calcula automáticamente. Rechazar no crea menú. Las conversaciones, propuestas y memoria viven en MongoDB con `paciente_ref` (UUID), nunca con nombre, correo o teléfono. Antes de guardar o enviar contenido al proveedor se sustituyen identificadores por `[paciente]`, `[correo]` y `[teléfono]`. El proveedor es compatible con OpenAI, está deshabilitado por defecto y se configura con `ASISTENTE_LLM_*`; sin proveedor, los mensajes responden 503. La aceptación reclama la propuesta con un estado temporal `procesando` (5 minutos), valida alimentos vigentes, crea el menú con `MenuService` y confirma `aceptada` con `menu_id`; si falla antes, la devuelve a `pendiente`.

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

No existen todavía endpoints de baja de cuenta (ARCO). No documentarlos como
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
| `conversaciones_asistente` | Hilos de chat por nutriólogo y paciente; TTL con `expira_en` (30 días, se refresca al actualizar) |
| `propuestas_asistente`     | Propuestas, evaluación determinista, estado y `menu_id` cuando se aceptan                     |
| `memoria_asistente`        | Hechos breves y revisables por nutriólogo                                                     |

Las cuatro colecciones Mongo están implementadas y el arranque asegura sus índices de forma idempotente. Las tres del asistente usan `_id` UUID como string, filtran por `nutriologo_id` y solo referencian `paciente_ref`; no guardan datos identificables.

**Colección `alimentos`** — basada en USDA FoodData Central, con datos de alimentos propios. Las tablas del SMAE se cargan como fuente independiente solo con autorización escrita. Tras la validación automática del 09-11-2026, 1,726 filas quedaron activas con `extra.validacion_automatica = true` (además de 6 curadas como muestra) y 1,139 siguen en cuarentena (`estado = "inactivo"`) hasta revisión clínica; todas conservan `extra.requiere_revision = true`.

- **Nutrimentos por 100 g de porción comestible** (`base_nutrimental: {cantidad:100, unidad:"g"}`). La porción SMAE es dato aparte; el sistema calcula con regla de tres: `valor_100g × peso_g / 100`.
- **Unidad en el nombre del campo** (`potasio_mg`, `vitamina_a_mcg_rae`); sin conversión de unidades en el motor.
- **`null` = sin dato; `0` = cero real.** El motor **nunca** suma `null` como 0 y advierte cuando un menú incluye alimentos con datos faltantes en nutrimentos críticos (potasio, fósforo, sodio, proteína).
- Borrado lógico con `estado` (`activo|inactivo`).
- Sin `restricciones_clinicas` ni `etiquetas_ia` dentro del alimento: las reglas viven en el motor de reglas.
- `extra`: campo libre para lo heterogéneo (alérgenos, aminoácidos, sellos, ácido fólico sintético, marca).
- La carga glicémica puede quedar `null` cuando no exista dato.
- La BAM 18.1.1 se carga como fuente independiente (`fuente.tipo = "bam"`, `id_externo = codigomex2`) con `scripts/importar_bam.py`. Como no aporta sodio, potasio, fósforo, porción ni grupo SMAE, esos nutrimentos quedan `null`, el grupo queda `null` y se usa una porción por defecto de 100 g; los alimentos quedan activos y el motor advierte los datos críticos faltantes. La vitamina D se convierte de UI a µg (÷40) y el folato usa `folate_dfe`.
- Los ingredientes de USDA FNDDS 2021-2023 se cargan con `scripts/importar_usda_fndds.py` como fuente independiente (`fuente.tipo = "usda_fndds"`, `id_externo = código de ingrediente`) y una selección curada de 261 códigos de consumo habitual en México. Se usa porción por defecto de 100 g, `nombre_en` igual al nombre FNDDS, `grupo_smae`/`categoria_usda` en `null` y `estado = "activo"`. El folato se toma de `Folate, DFE` (435), no de `Folate, total` (417); el ácido fólico, folato natural, folato total, retinol, colina, magnesio, cobre, cafeína y teobromina se conservan en `extra`. FNDDS no publica ácido pantoténico (B5), así que ese campo queda `null`.
- Las tablas del SMAE extraídas por OCR se cargan con `scripts/importar_smae.py` como fuente independiente (`fuente.tipo = "smae"`, `id_externo = "smae-2024-p{page}-f{row}"`) después de que el usuario confirmó la autorización escrita. Los valores de la tabla son por porción sugerida; el importador calcula `valor_100g = valor_porcion × 100 / peso_neto_g` y usa el peso bruto solo si falta el neto. La vitamina A y el ácido fólico se interpretan como mcg (no mg), el índice glicémico queda en `extra` y los valores originales por porción se conservan en `extra.valores_porcion`. Por la pérdida de puntos decimales del OCR, las 2,871 filas se cargan **inactivas** (`extra.requiere_revision = true`) y los nutrimentos fuera del rango plausible se anulan y se registran en `extra.valores_fuera_de_rango`. Para habilitar el catálogo se usa `scripts/validar_smae.py`: valida coherencia energética de Atwater, corrige de forma heurística escalas decimales perdidas, usa el peso bruto cuando el neto es inferior a la mitad y anula nutrimentos opcionales imposibles. Por decisión del usuario se aplicó la corrección de decimales: 1,726 filas quedaron activas con `extra.validacion_automatica = true` y `extra.requiere_revision = true`; 1,139 permanecen inactivas por confianza OCR baja, falta de peso o inconsistencia de macronutrientes. La activación automática **no sustituye la validación clínica**. También existe `scripts/activar_muestra_smae.py` para la muestra curada de 6 filas (`extra.muestra_prueba = true`).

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
energía 208 · proteína 203 · lípidos 204 · HC 205 · AG sat/mono/poli 606/645/646 · colesterol 601 · vit. A (RAE) 320 · B1 404 · B2 405 · B3 406 · B5 410 · B6 415 · folato DFE 435 (total 417 solo como dato adicional) · B12 418 · C 401 · D 328 · E 323 · K 430 · calcio 301 · hierro 303 · fósforo 305 · potasio 306 · sodio 307 · zinc 309 · selenio 317 · agua 255 · azúcar 269 · fibra 291 · alcohol 221.

**Privacidad en Mongo:** guardar solo `paciente_ref` (UUID), nunca datos identificables. Los datos clínicos se traen de PostgreSQL al armar el prompt y se anonimizan antes de enviarse al modelo.

### 9.2 PostgreSQL

| Grupo                    | Tablas                                                                               |
| ------------------------ | ------------------------------------------------------------------------------------ |
| Identidad y autenticación | `usuarios`, `nutriologos`, `pacientes`, `refresh_tokens`, `limites_autenticacion`, `tokens_recuperacion` |
| Aprobación               | `solicitudes_cambio`                                                                 |
| Vinculación              | `invitaciones`                                                                       |
| Privacidad               | `consentimientos`                                                                    |
| Clínico                  | `antropometria`, `analitos`, `laboratorios`, `resultados_laboratorio`, `restricciones_paciente` |
| Menús                    | `menus`, `asignaciones_menu`, `comidas_guardadas`                                     |
| Importación              | `importaciones`                                                                       |
| Transversal              | `bitacora` (append-only)                                                             |

Estas son las tablas presentes en las migraciones implementadas (`0001_identidad` a `0012_importaciones_menus`). No está creada la tabla `reglas`; las restricciones configurables viven en `restricciones_paciente`.

Enums implementados: `rol_usuario`, `estado_usuario` (`activo|suspendido|pendiente|rechazado`), `estado_vinculo` (`sin_vincular|pendiente|activo|revocado`), `estado_invitacion`, `estado_solicitud`, `tipo_menu` (`diario|semanal|ciclico`), `estado_menu` (`borrador|calculado|archivado`) y `estado_importacion` (`pendiente|procesando|completada|con_errores|fallida`).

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
- `comidas_guardadas.platillos` (JSONB) es una plantilla reutilizable del nutriólogo. Al insertarla en un menú se copia con identificadores nuevos y sin snapshots; cambios posteriores a la plantilla no afectan menús existentes.
- `restricciones_paciente` guarda una restricción por `(paciente_id, nutrimento)` con mínimo y máximo opcionales, `estricta` y nota. No contiene presets ni valores clínicos sugeridos. Una restricción estricta bloquea la asignación si el total efectivo incumple o no existe el dato.
- `asignaciones_menu.snapshot` congela estructura y totales al asignar (RNF16); también conserva `evaluacion_restricciones` para dejar evidencia del resultado al momento de asignar.
- `estado_menu` no incluye `asignado`: la asignación se representa mediante `asignaciones_menu`.

### 9.3 Consistencia entre bases

| Situación                         | Acción                                                                                      |
| --------------------------------- | ------------------------------------------------------------------------------------------- |
| Crear menú con alimentos de Mongo | Validar que cada `alimento_id` exista y esté activo; luego escribir en Postgres             |
| Alimento eliminado                | Borrado lógico; los snapshots mantienen intactos los menús                                  |
| Aceptar propuesta del asistente | 1) Reclamar propuesta como `procesando` en Mongo. 2) Validar alimentos y crear menú `borrador` en Postgres. 3) Marcar `aceptada` con `menu_id`; si falla antes del menú, volver a `pendiente` |
| Aislamiento por nutriólogo        | Repositorio común que siempre añade el filtro de `propietario_id`/`nutriologo_id` del token |
| Baja de cuenta (ARCO; pendiente de definir/implementar) | Rutina futura que borra o anonimiza datos en ambas bases, incluidas conversaciones y memoria |

---

## 10. Fuentes de datos y licencias

- **USDA FoodData Central:** dominio público; fuente principal de valores nutrimentales. Cargar un **subconjunto** de alimentos de consumo habitual en México, no el dataset completo.
- **SMAE** (Pérez-Lizaur et al., Fomento de Nutrición y Salud A.C.): obra con derechos de autor, **no hay versión abierta**. El usuario confirmó **autorización escrita** para cargar las tablas extraídas; aun así se mantienen en cuarentena y se atribuye autor/edición en `fuente` y `extra`. Sin autorización escrita no se copian sus tablas. Alternativa sin licencia: usar su metodología (cada grupo se define por un aporte de referencia por equivalente) para **calcular pesos de equivalente propios** a partir de USDA:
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
- **Debe:** respetar licencias (sección 10); cargar tablas del SMAE solo con autorización escrita y mantenerlas en cuarentena hasta validación clínica; evitar duplicados con el índice único de `fuente`; dejar trazabilidad en `fuente` y `extra`.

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
- Catálogo de alimentos (Tajada B): MongoDB valida la colección `alimentos` con JSON Schema estricto; el ID de propietario procede del usuario autenticado y `null` identifica los registros globales. La eliminación lógica cambia `estado` a `inactivo`. El ETL procesa archivos locales de USDA, BAM y SMAE; no descarga datos. Los alimentos sin porción y grupo SMAE completos pueden quedar inactivos, y las tablas SMAE extraídas por OCR se cargan en cuarentena hasta revisión clínica.
- BAM (08-11-2026): `scripts/importar_bam.py` importa xlsx locales de la Base de Alimentos de México. Por decisión del usuario los alimentos se cargan activos con porción por defecto de 100 g, `nombre_en` igual al español y sin grupo SMAE; sodio, potasio y fósforo quedan `null` porque la BAM no los publica. La importación es idempotente por `fuente.tipo + fuente.id_externo` y registra en `extra` hierro hem/no hem, ácido fólico, folato natural, folato DFE y vitamina D en UI.
- USDA FNDDS (08-11-2026): `scripts/importar_usda_fndds.py` importa el xlsx `2021-2023 FNDDS At A Glance - Ingredient Nutrient Values.xlsx` con una selección curada y editable de 261 códigos de ingredientes relevantes para México, en lugar del dataset completo. Se usa `fuente.tipo = "usda_fndds"` e `id_externo` igual al código de ingrediente para no colisionar con los `fdcId` de la importación USDA JSON. Todos los ingredientes de la selección tienen sodio, potasio, fósforo, proteína y energía; el folato se toma de DFE (435) y B5 queda `null` porque FNDDS no lo publica. La importación es idempotente y admite `--dry-run`.
- SMAE (09-11-2026): el usuario confirmó autorización escrita. `scripts/extraer_smae.py` genera el xlsx OCR y `scripts/importar_smae.py` carga 2,871 filas como `fuente.tipo = "smae"` e `id_externo = "smae-2024-p{page}-f{row}"`. Porque el OCR pierde puntos decimales y mezcla columnas, las filas se importan **inactivas** (`extra.requiere_revision = true`); los valores fuera de rango plausible se anulan y se guardan en `extra.valores_fuera_de_rango`. La vitamina A y el ácido fólico se interpretan como mcg, el índice glicémico se guarda en `extra` y los valores originales por porción en `extra.valores_porcion`. La importación es idempotente por `fuente.tipo + fuente.id_externo`. `scripts/validar_smae.py` activó 1,726 filas con validación automática y corrección heurística de decimales (1,139 siguen inactivas), y `scripts/activar_muestra_smae.py` mantiene 6 filas curadas para pruebas; ninguna sustituye la validación clínica.
- Menús (Tajada C): PostgreSQL guarda los menús y asignaciones; estados `borrador|calculado|archivado` (no existe estado `asignado`). Cada cambio de estructura requiere versión vigente e invalida el cálculo. La suma conserva `null` como dato faltante; los snapshots de asignación son independientes del catálogo y conservan sus ajustes. El paciente sigue consultando asignaciones existentes tras revocar el vínculo, mientras el nutriólogo pierde acceso.
- Evolución (RF26, 13-11-2026): `GET /pacientes/{id}/evolucion` entrega series ascendentes de antropometría y de laboratorio agrupadas por analito. Cada punto de laboratorio incluye la marca `fuera_de_referencia`; la respuesta también expone `ref_min`/`ref_max` del catálogo. La UI dibuja las gráficas en SVG del lado del servidor y ofrece una tabla accesible con los mismos datos. No se agregan categorías, metas ni interpretación clínica.
- Restricciones (RF27, 13-11-2026): el nutriólogo configura límites mínimo/máximo por nutrimento y paciente; `estricta=true` bloquea la asignación y `estricta=false` solo advierte. La evaluación usa los totales efectivos (incluidos ajustes manuales); `None` significa “sin dato”, nunca cero, y una restricción estricta sin dato queda como `sin_dato` y bloquea. `POST /menus/{id}/evaluar` permite previsualizar el resultado y la asignación guarda `evaluacion_restricciones` en el snapshot. El sistema no define umbrales ni interpreta metas clínicas.
- Generación automática (RF27, 13-11-2026): `POST /menus/generar` propone un menú diario a partir de los alimentos candidatos elegidos por el nutriólogo y de una energía objetivo; los macros son opcionales, pero si se definen deben completarse los tres. Valida vínculo activo, acceso a los alimentos y que cada candidato tenga datos para la energía, los macros solicitados y las restricciones estrictas del paciente. Prueba varias combinaciones y porciones, descarta los intentos bloqueados por restricciones estrictas y guarda el mejor intento como menú `calculado` (no asignado) con `totales` y `evaluacion_restricciones`. Sin candidato válido responde 409; con datos incompletos, 422. No ajusta metas clínicas ni convierte `None` en cero.
- Filtro por fuente (09-11-2026): `GET /api/v1/alimentos` acepta `fuente=usda|smae|bam`; `usda` abarca `usda` y `usda_fndds`. El catálogo y el buscador de menús (nuevo y constructor) exponen un selector `Todas|USDA|SMAE|BAM`. El catálogo SMAE muestra 1,732 filas activas (1,726 validadas automáticamente más 6 curadas); las 1,139 restantes siguen inactivas. Los menús de prueba se generan con `npm run sembrar:menus` y verifican cálculo y datos faltantes por fuente.
- Catálogo global de administración (RF19, 09-11-2026): `/admin/catalogo-global` lista el catálogo compartido con búsqueda, paginación y el mismo selector de fuente. Incluye alta de alimentos globales manuales, edición de nombre/porción/macronutrientes/minerales críticos y baja lógica. Las filas SMAE validadas automáticamente y la muestra curada se marcan como “requiere revisión clínica”. El admin solo ve alimentos con `propietario_id = null`.
- Consentimientos (RF13): la aceptación del vínculo registra en PostgreSQL el texto exacto y la versión del aviso presentado, su hash SHA-256, las dos afirmaciones expresas (aviso y datos sensibles), fecha e IP. La aceptación y activación del vínculo son atómicas; revocar el consentimiento revoca el vínculo y el acceso clínico del nutriólogo. El paciente conserva acceso a menús ya asignados.
- Política de consentimiento: no se inventa el aviso legal. La API solo opera con `AVISO_PRIVACIDAD_VERSION` y `AVISO_PRIVACIDAD_TEXTO` configurados; si faltan en desarrollo/pruebas responde 503 y no activa vínculos. En producción, el lifespan impide arrancar sin ambos valores. El texto y la versión definitivos requieren validación legal.
- MongoDB de alimentos: el lifespan asegura idempotentemente la colección, su validador y sus índices antes de aceptar tráfico. En desarrollo, `docker compose up -d` también ejecuta `mongo-init`, que prepara esos objetos desde una base vacía. En producción, el arranque rechaza `AVISO_PRIVACIDAD_DEMO=true` o texto con `SIN VALOR LEGAL`, sin distinguir mayúsculas.
- Política de edad: no se habilita el flujo para menores de 18 años ni consentimiento por tutor. Para aceptar se exige fecha de nacimiento válida; ausencia → 422, menor → 403. La fecha se puede completar antes en el perfil del paciente.
- Rate limiting de login (RNF06): PostgreSQL comparte los contadores entre instancias; se limita a 30 intentos por IP cada 15 minutos y se bloquea por 15 minutos la combinación correo+IP tras 5 fallos. Las claves se almacenan como HMAC, sin guardar correo ni dirección IP en esa tabla. La IP proviene de `request.client.host`; `IPConfiableMiddleware` solo la reemplaza si el BFF presenta `X-BFF-Secret` válido, de modo que un cliente directo no puede falsear `X-Forwarded-For`.
- Bootstrap de primer administrador: `uv run python -m nutrismart_back.scripts.crear_admin_inicial`, después de migrar la base y configurar temporalmente `BOOTSTRAP_ADMIN_EMAIL` y `BOOTSTRAP_ADMIN_PASSWORD`. El comando solo crea la cuenta si no existe ningún admin y usa un advisory lock transaccional para impedir dos inicializaciones concurrentes.
- Configuración de arranque: el lifespan valida esquemas/hosts de PostgreSQL y MongoDB, nombre de Mongo, límites positivos, JWT de al menos 32 bytes, rechazo del secreto de ejemplo en staging/producción, `BFF_SHARED_SECRET` obligatorio en entornos estrictos y configuración conjunta de las dos variables del aviso. Una configuración inválida detiene el arranque. `staging` comparte las validaciones estrictas, pero permite el aviso de demostración y `ALLOW_LOG_EMAIL=true` con advertencia; producción los rechaza.
- Bitácora append-only: privilegios revocados y triggers bloquean `UPDATE`, `DELETE` y `TRUNCATE`; escrituras `INSERT` siguen disponibles. La restricción de triggers no protege contra un administrador de PostgreSQL con privilegios para quitarlos.
- Limpieza de refresh tokens: proceso CLI idempotente por lotes de hasta 1000, elimina tokens expirados y revocados; debe ejecutarse periódicamente (recomendado: diario).
- Alineación de esquema (migración `0007_alineacion_indices_clinicos`): elimina una constraint única duplicada del catálogo de analitos y declara en metadata los índices clínicos con orden descendente. `alembic check` no detecta deriva después de aplicarla.
- API/OpenAPI: `nutrismart-back/openapi.json` es la exportación verificada; `nutrismart-back/tests/test_matriz_autorizacion.py` exige una política explícita para cada operación y falla ante rutas/métodos nuevos sin documentar.
- Herramientas de calidad: Ruff, mypy, pytest-cov, Bandit y pip-audit son dependencias de desarrollo. El valor JWT de ejemplo rechazado en producción tiene `# nosec B105` con justificación; los identificadores de tablas usados en consultas de respaldo tienen supresiones B608 justificadas.
- CI: `.github/workflows/backend-ci.yml` inicia PostgreSQL 16 y MongoDB 7, instala dependencias bloqueadas, ejecuta gitleaks, Ruff, Bandit, mypy, pytest con cobertura, cobertura de cálculo, `compileall`, build Docker y `pip-audit`. La cobertura observada es `83.98%` con el piso de CI en 80% global; `domain/calculo/` conserva el piso de 90% (observado `96.97%`). `pyproject.toml` configura `coverage` con `concurrency = ["greenlet"]`; sin ello, SQLAlchemy async subestima las líneas ejecutadas después de un `await`.
- RF08: por decisión del usuario, el rol admin no requiere perfil propio de contacto en esta Fase 1; sus endpoints administrativos siguen protegidos por autenticación y rol.
- RF09: recuperación y restablecimiento implementados. Los tokens de recuperación son aleatorios, de un solo uso, SHA-256 en PostgreSQL y expiran; las sesiones refresh se revocan al restablecer. SMTP es obligatorio en producción; el remitente de consola solo se permite fuera de producción.
- Sesión (RF01–RF03): vigencia absoluta de cuatro horas configurada con `JWT_SESSION_HOURS`; la fecha límite original se conserva en las rotaciones del refresh token y en el claim `sesion_exp`. El frontend expira ambas cookies, redirige al login al vencer y usa navegación de documento completo desde la pantalla de error para evitar reutilizar estado de navegación inconsistente.
- Respaldo: `nutrismart-back/src/nutrismart_back/scripts/respaldar_y_verificar.py` genera `pg_dump` y `mongodump`, restaura en destinos vacíos y compara conteos y hasta cinco muestras por tabla/colección. Requiere `BACKUP_DIR`, `RESTORE_POSTGRES_URL`, `RESTORE_MONGO_URL` y `RESTORE_MONGO_DB`; no elimina bases. La operación y sus precauciones están en el `README.md` raíz.
- La confianza de proxy vive en `IPConfiableMiddleware`: solo reemplaza la IP de conexión si `X-BFF-Secret` coincide en tiempo constante con `BFF_SHARED_SECRET` o `BFF_SHARED_SECRET_ANTERIOR`. Sin secreto válido se ignora `X-Forwarded-For`/`X-Real-IP`. Uvicorn no usa `--proxy-headers` ni `FORWARDED_ALLOW_IPS`. El frontend confía en XFF solo con `RENDER=true` o `TRUST_PROXY_HEADERS=true` y envía el secreto como variable de servidor.
- Documentación de agente: `agents.md` es la fuente de verdad; `nutrismart-back/AGENTS.md` contiene instrucciones operativas y remite a este archivo. `.claude/agents/backend-agent.md` se actualizó con las rutas reales (`/auth/me`, `/nutriologo/perfil`, `/pacientes/me/...`, admin, catálogo, menús, cálculo, invitaciones y salud).
- Frontend, Fase 0 (03-11-2026): se aprueba la dirección de diseño "Etiqueta y báscula". Tokens en variables CSS y Tailwind v4, tipografías Archivo y Atkinson Hyperlegible con `next/font`, sin modo oscuro en la Fase 1 y sin dependencias nuevas para los componentes (diálogo nativo, pestañas y toasts propios). La página `/dev/estilos` no se publica en producción. Detalle en `nutrismart-front/docs/diseno.md` y bitácora en `nutrismart-front/docs/historial-frontend.md`.
- Asistente (RF28, 18-11-2026): `POST /asistente/conversaciones/{id}/mensajes` arma contexto con edad, sexo, última antropometría/IMC, hasta 40 resultados del último estudio, restricciones, alimentos accesibles y memoria; no incluye nombres, fechas ni notas clínicas. El modelo devuelve JSON y la propuesta se valida con `MenuService.previsualizar` y el motor determinista; los totales de la IA no se confían. Las conversaciones expiran a los 30 días por defecto. La UI incluye chat, propuestas con Aceptar/Rechazar y memoria CRUD, y mantiene el aviso de apoyo a la decisión.
- Frontend, base de Fase 1 (03-11-2026): tipos generados desde `nutrismart-back/openapi.json`; cliente único de API y errores normalizados (401/403/404/429/503). La sesión vive en cookies `httpOnly` emitidas por Route Handlers de Next.js (`ns_access`, `ns_refresh`) y el navegador usa un BFF `/api/gateway` que reenvía el bearer, refresca una vez ante 401 y bloquea login/refresh/logout. `proxy.ts` solo redirige por sesión/rol; los layouts validan `/auth/me` y el estado de la cuenta. El login, la barra de sesión, los límites de error/carga y Playwright + axe quedaron implementados; el sembrado demo solo crea nutriólogos porque pacientes y consentimientos requieren el aviso de privacidad aprobado. Detalle en `nutrismart-front/docs/diseno.md` y `nutrismart-front/docs/historial-frontend.md`.

- Frontend, cierre previo a Fase 2 (04-11-2026): el BFF envía al backend una sola IP de cliente tomada de `X-Forwarded-For`/`X-Real-IP`; en esa iteración el backend la aceptaba desde el BFF con `FORWARDED_ALLOW_IPS`, esquema sustituido el 28-11-2026 por `X-BFF-Secret`/`IPConfiableMiddleware`. Login y recuperación tienen pruebas con dos IPs. El gateway usa allowlist de rutas y métodos, límite de cuerpo de 1 MiB configurable, cabeceras de seguridad y conserva la query string. En producción las cookies pasan a `__Host-ns_access` y `__Host-ns_refresh`. CSP se activa en `Report-Only`; `/login` usa `Suspense` en vez de `instant = false`. El seed de desarrollo crea tres pacientes ficticios con consentimiento, antropometría y laboratorios plausibles usando un aviso FICTICIO marcado "SIN VALOR LEGAL"; producción sigue exigiendo el aviso aprobado. Propuesta de formularios/combobox en `nutrismart-front/docs/propuesta-formularios.md`.

**Verificación final del backend (29-10-2026)**

- PostgreSQL 16 y MongoDB 7 reales estuvieron saludables. La suite completa dio `139 passed`; cobertura global observada `83.98%`, `domain/calculo/` `96.97%` y `calcular_imc` `100%`.
- Las migraciones completaron `upgrade head → downgrade base → upgrade head` en bases efímeras, incluida una actualización con vínculos existentes; `alembic check` terminó sin deriva.
- La matriz comprueba las 95 operaciones de 68 rutas del OpenAPI. El archivo exportado `nutrismart-back/openapi.json` coincide con `app.openapi()`.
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

**Verificación de fuentes y menús de prueba (09-11-2026)**

- `GET /api/v1/alimentos?fuente=...` devuelve `261` USDA (`usda_fndds`), `1,732` SMAE activos (1,726 validados automáticamente + 6 curados) y `2,045` BAM; el filtro `usda` agrupa `usda` + `usda_fndds`.
- Backend: `160 passed`; `ruff` y `mypy` sin errores; `openapi.json` regenerado.
- Frontend: `npm run lint`, `npx tsc --noEmit` y `npm run build` correctos; Playwright `e2e/fuentes-catalogo.spec.ts` → `3 passed` (selector en catálogo, búsqueda de menús y catálogo global del admin).
- `npm run sembrar:menus` crea y calcula 4 menús (USDA, BAM, SMAE y SMAE snack). Los menús BAM/SMAE muestran advertencias esperadas por sodio, potasio o fósforo faltantes; no se rellenan con cero.

**Comidas guardadas reutilizables (13-11-2026)**

- El nutriólogo administra una biblioteca propia de comidas completas (nombre, platillos e ingredientes con porciones) en `/nutriologo/comidas`. Puede crearlas desde cero, editar sus pesos y platillos, eliminarlas lógicamente, guardar una comida existente desde el editor de menús e insertar una copia editable en cualquier día.
- La copia insertada en un menú usa identificadores nuevos y descarta los snapshots de nutrimentos; modificar o eliminar la comida guardada no altera menús existentes ni asignaciones.
- Backend: `168 passed`; `ruff`, `mypy` y `alembic check` sin errores; migración `0009_comidas_guardadas` y `openapi.json` regenerado. Frontend: `npm run lint`, `npx tsc --noEmit` y `npm run build` correctos.

**Evolución RF26 (13-11-2026)**

- Backend: `172 passed`; `ruff` y `mypy` sin errores; contrato OpenAPI regenerado y validado por la prueba de contrato.
- Frontend: `npx tsc --noEmit`, `npm run lint` y `npm run build` correctos; Playwright/axe en las pantallas del nutriólogo → `1 passed`, incluida `/pacientes/[id]/evolucion`.
- La ruta acepta `desde`/`hasta`; la interfaz aún no expone esos filtros.

**Restricciones RF27 (13-11-2026)**

- Backend: `181 passed`; `ruff`, `mypy` y `alembic check` sin errores; migración `0010_restricciones_paciente` y `openapi.json` regenerado. La evaluación pura vive en `domain/calculo/restricciones.py`; el CRUD exige vínculo activo y audita los cambios.
- Frontend: `/nutriologo/pacientes/[id]/restricciones` permite crear, editar y eliminar límites; el diálogo de asignación evalúa el menú contra el paciente y bloquea el botón ante una restricción estricta incumplida. `npx tsc --noEmit`, `npm run lint` y `npm run build` correctos; Playwright/axe del nutriólogo → `1 passed`, incluida la nueva ruta.
- Alcance de esa entrega: configuración y evaluación; la generación automática y los menús cíclicos se completaron después.

**Generación automática de menús RF27 (13-11-2026)**

- Backend: `POST /api/v1/menus/generar` (rol N, vínculo activo) con `domain/calculo/generador.py` puro y selección del mejor intento en `MenuService.generar`. El menú generado se guarda como diario, estado `calculado`, versión 1, con snapshots de nutrimentos y auditoría `generar`. Los intentos con restricciones estrictas incumplidas no se persisten; si ninguno cumple, responde 409.
- Frontend: `/nutriologo/menus/generar` permite elegir paciente, nombre, energía, macros opcionales, distribución de comidas, alimentos candidatos y límites de porción. Muestra el resultado, el cumplimiento de restricciones, los totales logrados frente al objetivo y un enlace al menú calculado. Se añadió el enlace “Generar menú” en la lista de menús y la ruta al BFF y a axe.
- Verificación: backend `190 passed`; `ruff`, `mypy` y contrato OpenAPI correctos. Frontend `npx tsc --noEmit`, `npm run lint` y `npm run build` correctos; axe del nutriólogo → `1 passed`, incluida `/nutriologo/menus/generar`.
- Alcance: generación de menús **diarios**; los menús cíclicos no se generan automáticamente, pero ya se crean y asignan como patrones.

**Menús cíclicos RF27 (13-11-2026)**

- Backend: migración `0011_menus_ciclicos` añade el tipo `ciclico` y la restricción `ciclo_dias_en_rango` (1–28). `MenuCrear` exige `fecha_inicio` solo para cíclicos; la estructura admite hasta 28 días y los cíclicos deben ser consecutivos desde 1. `MenuService` deriva y recalcula `ciclo_dias` al crear o modificar la estructura, y permite cambiar la fecha de referencia solo en menús cíclicos.
- Asignación: el snapshot conserva `ciclo_dias` y `fecha_inicio_referencia`; `MenuPacienteRespuesta` expone `ciclo_dias` y `dia_ciclo_actual`, calculado desde la fecha de inicio de la asignación. No se expanden años ni se guardan fechas diarias.
- Frontend: el alta permite elegir “Cíclico” y capturar la fecha de referencia; el constructor muestra un chip con el tamaño del ciclo, permite hasta 28 días y edita la fecha desde “Datos del menú”. La lista de menús, los menús asignados del nutriólogo y las vistas del paciente muestran el ciclo y, cuando aplica, el día actual.
- Verificación: backend `193 passed`; `ruff`, `mypy`, `alembic check` y contrato OpenAPI correctos. Frontend `npx tsc --noEmit`, `npm run lint` y `npm run build` correctos; Playwright/axe → `5 passed`.
- Alcance: patrones cíclicos manuales de hasta 28 días; no hay expansión anual ni generación automática de ciclos.

**Exportación RF30 (16-11-2026)**

- Backend: `services/exportacion.py` construye un plan independiente de la persistencia y serializa CSV, XLSX y PDF; `None` se muestra como “Sin dato” y nunca como cero. Los endpoints exportan el menú vigente del nutriólogo y la copia fija asignada, tanto desde el rol N como desde el paciente. El PDF es imprimible (A4, encabezado del paciente, plan por día, cálculos y advertencias); XLSX incluye hojas `Resumen`, `Plan` y `Cálculos`; CSV conserva una tabla plana con totales y notas. Se añadió `reportlab` y stubs `types-reportlab`/`types-openpyxl`.
- Frontend: `components/menus/ExportarPlan` ofrece PDF, XLSX y CSV; está en el constructor del menú, en `/nutriologo/archivos/exportar`, en los menús asignados del paciente y en la vista del paciente. El PDF se abre en pestaña nueva para imprimir; los demás se descargan como adjuntos.
- Verificación: backend `196 passed`; `ruff`, `mypy`, `alembic check` y contrato OpenAPI correctos. Frontend `npx tsc --noEmit`, `npm run lint` y `npm run build` correctos; Playwright/axe → `29 passed`, con `/nutriologo/archivos/exportar` en axe y descargas PDF/CSV a través del BFF en un flujo real. Se corrigió la fecha inicial del estudio de laboratorio para usar la fecha local y no proponer el día siguiente después de las 18:00 en México.

**Importación de menús RF29 (17-11-2026)**

- Backend: migración `0012_importaciones_menus` y modelo `importaciones` para conservar archivo, estado, errores por fila y menús creados. `domain/importacion/plantilla.py` lee CSV/XLSX, agrupa por menú, valida tipo/día/fecha/peso y reporta errores con fila y columna; `services/importaciones.py` resuelve alimentos por ID o nombre (prefiere los propios), crea menús `calculado` con snapshots y totales, audita `importar` y no persiste nada si hay errores. Redis + ARQ procesa en segundo plano; el worker `arq nutrismart_back.workers.WorkerSettings` comparte la cola `importacion:{id}`.
- API: `GET /api/v1/importaciones/plantilla?formato=csv|xlsx`, `POST /api/v1/importaciones` (multipart, 202), `GET /api/v1/importaciones` y `GET /api/v1/importaciones/{id}`. Los formatos aceptados son `.xlsx` y `.csv`; `.xls`/`.xlsm` se rechazan. Límite de archivo 900 KB (por debajo del BFF), 2000 filas, 10 menús y 500 ingredientes por menú.
- Operación: `docker-compose.yml` agrega Redis y el worker. Si Redis no responde, la carga devuelve 503 y la importación queda `fallida`; una importación con errores queda `con_errores` sin crear menús. El estado se consulta por polling y sobrevive a cerrar la página.
- Frontend: `/nutriologo/archivos/importar` permite descargar plantillas, cargar el archivo, consultar avance e historial y ver errores por fila; los menús correctos enlazan al constructor. Se actualizaron el BFF, los tipos generados y la navegación.
- Verificación: backend `208 passed`; `ruff`, `mypy`, `alembic check` y contrato OpenAPI correctos. Frontend `npx tsc --noEmit`, `npm run lint`, `npm run build` y Playwright/axe → `29 passed`; flujo real de importación con Redis/ARQ de `pendiente` a `completada` y menú calculado.

**Asistente de IA RF28 (18-11-2026)**

- Backend: colecciones `conversaciones_asistente`, `propuestas_asistente` y `memoria_asistente`; TTL de conversaciones; proveedor compatible con OpenAI deshabilitado por defecto; anonimización previa a persistir/enviar; 13 operaciones en 9 rutas; aceptación idempotente que crea solo un menú `borrador` y nunca asigna/calcula; memoria revisable por el nutriólogo.
- Frontend: `/nutriologo/asistente/chat`, `/propuestas` y `/memoria`; chat con contexto, propuestas con evaluación de restricciones y decisión explícita, memoria CRUD; rutas añadidas al BFF, navegación y axe.
- Verificación: backend `217 passed`; `ruff`, `mypy`, `alembic check` y contrato OpenAPI correctos. Frontend `npx tsc --noEmit`, `npm run lint` y `npm run build` correctos; Playwright `30 passed`, incluida la anonimización y el CRUD de memoria.
- Límite: no hay proveedor real configurado en este entorno; el flujo con modelo se cubrió con un proveedor falso. La aceptación/rechazo real requiere configurar `ASISTENTE_LLM_*`.

**Despliegue en Render (28-11-2026)**

- `render.yaml` crea PostgreSQL 16 gratuito, backend y frontend Docker gratuitos y el grupo `nutrismart-bff`; `BFF_SHARED_SECRET` se genera en el grupo y lo consumen ambos servicios. Los valores sensibles usan `sync: false`. El archivo valida contra el esquema oficial de Render (`https://render.com/schema/render.yaml.json`).
- `APP_ENV=staging` activa las mismas validaciones estrictas que producción, pero permite `AVISO_PRIVACIDAD_DEMO=true` y `ALLOW_LOG_EMAIL=true` con advertencia. Producción rechaza ambos.
- La confianza de IP usa `X-BFF-Secret`/`BFF_SHARED_SECRET` y `BFF_SHARED_SECRET_ANTERIOR`; Uvicorn ya no usa `--proxy-headers`. El frontend confía en XFF con `RENDER=true` o `TRUST_PROXY_HEADERS=true`. `CORS_ORIGINS` acepta una URL suelta para poder enlazarse a `RENDER_EXTERNAL_URL`.
- El banner y `robots.txt` se evalúan en runtime. Con `DEMO_BANNER=1` se muestra el aviso, `robots.txt` responde `Disallow: /` y el proxy añade `X-Robots-Tag: noindex, nofollow`; sin esa variable se permite la indexación.
- `docs/DESPLIEGUE_RENDER.md` documenta Atlas, inicialización remota, respaldos, SMTP, cold start, límites del plan gratuito y el modo `pserv` privado (solo health check TCP).
- Verificación local: backend `223 passed`; Ruff, mypy, Bandit y `pip-audit` limpios; frontend `tsc`, ESLint y `next build` con Next.js `16.4.6` limpios; `npm audit --omit=dev` sin vulnerabilidades; builds Docker de backend y frontend correctos; `/api/v1/health` y `/api/health` responden; banner/robots probados con `DEMO_BANNER=1` y `0`; gitleaks sin hallazgos (excluyendo `.next`/`node_modules`/`.env`). Playwright completo → `31 passed` con un worker y `AUTH_LOGIN_IP_MAX_ATTEMPTS=100000` en un backend aislado, contra la imagen Docker del frontend. En CI se usa un solo worker.
- Límites: el plan gratuito no incluye worker/Redis, las importaciones quedan sin procesar; PostgreSQL gratuito expira a los 30 días; no hay `pg_dump`/`mongodump` en el host de desarrollo, así que los scripts de respaldo no se ejecutaron contra un destino real.

**Pendientes de producto, operación y validación**

- Validar los rangos de referencia de analitos con el nutriólogo asesor; los valores `ref_min`/`ref_max` sembrados siguen en `null`.
- Aprobar legalmente el texto vigente del aviso y configurar `AVISO_PRIVACIDAD_VERSION` y `AVISO_PRIVACIDAD_TEXTO`; sin ambas, la aplicación de producción no arranca.
- Definir el flujo legal y funcional para menores de edad/tutores; mientras tanto, menores de 18 no pueden activar un vínculo.
- El registro de pacientes por invitación conserva una respuesta 409 para correo ya registrado. Por decisión del usuario (29-10-2026) queda **pendiente de diseño**: no se cambia el contrato hasta definir el flujo de invitación; eliminar la señal requiere respuesta genérica y ajustar pruebas/OpenAPI.
- Validar y firmar los casos aritméticos de `nutrismart-back/tests/domain/casos_referencia.md`, pendientes de revisión clínica.
- Cobertura global ya ≥80%. Módulos por debajo de 85% en la última corrida: `core/deps.py` (73%), `db/postgres.py` (75%), `repositories/analitos.py` (74%), `repositories/base.py` (77%), `scripts/benchmark_rendimiento.py` (0%), `scripts/crear_coleccion_alimentos.py` (84%), `scripts/importar_usda.py` (63%), `scripts/limpiar_refresh_tokens.py` (69%), `scripts/respaldar_y_verificar.py` (33%), `scripts/seed_analitos.py` (0%), `services/email.py` (81%) y `services/pacientes.py` (78%). Plan: ampliar pruebas de integración de repositorios y de rutas de error de dependencias, y añadir pruebas de CLI/ETL para semillas, importación, limpieza y respaldo; no usar exclusiones de cobertura.
- SMAE (09-11-2026): `scripts/extraer_smae.py` extrae localmente las tablas escaneadas con Tesseract HOCR + OpenCV (páginas 16-214, 2,871 filas, confianza OCR media 66.3%). Con autorización escrita confirmada, `scripts/importar_smae.py` cargó las 2,871 filas en MongoDB como fuente `smae`; 2,273 tienen al menos un nutrimento fuera de rango plausible anulado. El 09-11-2026, por decisión del usuario, `scripts/validar_smae.py` aplicó validación automática con corrección heurística de decimales: 1,726 filas quedaron activas (`extra.validacion_automatica = true`), 6 más son la muestra curada y 1,139 siguen **inactivas**. Todas conservan `extra.requiere_revision = true`; falta la validación clínica contra el PDF. La extracción no sustituye la licencia.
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
