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