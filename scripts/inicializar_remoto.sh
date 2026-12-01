#!/usr/bin/env bash
# Inicializa PostgreSQL y MongoDB remotos de una demo de NutriSmart.
# No imprime contraseñas y no guarda secretos en archivos.
set -Eeuo pipefail
umask 077

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND="$RAIZ/nutrismart-back"
CONFIRMAR="no"
PERMITIR_PRODUCCION="no"

uso() {
  cat <<'TEXTO'
Uso: scripts/inicializar_remoto.sh [--si] [--permitir-produccion]

Variables obligatorias:
  REMOTE_POSTGRES_URL   URL de PostgreSQL (postgres:// o postgresql://)
  REMOTE_MONGO_URL      URL de MongoDB (mongodb:// o mongodb+srv://)

Variables opcionales:
  REMOTE_MONGO_DB       Base MongoDB (por defecto: nutrismart)
  REMOTE_ADMIN_EMAIL    Correo del primer administrador
  REMOTE_ADMIN_PASSWORD Contraseña; si falta, se pide por teclado
  REMOTE_ES_PRODUCCION  true exige --permitir-produccion

El script es idempotente para migraciones e índices. El administrador solo se
crea si todavía no existe ninguno.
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
REMOTE_MONGO_DB="${REMOTE_MONGO_DB:-nutrismart}"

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

printf 'PostgreSQL: %s\n' "$(ocultar_url "$REMOTE_POSTGRES_URL")"
printf 'MongoDB:    %s/%s\n' "$(ocultar_url "$REMOTE_MONGO_URL")" "$REMOTE_MONGO_DB"

if [[ "$CONFIRMAR" != "si" ]]; then
  printf 'Escribe INICIALIZAR para continuar: '
  read -r respuesta
  [[ "$respuesta" == "INICIALIZAR" ]] || { printf 'Cancelado.\n' >&2; exit 1; }
fi

ADMIN_EMAIL="${REMOTE_ADMIN_EMAIL:-}"
ADMIN_PASSWORD="${REMOTE_ADMIN_PASSWORD:-}"
if [[ -z "$ADMIN_EMAIL" || -z "$ADMIN_PASSWORD" ]]; then
  printf 'Correo del administrador: '
  read -r ADMIN_EMAIL
  if [[ -z "$ADMIN_PASSWORD" ]]; then
    printf 'Contraseña del administrador: '
    read -r -s ADMIN_PASSWORD
    printf '\n'
  fi
fi
if [[ -z "$ADMIN_EMAIL" || -z "$ADMIN_PASSWORD" ]]; then
  printf 'El correo y la contraseña del administrador son obligatorios.\n' >&2
  exit 1
fi

printf 'Aplicando migraciones de PostgreSQL...\n'
(
  cd "$BACKEND"
  POSTGRES_URL="$REMOTE_POSTGRES_URL" uv run alembic upgrade head
)

printf 'Asegurando colecciones e índices de MongoDB...\n'
(
  cd "$BACKEND"
  MONGO_URL="$REMOTE_MONGO_URL" MONGO_DB="$REMOTE_MONGO_DB" \
    uv run python -m nutrismart_back.scripts.crear_coleccion_alimentos
  MONGO_URL="$REMOTE_MONGO_URL" MONGO_DB="$REMOTE_MONGO_DB" \
    uv run python -m nutrismart_back.scripts.configurar_asistente
)

printf 'Creando el administrador inicial si no existe...\n'
(
  cd "$BACKEND"
  APP_ENV=development \
    POSTGRES_URL="$REMOTE_POSTGRES_URL" \
    BOOTSTRAP_ADMIN_EMAIL="$ADMIN_EMAIL" \
    BOOTSTRAP_ADMIN_PASSWORD="$ADMIN_PASSWORD" \
    uv run python -m nutrismart_back.scripts.crear_admin_inicial
)

printf 'Inicialización terminada. No se imprimieron credenciales.\n'
