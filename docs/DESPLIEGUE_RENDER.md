# Despliegue en Render

Guía para publicar la demostración académica de NutriSmart sin secretos en el
repositorio. El backend es FastAPI + PostgreSQL + MongoDB; el frontend es
Next.js y actúa como BFF. El Blueprint de referencia es `render.yaml`.

> Datos ficticios. No ingreses datos reales de pacientes en la demo.

## 1. Antes de desplegar

Necesitas:

- Un repositorio en GitHub con este proyecto.
- Una cuenta de Render.
- Un clúster de MongoDB Atlas. El plan gratuito M0 sirve para la demo, pero
  tiene límites de conexiones, CPU y almacenamiento.
- Un proveedor SMTP si quieres enviar correos reales. Para una demo sin correo
  se puede usar el modo de log **solo en staging** (ver más abajo).
- Las herramientas locales `uv`, Docker y, para respaldos,
  `pg_dump`/`pg_restore`/`mongodump`/`mongorestore`.

No subas `.env`, `.env.local` ni cadenas de conexión al repositorio.

## 2. Crear MongoDB Atlas

1. Crea un clúster M0 y un usuario de base de datos.
2. En Network Access permite las IP de salida de Render. Para una demo es
   habitual `0.0.0.0/0`; es una decisión consciente y no debe usarse con datos
   reales.
3. Copia la cadena `mongodb+srv://...` y el nombre de la base
   (`nutrismart` por defecto).

El backend asegura la colección, los índices y el validador al arrancar. Si
Atlas rechaza `collMod` en el plan gratuito, revisa los logs y ejecuta la
inicialización remota; la API puede seguir respondiendo `/health` aunque el
catálogo no tenga el índice de texto.

## 3. Desplegar el Blueprint

En Render: **New → Blueprint**, conecta el repositorio y aplica `render.yaml`.
El archivo se validó localmente contra el esquema oficial
(`https://render.com/schema/render.yaml.json`), pero la creación real del
Blueprint sigue pendiente.
Se crean:

- `nutrismart-db`: PostgreSQL 16 gratuito.
- `nutrismart-back`: API Docker pública.
- `nutrismart-front`: Next.js Docker público.
- Grupo `nutrismart-bff`: contiene `BFF_SHARED_SECRET` generado.

Completa en el Dashboard los valores `sync: false`:

| Variable | Dónde | Valor |
| --- | --- | --- |
| `MONGO_URL` | backend | Cadena de Atlas |
| `SMTP_HOST` | backend | Servidor SMTP |
| `SMTP_USUARIO` | backend | Usuario SMTP |
| `SMTP_CONTRASENA` | backend | Contraseña SMTP |
| `SMTP_REMITENTE` | backend | Remitente verificado |
| `NEXT_PUBLIC_SITE_URL` | frontend | URL pública final, sin `/` |

`CORS_ORIGINS` y `FRONTEND_URL` se toman de la URL pública del frontend. Si usas
un dominio propio, actualiza ambos valores en el Dashboard.

`BFF_SHARED_SECRET` debe ser el **mismo** en backend y frontend. El Blueprint lo
genera una vez en el grupo y ambos servicios lo consumen. Para generarlo
manualmente:

```bash
openssl rand -base64 48
```

Mínimo 32 bytes. Nunca lo expongas con `NEXT_PUBLIC_*` ni lo escribas en logs.
Rotación: guarda el valor anterior en `BFF_SHARED_SECRET_ANTERIOR`, genera uno
nuevo, despliega ambos servicios y retira el anterior cuando ya no haya
peticiones en vuelo.

## 4. Inicializar las bases

El backend no aplica migraciones ni crea el administrador automáticamente. Usa
las URLs **externas** de Render desde tu equipo:

```bash
export REMOTE_POSTGRES_URL='postgresql://...'
export REMOTE_MONGO_URL='mongodb+srv://...'
export REMOTE_MONGO_DB='nutrismart'
export REMOTE_ADMIN_EMAIL='admin@ejemplo.mx'
export REMOTE_ADMIN_PASSWORD='...'
scripts/inicializar_remoto.sh
```

El script muestra el destino con credenciales ocultas, pide confirmación, aplica
Alembic, asegura colecciones/índices y crea el primer administrador solo si no
existe. Es idempotente. Para un destino marcado como producción exige
`--permitir-produccion`.

Después siembra los datos de demostración con las variables de
`nutrismart-front/scripts/sembrar-demo.mjs` y las credenciales del administrador.

### 4.1 Cargar el catálogo de alimentos

El catálogo vive en MongoDB y no se crea con migraciones ni con el arranque del
backend: el arranque solo asegura la colección, el validador y los índices. La
imagen Docker no incluye `data/`, así que los ETL no se ejecutan en Render.

Opción recomendada si ya tienes el catálogo curado en tu MongoDB local. Copia
únicamente los alimentos globales (`propietario_id: null`) de forma idempotente,
usando la clave `fuente.tipo + fuente.id_externo`:

```bash
export MONGO_DESTINO_URL='mongodb+srv://...'
export MONGO_DESTINO_DB='nutrismart'
python scripts/migrar_catalogo_remoto.py --dry-run
python scripts/migrar_catalogo_remoto.py
```

El script no migra alimentos propios de usuarios locales, porque sus
`propietario_id` no existen en producción.

Alternativa desde los archivos fuente (también idempotente):

