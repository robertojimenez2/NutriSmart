# NutriSmart

NutriSmart es una aplicación para nutriólogos. El backend se ejecuta desde
[`nutrismart-back/`](./nutrismart-back) con FastAPI, PostgreSQL y MongoDB.

## Desarrollo local

1. Copia `nutrismart-back/.env.example` a `nutrismart-back/.env` y configura
   los valores locales. No uses credenciales reales ni agregues `.env` al
   repositorio.
2. Desde la raíz, inicia las bases de desarrollo:

   ```sh
   docker compose up -d
   ```

   El servicio de una sola ejecución `mongo-init` crea la colección `alimentos`,
   su validador y sus índices cuando MongoDB está listo. La API también asegura
   esa configuración idempotentemente en cada arranque.

3. En `nutrismart-back/`, sincroniza dependencias y aplica migraciones:

   ```sh
   uv sync --locked --all-groups
   uv run alembic upgrade head
   uv run uvicorn nutrismart_back.main:app --reload
   ```

   La API queda disponible en `http://localhost:8000`; `/api/v1/health`
   comprueba PostgreSQL y MongoDB.

## Imagen de producción

Construye la imagen desde `nutrismart-back/`:

```sh
docker build -t nutrismart-back:local .
```

La imagen no copia `.env` ni secretos y ejecuta Uvicorn como el usuario sin
privilegios `nutrismart`. Configura las variables de runtime en el orquestador;
en producción se requieren PostgreSQL, MongoDB, JWT y SMTP configurados, además
de los valores legales aprobados para el aviso de privacidad. Configura
`AVISO_PRIVACIDAD_DEMO=false`; el arranque de producción rechaza esa marca y
cualquier aviso cuyo texto contenga «SIN VALOR LEGAL».

## Prueba de rendimiento e índices (B8)

El script crea bases efímeras en PostgreSQL y MongoDB, aplica las migraciones,
siembra 1,000 pacientes, 10,000 alimentos y 50,000 resultados, ejecuta `EXPLAIN`
y mide latencias p50/p95 contra un Uvicorn real:

```sh
cd nutrismart-back
uv run python -m nutrismart_back.scripts.benchmark_rendimiento
```

Usa `--keep` para conservar las bases de benchmark y revisarlas. Requiere
PostgreSQL 16 y MongoDB 7 accesibles; por defecto toma `TEST_POSTGRES_URL` y
`TEST_MONGO_URL`. No lo ejecutes contra bases de producción. En la última
corrida: login p95 825.6 ms, lista de pacientes 102.6 ms, búsqueda de alimentos
91.9 ms y cálculo preview 70.7 ms, todos dentro de los umbrales (2,000 ms para
listados/búsqueda/login y 1,000 ms para cálculo).

## Prueba de respaldo y restauración

El comando siguiente crea respaldos de PostgreSQL y MongoDB, restaura en bases
vacías y compara el conteo completo y hasta cinco documentos/filas de muestra
por tabla o colección:

```sh
cd nutrismart-back
BACKUP_DIR=/ruta/privada/backups \
RESTORE_POSTGRES_URL='postgresql+asyncpg://usuario:clave@host:5432/nutrismart_restore' \
RESTORE_MONGO_URL='mongodb://usuario:clave@host:27017' \
RESTORE_MONGO_DB=nutrismart_restore \
uv run python -m nutrismart_back.scripts.respaldar_y_verificar
```

La configuración fuente se toma de `POSTGRES_URL`, `MONGO_URL` y `MONGO_DB`.
Antes de ejecutar, crea `nutrismart_restore` en PostgreSQL y asegúrate de que
la base/colecciones destino de MongoDB estén vacías y sean distintas de las
fuentes. El comando no elimina ni vacía destinos; si una restauración falla,
usa destinos nuevos antes de reintentar. Instala `pg_dump`/`pg_restore` y las
MongoDB Database Tools en el host operador. Los respaldos se guardan con
permisos privados en un directorio dedicado; cifra el almacenamiento, define
retención y ejecuta restauraciones de forma periódica. No almacenes los
respaldos en el repositorio ni en la imagen de aplicación.

## Diagrama de arquitectura

