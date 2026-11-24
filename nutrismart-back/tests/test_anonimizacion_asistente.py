"""Anonimización de texto libre para el asistente (RNF13)."""
from nutrismart_back.domain.asistente.anonimizacion import (
    anonimizar,
    identificadores_de_paciente,
)


def test_reemplaza_identificadores_y_respeta_subcadenas():
    identificadores = identificadores_de_paciente(
        nombre="Ana",
        apellidos="López",
        correo="ana@example.com",
        telefono="5555555555",
    )
    texto = (
        "ANA LÓPEZ y Ana López; escribe a ana@example.com o llama al "
        "555 555 5555. La banana no es un nombre."
    )
    salida = anonimizar(texto, identificadores)
    assert "ANA LÓPEZ" not in salida
    assert "Ana López" not in salida
    assert "ana@example.com" not in salida
    assert "555 555 5555" not in salida
    assert salida.count("[paciente]") == 2
    assert "[correo]" in salida
    assert "[teléfono]" in salida
    assert "banana" in salida


def test_no_requiere_paciente_para_limpiar_correo_y_telefono():
    salida = anonimizar(
        "Contacto: persona@example.com, +52 55 1234 5678",
        [],
    )
    assert "persona@example.com" not in salida
    assert "55 1234 5678" not in salida
    assert "[correo]" in salida
    assert "[teléfono]" in salida