```bash
cd nutrismart-back
export MONGO_URL='mongodb+srv://...'
export MONGO_DB='nutrismart'
uv run python -m nutrismart_back.scripts.importar_smae \
  --archivo data/processed/smae_pasada_1_limpio.xlsx
uv run python -m nutrismart_back.scripts.importar_bam \
  --archivo /ruta/220615_bam_1811.xlsx
uv run python -m nutrismart_back.scripts.importar_usda_fndds \
  --archivo "/ruta/2021-2023 FNDDS At A Glance - Ingredient Nutrient Values.xlsx"
uv run python -m nutrismart_back.scripts.validar_smae
uv run python -m nutrismart_back.scripts.activar_muestra_smae
```

Verifica en Atlas que `alimentos` tenga los documentos esperados (catálogo
global de referencia: 2,045 BAM, 2,871 SMAE y 261 FNDDS). Asegúrate de que tu IP
esté permitida en Network Access.

## 5. Verificar el despliegue

- Backend: `GET https://<backend>/api/v1/health` debe devolver exactamente
  `{"estado":"ok","servicios":{"postgres":"ok","mongo":"ok"}}`.
- Frontend: `GET https://<frontend>/api/health` debe devolver
  `{"estado":"ok"}` sin consultar la base.
- Login, una pantalla de paciente y una de nutriólogo.
- Con `DEMO_BANNER=1`: banner visible, `robots.txt` con `Disallow: /` y
  cabecera `X-Robots-Tag: noindex, nofollow`.
- Sin `DEMO_BANNER`: `robots.txt` con `Allow: /` y sin esa cabecera.
- El backend en `staging` no publica `/docs`, `/redoc` ni `/openapi.json`.

El servicio gratuito se apaga tras 15 minutos sin tráfico. La primera petición
puede tardar cerca de un minuto; el frontend muestra un mensaje de cold start y
reintenta GET/HEAD una vez.

## 6. Correo en la demo

La configuración recomendada usa SMTP real:

```text
EMAIL_SENDER=smtp
SMTP_HOST=...
SMTP_REMITENTE=...
```

Alternativa **solo para staging con datos ficticios**:

```text
EMAIL_SENDER=consola
ALLOW_LOG_EMAIL=true
```

Esto imprime enlaces de recuperación en los logs de Render. El backend emite una
advertencia al arrancar y producción rechaza `ALLOW_LOG_EMAIL=true`.

## 7. Límites del plan gratuito

- PostgreSQL gratuito expira a los 30 días y no tiene respaldos administrados.
- El servicio web se duerme por inactividad y el disco es efímero.
- No hay shell ni trabajos de una sola ejecución.
- No se incluye Redis ni worker ARQ. Las importaciones XLSX/CSV necesitan ambos;
  en el plan gratuito quedarán sin procesar. Si necesitas esa función, añade un
  Key Value de pago y un servicio `worker` con
  `arq nutrismart_back.workers.WorkerSettings`.
- El catálogo y los respaldos dependen de MongoDB Atlas y de tu proveedor.

## 8. Modo de pago con backend privado

Para que el backend no tenga URL pública:

1. Cambia el servicio `nutrismart-back` a `type: pserv` y un plan de pago.
2. Elimina `healthCheckPath` del backend. Los servicios privados solo admiten
   health checks TCP; no uses `/api/v1/health` como health check de plataforma.
3. En el frontend, cambia los `fromService` de `API_HOST` y `API_PORT` a
   `type: pserv`.
4. Mantén el frontend como `type: web` público y actualiza `FRONTEND_URL` y
   `CORS_ORIGINS` con su URL.
5. Verifica que el frontend resuelva el host interno y el puerto del backend.

La ruta `/api/v1/health` sigue existiendo para diagnóstico desde el frontend o
desde la red privada, pero no la usa el health check de Render.

## 9. Respaldos

Con las herramientas instaladas y dos bases de restauración vacías:

```bash
export REMOTE_POSTGRES_URL='...'
export REMOTE_MONGO_URL='...'
export REMOTE_MONGO_DB='nutrismart'
export BACKUP_DIR="$PWD/respaldos"
export RESTORE_POSTGRES_URL='...'
export RESTORE_MONGO_URL='...'
export RESTORE_MONGO_DB='nutrismart_restauracion'
scripts/respaldar_remoto.sh
```

El script genera `pg_dump` y `mongodump`, restaura en las bases indicadas y
compara conteos y muestras. No elimina bases. No sustituye un respaldo cifrado
externo ni la restauración periódica documentada.

## 10. Checklist de seguridad

- [ ] `APP_ENV=staging` o `production`; nunca `development` en Render.
- [ ] `JWT_SECRET` y `BFF_SHARED_SECRET` generados, de al menos 32 bytes.
- [ ] `BFF_SHARED_SECRET` igual en backend y frontend; sin prefijo `NEXT_PUBLIC_`.
- [ ] `CORS_ORIGINS` y `FRONTEND_URL` con la URL exacta del frontend.
- [ ] `AVISO_PRIVACIDAD_VERSION`/`TEXTO` configurados; `AVISO_PRIVACIDAD_DEMO=true`
      solo en staging.
- [ ] `ALLOW_LOG_EMAIL=false` salvo demo staging consciente.
- [ ] Sin secretos en Git, logs ni respuestas.
- [ ] `DEMO_BANNER=1` mientras la demo use datos ficticios.
- [ ] Respaldos probados o limitación aceptada por escrito.