NutriSmart se despliega como dos servicios independientes (frontend y backend)
sobre Render. El frontend Next.js actúa como BFF: las páginas y los Route
Handlers hablan con FastAPI, que concentra la lógica de negocio y el acceso a
datos. La persistencia es poliglota: PostgreSQL para las entidades relacionales
y MongoDB para el catálogo de alimentos y la memoria del asistente.

```mermaid
flowchart LR
    U["Navegador<br/>(admin / nutriólogo / paciente)"]

    subgraph Render["Render"]
        subgraph Front["Next.js 16 · App Router"]
            UI["Páginas<br/>app/(public), admin,<br/>nutriologo, paciente, perfil"]
            COMP["Componentes y layouts<br/>components/"]
            LH["Route Handlers<br/>app/api/auth · app/api/gateway"]
            PROXY["proxy.ts<br/>protección por sesión y rol"]
        end

        subgraph Back["FastAPI · nutrismart-back"]
            API["api/<br/>Routers HTTP + validación"]
            SVC["services/<br/>Lógica de negocio"]
            REPO["repositories/<br/>Único acceso a datos"]
            CORE["core/<br/>config · security · deps · middleware"]
            DOM["domain/ · schemas/ · models/"]
        end

        PG[("PostgreSQL 16<br/>SQLAlchemy + Alembic")]
        MG[("MongoDB 7<br/>PyMongo async")]
        RD[("Redis + ARQ<br/>Tareas en segundo plano")]
    end

    AI["Proveedor LLM<br/>(asistente de IA)"]
    SMTP["SMTP<br/>(correo transaccional)"]
    EXT["Fuentes de alimentos<br/>USDA · BAM · SMAE"]

    U --> UI --> COMP
    UI --> LH
    PROXY -.-> LH
    LH -->|"HTTP JSON + JWT"| API
    API --> SVC --> REPO
    SVC --> CORE
    SVC --> DOM
    REPO --> PG
    REPO --> MG
    API --> RD
    SVC --> AI
    SVC --> SMTP
    EXT -->|"scripts de importación"| MG
    API -->|"/api/v1/health"| PG
```

Flujo resumido:

1. El navegador entra por Next.js; `proxy.ts` y los Route Handlers validan la
   sesión y el rol antes de renderizar o reenviar peticiones.
2. El frontend llama a la API a través de `/api/gateway` y `/api/auth`, que
   añaden el token y el secreto compartido del BFF.
3. FastAPI valida el esquema, aplica dependencias por rol y delega en
   `services/`; los `repositories/` son el único punto que toca las bases.
4. PostgreSQL guarda las relaciones fuertes; MongoDB las colecciones de
   alimentos y del asistente. Redis/ARQ atiende tareas pesadas.

## Diagrama de base de datos

PostgreSQL almacena las entidades con relaciones fuertes (identidad,
vinculación, datos clínicos y menús). Las migraciones se gestionan con Alembic.

