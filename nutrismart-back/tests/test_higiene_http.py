"""Pruebas de límites y cabeceras HTTP."""
from datetime import date

from httpx import ASGITransport, AsyncClient

from ayudantes import paciente_vinculado
from nutrismart_back.main import app


async def test_cuerpo_superior_al_limite_responde_413_con_cabeceras_seguras():
    transporte = ASGITransport(app=app)
    async with AsyncClient(transport=transporte, base_url="http://test") as client:
        respuesta = await client.post(
            "/api/v1/auth/login",
            content=b"x" * (1_048_576 + 1),
            headers={"content-type": "application/json"},
        )

    assert respuesta.status_code == 413
    assert respuesta.json() == {
        "detail": "El cuerpo de la solicitud supera el tamaño permitido"
    }
    assert respuesta.headers["x-content-type-options"] == "nosniff"
    assert respuesta.headers["x-frame-options"] == "DENY"
    assert respuesta.headers["referrer-policy"] == "no-referrer"
    assert respuesta.headers["permissions-policy"] == (
        "camera=(), microphone=(), geolocation=()"
    )


async def test_cors_solo_permite_origen_configurado():
    transporte = ASGITransport(app=app)
    async with AsyncClient(transport=transporte, base_url="http://test") as client:
        permitido = await client.options(
            "/api/v1/health",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
            },
        )
        rechazado = await client.options(
            "/api/v1/health",
            headers={
                "Origin": "https://origen-no-configurado.example",
                "Access-Control-Request-Method": "GET",
            },
        )

    assert permitido.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "access-control-allow-origin" not in rechazado.headers


async def test_error_500_no_expone_traza_al_cliente():
    async def provocar_error():
        raise RuntimeError("error interno de prueba")

    app.add_api_route(
        "/_prueba_error_interno",
        provocar_error,
        methods=["GET"],
        include_in_schema=False,
    )
    ruta = next(
        route
        for route in app.router.routes
        if getattr(route, "path", None) == "/_prueba_error_interno"
    )
    transporte = ASGITransport(app=app, raise_app_exceptions=False)
    try:
        async with AsyncClient(transport=transporte, base_url="http://test") as client:
            respuesta = await client.get("/_prueba_error_interno")
    finally:
        app.router.routes.remove(ruta)

    assert respuesta.status_code == 500
    assert "Traceback" not in respuesta.text
    assert "error interno de prueba" not in respuesta.text


async def test_registro_login_y_evento_clinico_no_registran_datos_sensibles(
    pg_client, pg_admin_headers, caplog
):
    caplog.set_level("DEBUG")
    paciente, nutriologo_headers, paciente_headers = await paciente_vinculado(
        pg_client,
        pg_admin_headers,
        correo_nutriologo="registro-secreto@test.mx",
        correo_paciente="paciente-secreto@test.mx",
    )
    respuesta = await pg_client.post(
        f"/api/v1/pacientes/{paciente['id']}/antropometria",
        headers=nutriologo_headers,
        json={
            "fecha": date.today().isoformat(),
            "peso_kg": 76.43,
            "talla_cm": 173.27,
        },
    )
    assert respuesta.status_code == 201, respuesta.text

    registros_sensibles = (
        "registro-secreto@test.mx",
        "paciente-secreto@test.mx",
        "Nutri1234",
        "Paciente1234",
        "Pepito",
        "Pérez",
        "76.43",
        "173.27",
        nutriologo_headers["Authorization"],
        paciente_headers["Authorization"],
    )
    for valor in registros_sensibles:
        assert valor not in caplog.text
