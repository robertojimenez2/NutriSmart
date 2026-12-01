#!/usr/bin/env bash
# Respalda y verifica una restauración de las bases remotas de NutriSmart.
# Requiere pg_dump/pg_restore y mongodump/mongorestore en el host.
set -Eeuo pipefail
umask 077

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND="$RAIZ/nutrismart-back"
CONFIRMAR="no"
PERMITIR_PRODUCCION="no"

uso() {
  cat <<'TEXTO'
Uso: scripts/respaldar_remoto.sh [--si] [--permitir-produccion]

Variables obligatorias:
  REMOTE_POSTGRES_URL   PostgreSQL de origen
  REMOTE_MONGO_URL      MongoDB de origen
  REMOTE_MONGO_DB       Base MongoDB de origen
  BACKUP_DIR            Carpeta local para los artefactos
  RESTORE_POSTGRES_URL  PostgreSQL vacío y distinto al de origen
  RESTORE_MONGO_URL     MongoDB vacío y distinto al de origen
  RESTORE_MONGO_DB      Base MongoDB vacía de restauración

Variable opcional:
  REMOTE_ES_PRODUCCION  true exige --permitir-produccion

El script no imprime credenciales. La verificación compara conteos y muestras
de la fuente con la restauración; no sustituye un respaldo cifrado externo.
TEXTO
}

for argumento in "$@"; do
  case "$argumento" in
    --si) CONFIRMAR="si" ;;
    --permitir-produccion) PERMITIR_PRODUCCION="si" ;;
    -h|--help) uso; exit 0 ;;
    *) printf 'Argumento desconocido: %s\n' "$argumento" >&2; uso >&2; exit 2 ;;
  esac
done

: "${REMOTE_POSTGRES_URL:?Define REMOTE_POSTGRES_URL}"
: "${REMOTE_MONGO_URL:?Define REMOTE_MONGO_URL}"
: "${REMOTE_MONGO_DB:?Define REMOTE_MONGO_DB}"
: "${BACKUP_DIR:?Define BACKUP_DIR}"
: "${RESTORE_POSTGRES_URL:?Define RESTORE_POSTGRES_URL}"
: "${RESTORE_MONGO_URL:?Define RESTORE_MONGO_URL}"
: "${RESTORE_MONGO_DB:?Define RESTORE_MONGO_DB}"

if [[ "${REMOTE_ES_PRODUCCION:-false}" == "true" && "$PERMITIR_PRODUCCION" != "si" ]]; then
  printf 'Destino marcado como producción. Usa --permitir-produccion para continuar.\n' >&2
  exit 1
fi

ocultar_url() {
  python3 - "$1" <<'PY'
import sys
from urllib.parse import urlsplit

partes = urlsplit(sys.argv[1])
usuario = partes.username or "usuario"
host = partes.hostname or "host-desconocido"
puerto = f":{partes.port}" if partes.port else ""
base = partes.path.lstrip("/") or "(sin base)"
print(f"{partes.scheme}://{usuario}:***@{host}{puerto}/{base}")
PY
}

for herramienta in pg_dump pg_restore mongodump mongorestore; do
  if ! command -v "$herramienta" >/dev/null 2>&1; then
    printf 'Falta %s en el host.\n' "$herramienta" >&2
    printf 'Instala postgresql-client y mongodb-database-tools, o ejecuta el respaldo desde un contenedor con esas herramientas.\n' >&2
    exit 1
  fi
done

printf 'Origen PostgreSQL: %s\n' "$(ocultar_url "$REMOTE_POSTGRES_URL")"
printf 'Origen MongoDB:    %s/%s\n' "$(ocultar_url "$REMOTE_MONGO_URL")" "$REMOTE_MONGO_DB"
printf 'Restauración PostgreSQL: %s\n' "$(ocultar_url "$RESTORE_POSTGRES_URL")"
printf 'Restauración MongoDB:    %s/%s\n' "$(ocultar_url "$RESTORE_MONGO_URL")" "$RESTORE_MONGO_DB"

if [[ "$CONFIRMAR" != "si" ]]; then
  printf 'Escribe RESPALDAR para continuar: '
  read -r respuesta
  [[ "$respuesta" == "RESPALDAR" ]] || { printf 'Cancelado.\n' >&2; exit 1; }
fi

printf 'Respaldando y verificando restauración...\n'
(
  cd "$BACKEND"
  APP_ENV=development \
    POSTGRES_URL="$REMOTE_POSTGRES_URL" \
    MONGO_URL="$REMOTE_MONGO_URL" \
    MONGO_DB="$REMOTE_MONGO_DB" \
    BACKUP_DIR="$BACKUP_DIR" \
    RESTORE_POSTGRES_URL="$RESTORE_POSTGRES_URL" \
    RESTORE_MONGO_URL="$RESTORE_MONGO_URL" \
    RESTORE_MONGO_DB="$RESTORE_MONGO_DB" \
    uv run python -m nutrismart_back.scripts.respaldar_y_verificar
)

printf 'Respaldo verificado en %s. No se imprimieron credenciales.\n' "$BACKUP_DIR"