```mermaid
erDiagram
    USUARIOS ||--o| NUTRIOLOGOS : "perfil"
    USUARIOS ||--o| PACIENTES : "perfil"
    USUARIOS ||--o{ REFRESH_TOKENS : "emite"
    USUARIOS ||--o{ TOKENS_RECUPERACION : "emite"
    NUTRIOLOGOS ||--o{ SOLICITUDES_CAMBIO : "solicita"
    USUARIOS ||--o{ SOLICITUDES_CAMBIO : "resuelve"
    NUTRIOLOGOS ||--o{ INVITACIONES : "envía"
    NUTRIOLOGOS ||--o{ PACIENTES : "atiende"
    PACIENTES ||--o{ CONSENTIMIENTOS : "otorga"
    USUARIOS ||--o{ CONSENTIMIENTOS : "registra"
    PACIENTES ||--o{ ANTROPOMETRIA : "tiene"
    USUARIOS ||--o{ ANTROPOMETRIA : "registra"
    PACIENTES ||--o{ LABORATORIOS : "tiene"
    USUARIOS ||--o{ LABORATORIOS : "registra"
    LABORATORIOS ||--o{ RESULTADOS_LABORATORIO : "contiene"
    ANALITOS ||--o{ RESULTADOS_LABORATORIO : "define"
    NUTRIOLOGOS ||--o{ MENUS : "crea"
    NUTRIOLOGOS ||--o{ COMIDAS_GUARDADAS : "crea"
    MENUS ||--o{ ASIGNACIONES_MENU : "se asigna"
    PACIENTES ||--o{ ASIGNACIONES_MENU : "recibe"
    USUARIOS ||--o{ ASIGNACIONES_MENU : "asigna"
    PACIENTES ||--o{ RESTRICCIONES_PACIENTE : "tiene"
    NUTRIOLOGOS ||--o{ IMPORTACIONES : "ejecuta"
    USUARIOS ||--o{ BITACORA : "genera"

    USUARIOS {
        uuid id PK
        string correo UK
        string hash_password
        enum rol
        enum estado
        string telefono
        timestamp creado_en
        timestamp actualizado_en
    }
    NUTRIOLOGOS {
        uuid id PK
        uuid usuario_id FK
        string nombre
        string apellidos
        string cedula_profesional UK
        string telefono
        text motivo_rechazo
        timestamp aprobado_en
    }
    PACIENTES {
        uuid id PK
        uuid usuario_id FK
        uuid nutriologo_id FK
        enum estado_vinculo
        bool consentimiento_pendiente
        string nombre
        string apellidos
        date fecha_nacimiento
        string sexo
        string telefono
    }
    REFRESH_TOKENS {
        uuid id PK
        uuid usuario_id FK
        string token_hash UK
        timestamp expira_en
        bool revocado
    }
    TOKENS_RECUPERACION {
        uuid id PK
        uuid usuario_id FK
        string token_hash UK
        timestamp expira_en
        timestamp usado_en
        timestamp invalidado_en
    }
    SOLICITUDES_CAMBIO {
        uuid id PK
        uuid nutriologo_id FK
        jsonb datos_solicitados
        enum estado
        text motivo_rechazo
        uuid resuelto_por FK
        timestamp resuelto_en
    }
    INVITACIONES {
        uuid id PK
        uuid nutriologo_id FK
        string correo
        string token_hash UK
        enum estado
        timestamp expira_en
    }
    CONSENTIMIENTOS {
        uuid id PK
        uuid paciente_id FK
        uuid usuario_id FK
        string aviso_version
        text aviso_texto
        string aviso_sha256
        bool acepto_aviso_privacidad
        bool consintio_datos_sensibles
        string ip_aceptacion
        timestamp aceptado_en
        timestamp revocado_en
    }
    ANTROPOMETRIA {
        uuid id PK
        uuid paciente_id FK
        date fecha
        numeric peso_kg
        numeric talla_cm
        numeric cintura_cm
        numeric grasa_pct
        jsonb extra
        uuid registrado_por FK
        timestamp eliminado_en
    }
    ANALITOS {
        uuid id PK
        string clave UK
        string nombre
        string unidad
        numeric plausible_min
        numeric plausible_max
        numeric ref_min
        numeric ref_max
        jsonb rangos_referencia
        bool activo
    }
    LABORATORIOS {
        uuid id PK
        uuid paciente_id FK
        date fecha
        text notas
        uuid registrado_por FK
        timestamp eliminado_en
    }
    RESULTADOS_LABORATORIO {
        uuid id PK
        uuid laboratorio_id FK
        uuid analito_id FK
        numeric valor
        string unidad_snapshot
    }
    MENUS {
        uuid id PK
        uuid nutriologo_id FK
        string nombre
        text descripcion
        enum tipo
        enum estado
        int version
        jsonb estructura
        int schema_version
        jsonb totales
        int calculado_version
        jsonb ajustes_manuales
        int ciclo_dias
        date fecha_inicio
        timestamp eliminado_en
    }
    COMIDAS_GUARDADAS {
        uuid id PK
        uuid nutriologo_id FK
        string nombre
        jsonb platillos
        timestamp eliminado_en
    }
    ASIGNACIONES_MENU {
        uuid id PK
        uuid menu_id FK
        uuid paciente_id FK
        uuid asignado_por FK
        date fecha_inicio
        date fecha_fin
        jsonb snapshot
        timestamp asignado_en
    }
    RESTRICCIONES_PACIENTE {
        uuid id PK
        uuid paciente_id FK
        string nutrimento
        float minimo
        float maximo
        bool estricta
        text nota
    }
    IMPORTACIONES {
        uuid id PK
        uuid nutriologo_id FK
        enum estado
        string formato
        string nombre_archivo
        int tamano_bytes
        bytea contenido
        int filas
        jsonb resumen
        jsonb errores
        jsonb menu_ids
    }
    BITACORA {
        bigint id PK
        uuid usuario_id FK
        string accion
        string recurso
        string recurso_id
        uuid paciente_id
        string ip
        timestamp fecha
    }
    LIMITES_AUTENTICACION {
        string bucket_hash PK
        string alcance
        int intentos
        timestamp ventana_iniciada_en
        timestamp bloqueado_hasta
        timestamp actualizado_en
    }
```

