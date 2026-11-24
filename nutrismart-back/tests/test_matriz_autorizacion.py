"""Matriz explícita de política para todas las operaciones OpenAPI."""
from nutrismart_back.main import app

POLITICAS: dict[str, tuple[set[str], str]] = {
    "/api/v1/health": ({"GET"}, "publico"),
    "/api/v1/auth/registro/nutriologo": ({"POST"}, "publico"),
    "/api/v1/auth/registro/paciente": ({"POST"}, "publico"),
    "/api/v1/auth/login": ({"POST"}, "publico"),
    "/api/v1/auth/recuperar-contrasena": ({"POST"}, "publico"),
    "/api/v1/auth/restablecer-contrasena": ({"POST"}, "publico"),
    "/api/v1/auth/refresh": ({"POST"}, "refresh_token"),
    "/api/v1/auth/logout": ({"POST"}, "refresh_token"),
    "/api/v1/auth/me": ({"GET"}, "autenticado"),
    "/api/v1/auth/me/contrasena": ({"PUT"}, "autenticado"),
    "/api/v1/admin/nutriologos": ({"GET"}, "admin"),
    "/api/v1/admin/nutriologos/{nutriologo_id}": (
        {"GET", "PATCH", "DELETE"},
        "admin",
    ),
    "/api/v1/admin/nutriologos/{nutriologo_id}/aprobar": ({"POST"}, "admin"),
    "/api/v1/admin/nutriologos/{nutriologo_id}/rechazar": ({"POST"}, "admin"),
    "/api/v1/admin/nutriologos/{nutriologo_id}/suspender": ({"POST"}, "admin"),
    "/api/v1/admin/nutriologos/{nutriologo_id}/reactivar": ({"POST"}, "admin"),
    "/api/v1/admin/solicitudes": ({"GET"}, "admin"),
    "/api/v1/admin/solicitudes-cambio": ({"GET"}, "admin"),
    "/api/v1/admin/solicitudes-cambio/{solicitud_id}": ({"GET"}, "admin"),
    "/api/v1/admin/solicitudes-cambio/{solicitud_id}/aprobar": ({"POST"}, "admin"),
    "/api/v1/admin/solicitudes-cambio/{solicitud_id}/rechazar": ({"POST"}, "admin"),
    "/api/v1/invitaciones": ({"POST", "GET"}, "nutriologo"),
    "/api/v1/invitaciones/validar/{token}": ({"GET"}, "publico"),
    "/api/v1/invitaciones/{invitacion_id}": ({"DELETE"}, "nutriologo"),
    "/api/v1/nutriologo/perfil": ({"GET", "PATCH"}, "nutriologo"),
    "/api/v1/nutriologo/solicitudes-cambio": ({"POST", "GET"}, "nutriologo"),
    "/api/v1/nutriologo/solicitudes-cambio/{solicitud_id}": (
        {"GET", "DELETE"},
        "nutriologo",
    ),
    "/api/v1/pacientes/me/menus": ({"GET"}, "paciente"),
    "/api/v1/pacientes/me/menus/{asignacion_id}": ({"GET"}, "paciente"),
    "/api/v1/pacientes/me/menus/{asignacion_id}/exportar": ({"GET"}, "paciente"),
    "/api/v1/pacientes/{paciente_id}/menus": ({"GET"}, "nutriologo"),
    "/api/v1/pacientes/{paciente_id}/menus/{asignacion_id}/exportar": (
        {"GET"},
        "nutriologo",
    ),
    "/api/v1/pacientes": ({"GET"}, "nutriologo"),
    "/api/v1/pacientes/me": ({"GET", "PATCH"}, "paciente"),
    "/api/v1/pacientes/me/vinculo": ({"GET"}, "paciente"),
    "/api/v1/pacientes/me/vinculo/aceptar": ({"POST"}, "paciente"),
    "/api/v1/pacientes/me/consentimientos/aviso-vigente": ({"GET"}, "paciente"),
    "/api/v1/pacientes/me/consentimientos": ({"GET"}, "paciente"),
    "/api/v1/pacientes/me/consentimientos/{consentimiento_id}/revocar": (
        {"POST"},
        "paciente",
    ),
    "/api/v1/pacientes/me/vinculo/revocar": ({"POST"}, "paciente"),
    "/api/v1/pacientes/{paciente_id}": (
        {"GET", "PATCH", "DELETE"},
        "nutriologo",
    ),
    "/api/v1/analitos": ({"GET"}, "nutriologo_admin"),
    "/api/v1/pacientes/{paciente_id}/evolucion": ({"GET"}, "nutriologo"),
    "/api/v1/pacientes/{paciente_id}/restricciones": (
        {"GET", "POST"},
        "nutriologo",
    ),
    "/api/v1/pacientes/{paciente_id}/restricciones/{restriccion_id}": (
        {"PATCH", "DELETE"},
        "nutriologo",
    ),
    "/api/v1/pacientes/{paciente_id}/antropometria": (
        {"GET", "POST"},
        "nutriologo",
    ),
    "/api/v1/pacientes/{paciente_id}/antropometria/{registro_id}": (
        {"PATCH", "DELETE"},
        "nutriologo",
    ),
    "/api/v1/pacientes/{paciente_id}/laboratorios": (
        {"GET", "POST"},
        "nutriologo",
    ),
    "/api/v1/pacientes/{paciente_id}/laboratorios/{laboratorio_id}": (
        {"GET", "PATCH", "DELETE"},
        "nutriologo",
    ),
    "/api/v1/alimentos": ({"GET", "POST"}, "nutriologo_admin"),
    "/api/v1/alimentos/grupos": ({"GET"}, "nutriologo_admin"),
    "/api/v1/alimentos/{alimento_id}": (
        {"GET", "PATCH", "DELETE"},
        "nutriologo_admin",
    ),
    "/api/v1/comidas": ({"GET", "POST"}, "nutriologo"),
    "/api/v1/comidas/{comida_id}": ({"GET", "PATCH", "DELETE"}, "nutriologo"),
    "/api/v1/menus": ({"GET", "POST"}, "nutriologo"),
    "/api/v1/menus/generar": ({"POST"}, "nutriologo"),
    "/api/v1/menus/{menu_id}": ({"GET", "PATCH", "DELETE"}, "nutriologo"),
    "/api/v1/menus/{menu_id}/comidas": ({"POST"}, "nutriologo"),
    "/api/v1/menus/{menu_id}/comidas/{comida_id}": (
        {"PUT", "DELETE"},
        "nutriologo",
    ),
    "/api/v1/menus/{menu_id}/calcular": ({"POST"}, "nutriologo"),
    "/api/v1/menus/{menu_id}/ajustes": ({"PATCH"}, "nutriologo"),
    "/api/v1/menus/{menu_id}/evaluar": ({"POST"}, "nutriologo"),
    "/api/v1/menus/{menu_id}/asignar": ({"POST"}, "nutriologo"),
    "/api/v1/menus/{menu_id}/exportar": ({"GET"}, "nutriologo"),
    "/api/v1/importaciones/plantilla": ({"GET"}, "nutriologo"),
    "/api/v1/importaciones": ({"GET", "POST"}, "nutriologo"),
    "/api/v1/importaciones/{importacion_id}": ({"GET"}, "nutriologo"),
    "/api/v1/calculos/preview": ({"POST"}, "nutriologo"),
    "/api/v1/asistente/conversaciones": ({"GET", "POST"}, "nutriologo"),
    "/api/v1/asistente/conversaciones/{conversacion_id}": (
        {"GET", "DELETE"},
        "nutriologo",
    ),
    "/api/v1/asistente/conversaciones/{conversacion_id}/mensajes": (
        {"POST"},
        "nutriologo",
    ),
    "/api/v1/asistente/propuestas": ({"GET"}, "nutriologo"),
    "/api/v1/asistente/propuestas/{propuesta_id}": ({"GET"}, "nutriologo"),
    "/api/v1/asistente/propuestas/{propuesta_id}/aceptar": (
        {"POST"},
        "nutriologo",
    ),
    "/api/v1/asistente/propuestas/{propuesta_id}/rechazar": (
        {"POST"},
        "nutriologo",
    ),
    "/api/v1/asistente/memoria": ({"GET", "POST"}, "nutriologo"),
    "/api/v1/asistente/memoria/{memoria_id}": ({"PUT", "DELETE"}, "nutriologo"),
}


def test_todas_las_operaciones_openapi_tienen_politica_explicita() -> None:
    operaciones_openapi = {
        (ruta, metodo.upper()): operacion
        for ruta, metodos in app.openapi()["paths"].items()
        for metodo, operacion in metodos.items()
        if metodo.lower() in {"get", "post", "put", "patch", "delete"}
    }
    operaciones_matriz = {
        (ruta, metodo)
        for ruta, (metodos, _) in POLITICAS.items()
        for metodo in metodos
    }

    assert set(operaciones_openapi) == set(operaciones_matriz), (
        "Actualiza POLITICAS para cada operación nueva o retirada del OpenAPI"
    )
    for (ruta, metodo), operacion in operaciones_openapi.items():
        politica = POLITICAS[ruta][1]
        requiere_bearer = politica not in {"publico", "refresh_token"}
        assert bool(operacion.get("security")) is requiere_bearer, (
            f"{metodo} {ruta}: política {politica} no coincide con OpenAPI"
        )
