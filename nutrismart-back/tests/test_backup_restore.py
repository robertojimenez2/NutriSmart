import stat

from nutrismart_back.scripts.respaldar_y_verificar import (
    _argumentos_mongorestore,
    _config_mongo,
    _identidad_postgres,
    _postgres_args,
)


def test_credenciales_postgres_no_se_incluyen_en_argumentos():
    argumentos, entorno = _postgres_args(
        "postgresql+asyncpg://nutri:clave-privada@db.example:5433/nutri?sslmode=require"
    )

    assert "clave-privada" not in " ".join(argumentos)
    assert entorno["PGPASSWORD"] == "clave-privada"
    assert entorno["PGSSLMODE"] == "require"


def test_identidad_postgres_normaliza_puerto_por_defecto():
    assert _identidad_postgres(
        "postgresql+asyncpg://nutri@db.example/nutri"
    ) == _identidad_postgres("postgresql+asyncpg://nutri@db.example:5432/nutri")


def test_configuracion_temporal_mongo_tiene_permisos_privados(tmp_path):
    uri = "mongodb://usuario:clave-privada@mongo.example:27017"

    ruta = _config_mongo(uri, tmp_path)

    assert stat.S_IMODE(ruta.stat().st_mode) == 0o600
    assert ruta.read_text(encoding="utf-8") == '{"uri": "mongodb://usuario:clave-privada@mongo.example:27017"}'


def test_restauracion_mongo_usa_la_raiz_del_dump_para_mapear_namespaces(tmp_path):
    argumentos = _argumentos_mongorestore(tmp_path, "origen", "restauracion")

    assert argumentos == [
        "--nsFrom",
        "origen.*",
        "--nsTo",
        "restauracion.*",
        "--stopOnError",
        str(tmp_path),
    ]