Grupos de tablas:

| Grupo | Tablas |
| --- | --- |
| Identidad | `usuarios`, `nutriologos`, `pacientes`, `refresh_tokens`, `tokens_recuperacion` |
| Aprobación | `solicitudes_cambio` |
| Vinculación y privacidad | `invitaciones`, `consentimientos` |
| Clínico | `antropometria`, `analitos`, `laboratorios`, `resultados_laboratorio`, `restricciones_paciente` |
| Menús | `menus`, `comidas_guardadas`, `asignaciones_menu` |
| Importación | `importaciones` |
| Transversal | `bitacora`, `limites_autenticacion` |

## Diagrama de colecciones de MongoDB

MongoDB concentra el catálogo de alimentos y la memoria del asistente. Las
colecciones no dependen de llaves foráneas; referencian identificadores de
PostgreSQL (`nutriologo_id`, `paciente_ref`, `alimento_id`).

```mermaid
flowchart TB
    NUT["Nutriólogo<br/>PostgreSQL · nutriologos.id"]
    PAC["Paciente<br/>PostgreSQL · pacientes.id"]

    subgraph Mongo["MongoDB · base nutrismart"]
        ALI["alimentos<br/>Catálogo global y propios"]
        CONV["conversaciones<br/>Cabecera de cada hilo"]
        MSG["mensajes<br/>Subdocumento embebido en conversaciones"]
        PROP["propuestas_ia<br/>Propuestas y su resolución"]
        MEM["perfil_agente<br/>Preferencias y memoria del nutriólogo"]
    end

    MENU["Menú en borrador<br/>PostgreSQL · menus"]

    NUT --> CONV
    PAC -. "paciente_ref opcional" .-> CONV
    CONV -->|"1..*"| MSG
    CONV -->|"1..*"| PROP
    NUT --> MEM
    PROP -->|"alimento_id"| ALI
    PROP -->|"aceptar"| MENU
```

| Colección | Propósito | Campos principales |
| --- | --- | --- |
| `alimentos` | Catálogo global y alimentos propios de cada nutriólogo | `nombre`, `nombre_en`, `grupo_smae`, `categoria_usda`, `fuente`, `propietario_id`, `estado`, `porcion`, `base_nutrimental`, `macronutrientes`, `lipidos`, `vitaminas`, `minerales`, `otros`, `indices`, `extra`, `auditoria` |
| `conversaciones` | Cabecera de cada hilo con el asistente | `nutriologo_id`, `paciente_ref`, `titulo`, `estado`, `mensajes[]`, `creado_en`, `actualizado_en`, `expira_en` |
| `mensajes` | Mensajes de cada conversación (embebidos) | `id`, `rol`, `contenido`, `modelo`, `tokens`, `propuesta_id`, `creado_en` |
| `propuestas_ia` | Propuestas del agente y su resolución | `nutriologo_id`, `conversacion_id`, `tipo`, `contenido`, `estado`, `decision`, `creado_en` |
| `perfil_agente` | Preferencias y memoria aprendida de cada nutriólogo | `nutriologo_id`, notas de memoria revisables |

La colección `alimentos` se crea con un validador `$jsonSchema` estricto
(`validationLevel: "strict"`, `validationAction: "error"`) y tres índices:

```js
db.alimentos.createIndex({ nombre: "text", nombre_en: "text" });
db.alimentos.createIndex({ propietario_id: 1, estado: 1, grupo_smae: 1 });
db.alimentos.createIndex(
  { "fuente.tipo": 1, "fuente.id_externo": 1 },
  { unique: true, partialFilterExpression: { "fuente.id_externo": { $type: "string" } } }
);
```

En la implementación actual las colecciones se llaman
`conversaciones_asistente`, `propuestas_asistente` y `memoria_asistente`.

## Desarrollo del frontend

