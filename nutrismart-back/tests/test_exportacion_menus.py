"""Exportación de menús y planes asignados en CSV, XLSX y PDF (RF30)."""
import csv
import io

import pdfplumber
from openpyxl import load_workbook

from ayudantes import paciente_vinculado


def _alimento(nombre: str = "Arroz integral") -> dict:
    return {
        "nombre": nombre,
        "nombre_en": "Brown rice",
        "grupo_smae": "Cereales",
        "categoria_usda": "Cereal Grains and Pasta",
        "fuente": {"tipo": "propio", "id_externo": None, "dataset": None, "version": None},
        "porcion": {
            "cantidad_sugerida": 1,
            "unidad": "taza",
            "peso_bruto_g": 100,
            "peso_neto_g": 100,
        },
        "base_nutrimental": {"cantidad": 100, "unidad": "g"},
        "macronutrientes": {
            "energia_kcal": 360,
            "proteina_g": 7,
            "lipidos_g": 3,
            "hidratos_carbono_g": 76,
        },
        "lipidos": {
            "ag_saturados_g": 1,
            "ag_monoinsaturados_g": 1,
            "ag_poliinsaturados_g": 1,
            "colesterol_mg": 0,
        },
        "vitaminas": {
            "vitamina_a_mcg_rae": 1,
            "vitamina_b1_mg": 0.4,
            "vitamina_b2_mg": 0.1,
            "vitamina_b3_mg": 1,
            "vitamina_b5_mg": 0.5,
            "vitamina_b6_mg": 0.2,
            "folato_b9_mcg": 10,
            "vitamina_b12_mcg": 0,
            "vitamina_c_mg": 0,
            "vitamina_d_mcg": 0,
            "vitamina_e_mg": 0.2,
            "vitamina_k_mcg": 0,
        },
        "minerales": {
            "calcio_mg": 10,
            "hierro_mg": 1,
            "potasio_mg": 100,
            "sodio_mg": 5,
            "fosforo_mg": 80,
            "selenio_mcg": 2,
            "zinc_mg": 1,
        },
        "otros": {
            "agua_g": 10,
            "azucar_g": 0,
            "fibra_g": 3,
            "alcohol_g": 0,
        },
        "indices": {"carga_glicemica": 10},
        "extra": {},
    }


def _estructura(alimento_id: str) -> dict:
    return {
        "dias": [
            {
                "dia": dia,
                "comidas": [
                    {
                        "nombre": "Desayuno" if dia == 1 else "Comida",
                        "platillos": [
                            {
                                "nombre": f"Platillo del día {dia}",
                                "ingredientes": [
                                    {
                                        "alimento_id": alimento_id,
                                        "nombre": "Arroz",
                                        "peso_g": 50,
                                    }
                                ],
                            }
                        ],
                    }
                ],
            }
            for dia in (1, 2)
        ]
    }


async def _crear_plan_exportable(client, headers_nutriologo, paciente_id: str) -> tuple[str, str]:
    alimento = await client.post(
        "/api/v1/alimentos", headers=headers_nutriologo, json=_alimento()
    )
    assert alimento.status_code == 201, alimento.text

    menu = await client.post(
        "/api/v1/menus",
        headers=headers_nutriologo,
        json={
            "nombre": "Plan semanal de prueba",
            "descripcion": "Nota interna",
            "tipo": "semanal",
            "estructura": _estructura(alimento.json()["id"]),
        },
    )
    assert menu.status_code == 201, menu.text
    menu_id = menu.json()["id"]

    calculo = await client.post(
        f"/api/v1/menus/{menu_id}/calcular", headers=headers_nutriologo
    )
    assert calculo.status_code == 200, calculo.text

    asignacion = await client.post(
        f"/api/v1/menus/{menu_id}/asignar",
        headers=headers_nutriologo,
        json={"paciente_id": paciente_id, "fecha_inicio": "2026-11-16"},
    )
    assert asignacion.status_code == 201, asignacion.text
    return menu_id, asignacion.json()["id"]


