"""Seed idempotente del catálogo de analitos (RF15).

Uso:
    uv run python -m nutrismart_back.scripts.seed_analitos

Por cada analito: si la clave ya existe no se toca (idempotente, conserva
cualquier rango de referencia que el nutriólogo asesor capturó después).

Rangos: solo se SIEMBRA el rango *plausible* amplio para detectar errores de
captura (RNF17). `ref_min`/`ref_max` quedan en null:
PENDIENTE de validación por el nutriólogo asesor (no inventar valores clínicos).
"""
import asyncio

from sqlalchemy import select

from nutrismart_back.db.postgres import SessionLocal
from nutrismart_back.models.laboratorios import Analito

# (clave, nombre, unidad, plausible_min, plausible_max)
ANALITOS = [
    ("creatinina_serica", "Creatinina sérica", "mg/dL", 0.1, 30.0),
    ("urea", "Urea (BUN)", "mg/dL", 1.0, 200.0),
    ("potasio_serico", "Potasio sérico", "mEq/L", 1.0, 9.0),
    ("fosforo_serico", "Fósforo sérico", "mg/dL", 0.3, 25.0),
    ("sodio_serico", "Sodio sérico", "mEq/L", 100.0, 180.0),
    ("calcio_serico", "Calcio sérico total", "mg/dL", 3.0, 20.0),
    ("albumina_serica", "Albúmina sérica", "g/dL", 0.5, 7.0),
    ("glucosa_serica", "Glucosa sérica", "mg/dL", 2.0, 1500.0),
    ("hba1c", "Hemoglobina glucosilada (HbA1c)", "%", 2.0, 25.0),
    ("colesterol_total", "Colesterol total", "mg/dL", 20.0, 1200.0),
    ("colesterol_ldl", "Colesterol LDL", "mg/dL", 5.0, 1000.0),
    ("colesterol_hdl", "Colesterol HDL", "mg/dL", 2.0, 200.0),
    ("trigliceridos", "Triglicéridos", "mg/dL", 10.0, 5000.0),
    ("hemoglobina", "Hemoglobina", "g/dL", 1.0, 25.0),
    ("acido_urico", "Ácido úrico", "mg/dL", 0.1, 30.0),
]


async def sembrar() -> int:
    creados = 0
    async with SessionLocal() as session:
        for clave, nombre, unidad, plausible_min, plausible_max in ANALITOS:
            existe = await session.scalar(select(Analito).where(Analito.clave == clave))
            if existe is None:
                session.add(
                    Analito(
                        clave=clave,
                        nombre=nombre,
                        unidad=unidad,
                        plausible_min=plausible_min,
                        plausible_max=plausible_max,
                        activo=True,
                    )
                )
                creados += 1
        await session.commit()
    return creados


def main() -> None:
    creados = asyncio.run(sembrar())
    print(f"Seed de analitos: {creados} nuevos, {len(ANALITOS) - creados} ya existentes.")


if __name__ == "__main__":
    main()