El frontend se construyó en **Next.js 16** con **React 19**, **TypeScript** y
**Tailwind CSS**, aprovechando el App Router, las cookies y el enrutamiento por
carpetas. Se usa una arquitectura en capas: las rutas viven en `app/`, los
componentes reutilizables en `components/` y el acceso a la API en `lib/`.

```text
nutrismart-front/
├── app/
│   ├── (public)/            # login, registro, recuperación, pendiente-aprobación
│   ├── admin/               # catálogo global, nutriólogos, solicitudes
│   ├── nutriologo/          # inicio, pacientes, menús, comidas, alimentos,
│   │                        # asistente, archivos, configuración
│   ├── paciente/            # inicio, mis-menus, mis-datos, mi-nutriologo
│   ├── perfil/              # datos, seguridad, privacidad
│   └── api/                 # Route Handlers: auth, gateway, health
├── components/              # UI, navegación, estados, sesión, dominio
├── lib/
│   ├── api/                 # cliente y tipos generados desde OpenAPI
│   └── auth/                # sesión, tokens y llamadas de autenticación
├── proxy.ts                 # protección de rutas por sesión y rol
└── types/                   # tipos TypeScript
```

Puntos clave:

- **Rutas por rol:** `(public)`, `admin`, `nutriologo`, `paciente` y `perfil`.
- **BFF:** `/api/auth` gestiona login, refresh, logout y sesión; `/api/gateway`
  reenvía las peticiones al backend añadiendo el token.
- **Protección:** `proxy.ts` redirige según la sesión y el rol del usuario.
- **Tipado de la API:** `npm run gen:api` genera `types/api.ts` desde
  `nutrismart-back/openapi.json`.
- **Cliente:** Next.js se eligió también por su control de caché e integración
  con el backend.

## Desarrollo del backend

El backend se desarrolló en **FastAPI** con **PostgreSQL** y **MongoDB**, bajo
una arquitectura en capas dentro de `src/nutrismart_back/`. Los routers no
contienen lógica de negocio: reciben HTTP y validan esquemas; los servicios
implementan las reglas y los repositorios son el único punto de acceso a datos.

```text
nutrismart-back/src/nutrismart_back/
├── api/            # Routers HTTP y validación de esquemas
├── core/           # Configuración, seguridad, dependencias y middlewares
├── db/             # Conexiones PostgreSQL (SQLAlchemy) y MongoDB
├── domain/         # Funciones auxiliares y reglas de dominio
├── models/         # Modelos SQLAlchemy
├── repositories/   # Único acceso a PostgreSQL y MongoDB
├── schemas/        # Validación de entradas/salidas (Pydantic)
├── scripts/        # Importación de alimentos, respaldos, benchmarks
└── services/       # Lógica de negocio
```

Seguridad:

- Contraseñas con **Argon2**.
- Access tokens **JWT HS256**; refresh tokens y tokens de invitación guardados
  como **SHA-256**.
- `core/deps.py` restringe endpoints por rol y valida el bearer token.
- `core/middleware.py` limita intentos por IP y valida el secreto compartido
  del BFF.
- Los tokens de enlace, invitación y recuperación son de un solo uso.
- Alembic gestiona las migraciones de PostgreSQL; Redis/ARQ atiende tareas en
  segundo plano (por ejemplo, importaciones).

## Documentación de la API REST

Base URL local: `http://localhost:8000`. Todas las rutas usan el prefijo
`/api/v1`. La autenticación es por bearer token (`Authorization: Bearer <token>`)
y los endpoints se restringen por rol (`admin`, `nutriologo`, `paciente`).

### Sistema

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET | `/api/v1/health` | Estado del servicio y del sistema |

### Autenticación

| Método | Ruta | Descripción |
| --- | --- | --- |
| POST | `/api/v1/auth/registro/nutriologo` | Pre-registro del nutriólogo |
| POST | `/api/v1/auth/registro/paciente` | Registro de paciente por invitación |
| POST | `/api/v1/auth/login` | Inicio de sesión |
| POST | `/api/v1/auth/refresh` | Renovar sesión |
| POST | `/api/v1/auth/logout` | Cerrar sesión |
| POST | `/api/v1/auth/recuperar-contrasena` | Solicitar recuperación de contraseña |
| POST | `/api/v1/auth/restablecer-contrasena` | Restablecer contraseña con enlace de un solo uso |
| GET | `/api/v1/auth/me` | Consultar cuenta |
| PUT | `/api/v1/auth/me/contrasena` | Cambiar contraseña |