async def test_exportar_menu_en_csv_xlsx_y_pdf(pg_mongo_client, pg_admin_headers):
    client = pg_mongo_client
    paciente, headers_nutriologo, _ = await paciente_vinculado(
        client, pg_admin_headers
    )
    menu_id, _ = await _crear_plan_exportable(
        client, headers_nutriologo, paciente["id"]
    )

    csv_resp = await client.get(
        f"/api/v1/menus/{menu_id}/exportar",
        headers=headers_nutriologo,
        params={"formato": "csv"},
    )
    assert csv_resp.status_code == 200, csv_resp.text
    assert csv_resp.headers["content-type"].startswith("text/csv")
    assert "attachment" in csv_resp.headers["content-disposition"]
    texto = csv_resp.content.decode("utf-8-sig")
    filas = list(csv.reader(io.StringIO(texto)))
    assert filas[0][:5] == ["Día", "Comida", "Platillo", "Alimento", "Peso (g)"]
    assert any("TOTAL DEL DÍA" in fila for fila in filas)
    assert any("TOTAL DEL MENÚ" in fila for fila in filas)
    assert any("Platillo del día 2" in fila for fila in filas)
    assert any("Arroz integral" in fila for fila in filas)

    xlsx_resp = await client.get(
        f"/api/v1/menus/{menu_id}/exportar",
        headers=headers_nutriologo,
        params={"formato": "xlsx"},
    )
    assert xlsx_resp.status_code == 200, xlsx_resp.text
    assert xlsx_resp.content.startswith(b"PK")
    assert "attachment" in xlsx_resp.headers["content-disposition"]
    libro = load_workbook(io.BytesIO(xlsx_resp.content), read_only=True)
    assert libro.sheetnames == ["Resumen", "Plan", "Cálculos"]
    hoja_plan = libro["Plan"]
    valores = [celda for fila in hoja_plan.iter_rows(values_only=True) for celda in fila]
    assert "Arroz integral" in valores
    assert "TOTAL DEL DÍA" in valores
    libro.close()

    pdf_resp = await client.get(
        f"/api/v1/menus/{menu_id}/exportar",
        headers=headers_nutriologo,
        params={"formato": "pdf"},
    )
    assert pdf_resp.status_code == 200, pdf_resp.text
    assert pdf_resp.content.startswith(b"%PDF")
    assert "inline" in pdf_resp.headers["content-disposition"]
    with pdfplumber.open(io.BytesIO(pdf_resp.content)) as pdf:
        assert len(pdf.pages) >= 1
        texto_pdf = "\n".join(page.extract_text() or "" for page in pdf.pages)
    assert "Plan semanal de prueba" in texto_pdf
    assert "Arroz integral" in texto_pdf
    assert "Día 1" in texto_pdf
    assert "Día 2" in texto_pdf


async def test_exportar_copia_asignada_para_nutriologo_y_paciente(
    pg_mongo_client, pg_admin_headers
):
    client = pg_mongo_client
    paciente, headers_nutriologo, headers_paciente = await paciente_vinculado(
        client, pg_admin_headers
    )
    _, asignacion_id = await _crear_plan_exportable(
        client, headers_nutriologo, paciente["id"]
    )

    nutricion = await client.get(
        f"/api/v1/pacientes/{paciente['id']}/menus/{asignacion_id}/exportar",
        headers=headers_nutriologo,
        params={"formato": "pdf"},
    )
    assert nutricion.status_code == 200, nutricion.text
    assert nutricion.content.startswith(b"%PDF")

    propio = await client.get(
        f"/api/v1/pacientes/me/menus/{asignacion_id}/exportar",
        headers=headers_paciente,
        params={"formato": "xlsx"},
    )
    assert propio.status_code == 200, propio.text
    assert propio.content.startswith(b"PK")

    ajeno = await client.get(
        f"/api/v1/menus/{asignacion_id}/exportar",
        headers=headers_paciente,
        params={"formato": "pdf"},
    )
    assert ajeno.status_code == 403


async def test_exportacion_valida_formato_y_propiedad(pg_mongo_client, pg_admin_headers):
    client = pg_mongo_client
    _, headers_nutriologo, _ = await paciente_vinculado(
        client, pg_admin_headers
    )

    formato_invalido = await client.get(
        "/api/v1/menus/00000000-0000-0000-0000-000000000001/exportar",
        headers=headers_nutriologo,
        params={"formato": "docx"},
    )
    assert formato_invalido.status_code == 422

    ajeno = await client.get(
        "/api/v1/pacientes/00000000-0000-0000-0000-000000000001/menus/"
        "00000000-0000-0000-0000-000000000002/exportar",
        headers=headers_nutriologo,
        params={"formato": "csv"},
    )
    assert ajeno.status_code == 404