### Administración

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET | `/api/v1/admin/nutriologos` | Listar nutriólogos |
| GET | `/api/v1/admin/nutriologos/{nutriologo_id}` | Consultar un nutriólogo |
| PATCH | `/api/v1/admin/nutriologos/{nutriologo_id}` | Actualizar datos de un nutriólogo |
| DELETE | `/api/v1/admin/nutriologos/{nutriologo_id}` | Suspender a un nutriólogo |
| POST | `/api/v1/admin/nutriologos/{nutriologo_id}/aprobar` | Aprobar el alta de un nutriólogo |
| POST | `/api/v1/admin/nutriologos/{nutriologo_id}/rechazar` | Rechazar el alta de un nutriólogo |
| POST | `/api/v1/admin/nutriologos/{nutriologo_id}/suspender` | Suspender a un nutriólogo |
| POST | `/api/v1/admin/nutriologos/{nutriologo_id}/reactivar` | Reactivar a un nutriólogo |
| GET | `/api/v1/admin/solicitudes` | Listar solicitudes de alta pendientes |
| GET | `/api/v1/admin/solicitudes-cambio` | Listar solicitudes de cambio de datos |
| GET | `/api/v1/admin/solicitudes-cambio/{solicitud_id}` | Consultar una solicitud de cambio |
| POST | `/api/v1/admin/solicitudes-cambio/{solicitud_id}/aprobar` | Aprobar una solicitud de cambio |
| POST | `/api/v1/admin/solicitudes-cambio/{solicitud_id}/rechazar` | Rechazar una solicitud de cambio |

### Invitaciones

| Método | Ruta | Descripción |
| --- | --- | --- |
| POST | `/api/v1/invitaciones` | Invitar a un paciente |
| GET | `/api/v1/invitaciones` | Listar invitaciones |
| GET | `/api/v1/invitaciones/validar/{token}` | Validar invitación |
| DELETE | `/api/v1/invitaciones/{invitacion_id}` | Cancelar invitación pendiente |

### Nutriólogo

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET | `/api/v1/nutriologo/perfil` | Consultar perfil de nutriólogo |
| PATCH | `/api/v1/nutriologo/perfil` | Actualizar datos de contacto |
| POST | `/api/v1/nutriologo/solicitudes-cambio` | Solicitar cambio de datos |
| GET | `/api/v1/nutriologo/solicitudes-cambio` | Listar solicitudes de cambio |
| GET | `/api/v1/nutriologo/solicitudes-cambio/{solicitud_id}` | Consultar solicitud de cambio |
| DELETE | `/api/v1/nutriologo/solicitudes-cambio/{solicitud_id}` | Cancelar una solicitud pendiente |

### Pacientes

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET | `/api/v1/pacientes` | Listar mis pacientes vinculados |
| GET | `/api/v1/pacientes/me` | Consultar mi perfil de paciente |
| PATCH | `/api/v1/pacientes/me` | Actualizar mi información personal básica |
| GET | `/api/v1/pacientes/me/vinculo` | Consultar mi vínculo con el nutriólogo |
| POST | `/api/v1/pacientes/me/vinculo/aceptar` | Aceptar el vínculo con mi nutriólogo |
| GET | `/api/v1/pacientes/me/consentimientos/aviso-vigente` | Consultar el aviso de privacidad vigente |
| GET | `/api/v1/pacientes/me/consentimientos` | Consultar mi historial de consentimientos |
| POST | `/api/v1/pacientes/me/consentimientos/{consentimiento_id}/revocar` | Revocar mi consentimiento |
| POST | `/api/v1/pacientes/me/vinculo/revocar` | Revocar el vínculo con mi nutriólogo |
| GET | `/api/v1/pacientes/{paciente_id}` | Consultar un paciente propio |
| PATCH | `/api/v1/pacientes/{paciente_id}` | Actualizar datos generales de un paciente propio |
| DELETE | `/api/v1/pacientes/{paciente_id}` | Revocar el vínculo con un paciente |

### Menús de paciente

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET | `/api/v1/pacientes/me/menus` | Consultar mis menús asignados |
| GET | `/api/v1/pacientes/me/menus/{asignacion_id}` | Consultar un menú asignado desde su snapshot |
| GET | `/api/v1/pacientes/me/menus/{asignacion_id}/exportar` | Exportar uno de mis menús asignados |
| GET | `/api/v1/pacientes/{paciente_id}/menus/{asignacion_id}/exportar` | Exportar un menú asignado a un paciente propio |
| GET | `/api/v1/pacientes/{paciente_id}/menus` | Consultar asignaciones de un paciente propio |

### Restricciones

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET | `/api/v1/pacientes/{paciente_id}/restricciones` | Consultar restricciones de un paciente propio |
| POST | `/api/v1/pacientes/{paciente_id}/restricciones` | Configurar una restricción nutrimental |
| PATCH | `/api/v1/pacientes/{paciente_id}/restricciones/{restriccion_id}` | Actualizar una restricción nutrimental |
| DELETE | `/api/v1/pacientes/{paciente_id}/restricciones/{restriccion_id}` | Eliminar una restricción nutrimental |

### Analitos, antropometría, laboratorios y evolución

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET | `/api/v1/analitos` | Listar el catálogo de analitos activos |
| GET | `/api/v1/pacientes/{paciente_id}/antropometria` | Listar antropometría de un paciente propio |
| POST | `/api/v1/pacientes/{paciente_id}/antropometria` | Registrar antropometría de un paciente propio |
| PATCH | `/api/v1/pacientes/{paciente_id}/antropometria/{registro_id}` | Corregir un registro antropométrico |
| DELETE | `/api/v1/pacientes/{paciente_id}/antropometria/{registro_id}` | Eliminar un registro antropométrico |
| GET | `/api/v1/pacientes/{paciente_id}/laboratorios` | Listar estudios de laboratorio |
| POST | `/api/v1/pacientes/{paciente_id}/laboratorios` | Registrar un estudio con N resultados |
| GET | `/api/v1/pacientes/{paciente_id}/laboratorios/{laboratorio_id}` | Consultar un estudio con sus resultados |
| PATCH | `/api/v1/pacientes/{paciente_id}/laboratorios/{laboratorio_id}` | Corregir un estudio |
| DELETE | `/api/v1/pacientes/{paciente_id}/laboratorios/{laboratorio_id}` | Eliminar un estudio de laboratorio |
| GET | `/api/v1/pacientes/{paciente_id}/evolucion` | Consultar la evolución clínica |

### Comidas y alimentos

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET | `/api/v1/comidas` | Listar mis comidas guardadas |
| POST | `/api/v1/comidas` | Guardar una comida reutilizable |
| GET | `/api/v1/comidas/{comida_id}` | Consultar una comida guardada propia |
| PATCH | `/api/v1/comidas/{comida_id}` | Actualizar una comida guardada |
| DELETE | `/api/v1/comidas/{comida_id}` | Eliminar lógicamente una comida guardada |
| GET | `/api/v1/alimentos` | Listar alimentos accesibles |
| POST | `/api/v1/alimentos` | Crear alimento propio o global |
| GET | `/api/v1/alimentos/grupos` | Listar grupos disponibles |
| GET | `/api/v1/alimentos/{alimento_id}` | Consultar un alimento accesible |
| PATCH | `/api/v1/alimentos/{alimento_id}` | Actualizar un alimento propio o global |
| DELETE | `/api/v1/alimentos/{alimento_id}` | Desactivar lógicamente un alimento |

### Menús

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET | `/api/v1/menus` | Listar mis menús |
| POST | `/api/v1/menus` | Crear un menú |
| POST | `/api/v1/menus/generar` | Generar automáticamente un menú diario |
| GET | `/api/v1/menus/{menu_id}` | Consultar un menú propio |
| PATCH | `/api/v1/menus/{menu_id}` | Actualizar un menú |
| DELETE | `/api/v1/menus/{menu_id}` | Archivar o eliminar lógicamente un menú |
| GET | `/api/v1/menus/{menu_id}/exportar` | Exportar un menú y sus cálculos |
| POST | `/api/v1/menus/{menu_id}/comidas` | Agregar una comida al menú |
| PUT | `/api/v1/menus/{menu_id}/comidas/{comida_id}` | Reemplazar una comida del menú |
| DELETE | `/api/v1/menus/{menu_id}/comidas/{comida_id}` | Eliminar una comida del menú |
| POST | `/api/v1/menus/{menu_id}/calcular` | Calcular la composición nutrimental |
| PATCH | `/api/v1/menus/{menu_id}/ajustes` | Registrar un ajuste manual con motivo |
| POST | `/api/v1/menus/{menu_id}/evaluar` | Evaluar un menú contra las restricciones |
| POST | `/api/v1/menus/{menu_id}/asignar` | Asignar un menú a un paciente vinculado |

### Importaciones y cálculos

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET | `/api/v1/importaciones/plantilla` | Descargar la plantilla de importación |
| POST | `/api/v1/importaciones` | Importar menús desde CSV o XLSX |
| GET | `/api/v1/importaciones` | Listar mis importaciones |
| GET | `/api/v1/importaciones/{importacion_id}` | Consultar una importación |
| POST | `/api/v1/calculos/preview` | Previsualizar un cálculo sin guardarlo |

### Asistente de IA

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET | `/api/v1/asistente/conversaciones` | Listar conversaciones con el asistente |
| POST | `/api/v1/asistente/conversaciones` | Crear una conversación |
| GET | `/api/v1/asistente/conversaciones/{conversacion_id}` | Consultar una conversación |
| DELETE | `/api/v1/asistente/conversaciones/{conversacion_id}` | Eliminar una conversación |
| POST | `/api/v1/asistente/conversaciones/{conversacion_id}/mensajes` | Enviar mensaje y recibir propuesta |
| GET | `/api/v1/asistente/propuestas` | Listar propuestas del asistente |
| GET | `/api/v1/asistente/propuestas/{propuesta_id}` | Consultar una propuesta |
| POST | `/api/v1/asistente/propuestas/{propuesta_id}/aceptar` | Aceptar propuesta y crear menú en borrador |
| POST | `/api/v1/asistente/propuestas/{propuesta_id}/rechazar` | Rechazar propuesta sin crear menú |
| GET | `/api/v1/asistente/memoria` | Listar la memoria revisable del asistente |
| POST | `/api/v1/asistente/memoria` | Agregar una nota a la memoria |
| PUT | `/api/v1/asistente/memoria/{memoria_id}` | Actualizar una nota de memoria |
| DELETE | `/api/v1/asistente/memoria/{memoria_id}` | Eliminar una nota de memoria |

La especificación completa y actualizada está en `nutrismart-back/openapi.json`
o en la documentación interactiva (`/docs`) de FastAPI con la API en ejecución.

## Herramientas y tecnologías utilizadas

| Herramienta | Uso en el proyecto |
| --- | --- |
| **Next.js 16** | Framework basado en React para las interfaces, el enrutamiento, el BFF y el control de caché |
| **React 19** | Construcción de la interfaz por componentes |
| **TypeScript** | Tipado estático del frontend |
| **Tailwind CSS** | Estilos de la interfaz |
| **FastAPI** | Framework principal del backend y routers HTTP |
| **Pydantic** | Validación de esquemas de entrada y salida |
| **SQLAlchemy** | ORM y modelos de PostgreSQL |
| **Alembic** | Migraciones de la base de datos relacional |
| **PostgreSQL 16** | Tablas con relaciones fuertes: usuarios, pacientes, menús, etc. |
| **MongoDB 7** | Colecciones de alimentos y del asistente de IA |
| **Redis + ARQ** | Cola y procesamiento de tareas en segundo plano |
| **Argon2** | Hash de contraseñas |
| **PyJWT** | Access tokens JWT HS256 |
| **OpenAI** | Integración del asistente de inteligencia artificial |
| **Pandas / openpyxl / reportlab** | Importación y exportación de CSV, XLSX y PDF |
| **Docker** | Contenedores de frontend, backend, PostgreSQL, MongoDB y Redis |
| **Docker Compose** | Orquestación del entorno de desarrollo |
| **GitHub** | Control de versiones |
| **GitHub Actions** | Automatización de pruebas y validaciones |
| **Render** | Despliegue de frontend, backend y PostgreSQL en producción |
| **Playwright** | Pruebas end-to-end del frontend |
| **pytest / ruff / mypy** | Pruebas y calidad del backend |