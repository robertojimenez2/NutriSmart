"""Valida filas SMAE en cuarentena y activa las que pasan la revisión automática.

La extracción OCR del SMAE pierde puntos decimales y ocasionalmente mezcla
columnas. Este validador reconstruye los valores por 100 g desde los valores
originales por porción, prueba escalas decimales razonables para energía y
macronutrientes, exige coherencia energética de Atwater y rangos plausibles, y
solo entonces activa el alimento.

Las filas activadas por este script quedan marcadas con
``extra.validacion_automatica = true`` y ``extra.requiere_revision = true``:
siguen siendo datos provisionales y no sustituyen la revisión clínica contra el
PDF del SMAE.
"""

from __future__ import annotations

import argparse
import asyncio
import math
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from pymongo.asynchronous.database import AsyncDatabase

from nutrismart_back.db.mongo import db
from nutrismart_back.scripts.importar_smae import LIMITES_100G, MAPEO_NUTRIMENTOS

CONFIANZA_MINIMA = 60.0
TOLERANCIA_RELATIVA = 0.30
TOLERANCIA_ABSOLUTA_KCAL = 10.0
ESCALAS = (1.0, 0.1, 0.01)
RUTA_ENERGIA = "macronutrientes.energia_kcal"
RUTAS_MACROS = (
    "macronutrientes.proteina_g",
    "macronutrientes.lipidos_g",
    "macronutrientes.hidratos_carbono_g",
)
COLUMNA_POR_RUTA = {ruta: columna for columna, ruta in MAPEO_NUTRIMENTOS.items()}
MOTIVO_ACTIVACION = (
    "Validación automática con corrección heurística de decimales OCR; "
    "requiere revisión clínica contra el PDF del SMAE."
)


@dataclass
class Correccion:
    campo: str
    escala: float
    original: float
    corregido: float


@dataclass
class ResultadoValidacion:
    valido: bool
    motivos: list[str] = field(default_factory=list)
    peso_g: float | None = None
    peso_origen: str = ""
    confianza: float = 0.0
    error_atwater: float | None = None
    nutrimentos: dict[str, float | None] = field(default_factory=dict)
    correcciones: list[Correccion] = field(default_factory=list)
    omitidos: list[str] = field(default_factory=list)


def _numero(valor: Any) -> float | None:
    if valor is None or isinstance(valor, bool):
        return None
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(numero):
        return None
    return numero


def _peso_usado(documento: dict[str, Any]) -> tuple[float | None, str, float | None]:
    porcion = documento.get("porcion") or {}
    bruto = _numero(porcion.get("peso_bruto_g"))
    neto = _numero(porcion.get("peso_neto_g"))
    if neto is not None and neto > 0:
        if bruto is not None and bruto > 0 and neto < bruto * 0.5:
            return bruto, "bruto_por_neto_bajo", neto
        return neto, "neto", neto
    if bruto is not None and bruto > 0:
        return bruto, "bruto", None
    return None, "sin_peso", None


def _escalas(valor: float | None) -> tuple[float, ...]:
    if valor is None:
        return ()
    if valor == 0 or not float(valor).is_integer():
        return (1.0,)
    return ESCALAS


def _mejor_ajuste(
    valores: dict[str, Any],
    peso_g: float,
    *,
    tolerancia_relativa: float,
) -> tuple[float, float, float, float, float, float, float] | None:
    energia = _numero(valores.get("energia_kcal"))
    proteina = _numero(valores.get("proteina_g"))
    lipidos = _numero(valores.get("lipidos_g"))
    hidratos = _numero(valores.get("hidratos_carbono_g"))
    if (
        energia is None
        or proteina is None
        or lipidos is None
        or hidratos is None
    ):
        return None

    energia_100g = energia * 100 / peso_g
    if not (0 <= energia_100g <= 900):
        return None

    candidatos_macros: list[list[tuple[float, float]]] = []
    for valor in (proteina, lipidos, hidratos):
        candidatos: list[tuple[float, float]] = []
        for escala in _escalas(valor):
            convertido = valor * escala * 100 / peso_g
            if 0 <= convertido <= 100:
                candidatos.append((convertido, escala))
        if not candidatos:
            return None
        candidatos_macros.append(candidatos)

    mejor: tuple[
        float,
        float,
        float,
        float,
        float,
        float,
        float,
        float,
        float,
        float,
    ] | None = None
    for proteina_100g, escala_proteina in candidatos_macros[0]:
        for lipidos_100g, escala_lipidos in candidatos_macros[1]:
            for hidratos_100g, escala_hidratos in candidatos_macros[2]:
                if proteina_100g + lipidos_100g + hidratos_100g > 100.5:
                    continue
                calculada = (
                    4 * proteina_100g
                    + 9 * lipidos_100g
                    + 4 * hidratos_100g
                )
                error = abs(calculada - energia_100g)
                tolerancia = max(
                    TOLERANCIA_ABSOLUTA_KCAL,
                    tolerancia_relativa * max(energia_100g, calculada),
                )
                if error > tolerancia:
                    continue
                escalas = (escala_proteina, escala_lipidos, escala_hidratos)
                costo = sum(abs(math.log10(escala)) for escala in escalas)
                comun = len(set(escalas)) == 1
                candidato = (
                    0.0 if comun else 1.0,
                    costo,
                    error / max(energia_100g, 1),
                    escala_proteina,
                    escala_lipidos,
                    escala_hidratos,
                    energia_100g,
                    proteina_100g,
                    lipidos_100g,
                    hidratos_100g,
                )
                if mejor is None or candidato[:3] < mejor[:3]:
                    mejor = candidato
    if mejor is None:
        return None
    return mejor[3:]


def _corregir_opcional(
    valor: float | None,
    ruta: str,
    peso_g: float,
    *,
    omitidos: list[str],
) -> tuple[float | None, Correccion | None]:
    if valor is None:
        return None, None
    minimo, maximo = LIMITES_100G[ruta]
    candidatos: list[tuple[float, float, float]] = []
    for escala in _escalas(valor):
        convertido = valor * escala * 100 / peso_g
        if minimo <= convertido <= maximo:
            candidatos.append((abs(math.log10(escala)), convertido, escala))
    if not candidatos:
        omitidos.append(ruta)
        return None, None
    candidatos.sort()
    _, convertido, escala = candidatos[0]
    correccion = (
        Correccion(ruta, escala, valor, convertido) if escala != 1.0 else None
    )
    return convertido, correccion


def _limites_cruzados(
    nutrimentos: dict[str, float | None], omitidos: list[str]
) -> None:
    lipidos = nutrimentos.get("macronutrientes.lipidos_g")
    if lipidos is not None:
        for ruta in (
            "lipidos.ag_saturados_g",
            "lipidos.ag_monoinsaturados_g",
            "lipidos.ag_poliinsaturados_g",
        ):
            valor = nutrimentos.get(ruta)
            if valor is not None and valor > lipidos + 0.5:
                nutrimentos[ruta] = None
                omitidos.append(ruta)
    hidratos = nutrimentos.get("macronutrientes.hidratos_carbono_g")
    if hidratos is not None:
        for ruta in ("otros.azucar_g", "otros.fibra_g"):
            valor = nutrimentos.get(ruta)
            if valor is not None and valor > hidratos + 0.5:
                nutrimentos[ruta] = None
                omitidos.append(ruta)


def evaluar_documento(
    documento: dict[str, Any],
    *,
    confianza_minima: float = CONFIANZA_MINIMA,
    tolerancia_relativa: float = TOLERANCIA_RELATIVA,
) -> ResultadoValidacion:
    extra = documento.get("extra") or {}
    valores = extra.get("valores_porcion") or {}
    resultado = ResultadoValidacion(valido=False)
    resultado.confianza = _numero(extra.get("confianza_ocr")) or 0.0

    nombre = str(documento.get("nombre") or "").strip()
    if not nombre:
        resultado.motivos.append("nombre vacío")
        return resultado
    if resultado.confianza < confianza_minima:
        resultado.motivos.append(
            f"confianza OCR {resultado.confianza:.1f} menor que {confianza_minima:.1f}"
        )
        return resultado

    peso, origen, peso_neto_original = _peso_usado(documento)
    resultado.peso_g = peso
    resultado.peso_origen = origen
    if peso is None:
        resultado.motivos.append("sin peso neto ni bruto válido")
        return resultado
    ajuste = _mejor_ajuste(
        valores, peso, tolerancia_relativa=tolerancia_relativa
    )
    if ajuste is None:
        resultado.motivos.append(
            "sin combinación consistente de energía y macronutrientes"
        )
        return resultado

    (
        escala_proteina,
        escala_lipidos,
        escala_hidratos,
        energia_100g,
        proteina_100g,
        lipidos_100g,
        hidratos_100g,
    ) = ajuste
    resultado.error_atwater = abs(
        4 * proteina_100g + 9 * lipidos_100g + 4 * hidratos_100g - energia_100g
    ) / max(energia_100g, 1)

    corregidos = {
        RUTA_ENERGIA: energia_100g,
        "macronutrientes.proteina_g": proteina_100g,
        "macronutrientes.lipidos_g": lipidos_100g,
        "macronutrientes.hidratos_carbono_g": hidratos_100g,
    }
    escalas_core = {
        "macronutrientes.proteina_g": escala_proteina,
        "macronutrientes.lipidos_g": escala_lipidos,
        "macronutrientes.hidratos_carbono_g": escala_hidratos,
    }
    for ruta, escala in escalas_core.items():
        original = _numero(valores.get(COLUMNA_POR_RUTA[ruta]))
        if escala != 1.0 and original is not None:
            resultado.correcciones.append(
                Correccion(ruta, escala, original, corregidos[ruta] or 0.0)
            )

    for ruta in MAPEO_NUTRIMENTOS.values():
        if ruta in corregidos:
            resultado.nutrimentos[ruta] = corregidos[ruta]
            continue
        original = _numero(valores.get(COLUMNA_POR_RUTA[ruta]))
        corregido, correccion = _corregir_opcional(
            original, ruta, peso, omitidos=resultado.omitidos
        )
        resultado.nutrimentos[ruta] = corregido
        if correccion is not None:
            resultado.correcciones.append(correccion)

    _limites_cruzados(resultado.nutrimentos, resultado.omitidos)
    resultado.valido = True
    return resultado


def _cambios_para_activar(
    documento: dict[str, Any],
    resultado: ResultadoValidacion,
    ahora: datetime,
) -> dict[str, Any]:
    cambios: dict[str, Any] = {
        "estado": "activo",
        "extra.validacion_automatica": True,
        "extra.validado_en": ahora,
        "extra.requiere_revision": True,
        "extra.motivo_activacion": MOTIVO_ACTIVACION,
        "extra.confianza_ocr": resultado.confianza,
        "extra.error_atwater_rel": resultado.error_atwater,
        "extra.correcciones_decimales": [
            {
                "campo": correccion.campo,
                "escala": correccion.escala,
                "original": correccion.original,
                "corregido": correccion.corregido,
            }
            for correccion in resultado.correcciones
        ],
        "extra.omitidos_validacion": resultado.omitidos,
        "extra.valores_100g_validados": {
            ruta.replace(".", "_"): valor
            for ruta, valor in resultado.nutrimentos.items()
        },
        "auditoria.actualizado_en": ahora,
    }
    if resultado.peso_origen == "bruto":
        cambios["porcion.peso_neto_g"] = resultado.peso_g
        cambios["extra.peso_neto_asumido_de_bruto"] = True
    elif resultado.peso_origen == "bruto_por_neto_bajo":
        cambios["porcion.peso_neto_g"] = resultado.peso_g
        cambios["extra.peso_neto_corregido_de_bruto"] = True
        cambios["extra.peso_neto_original_g"] = _numero(
            (documento.get("porcion") or {}).get("peso_neto_g")
        )
    for ruta, valor in resultado.nutrimentos.items():
        cambios[ruta] = valor
    return cambios


async def validar_y_activar(
    *,
    database: AsyncDatabase | None = None,
    dry_run: bool = False,
    confianza_minima: float = CONFIANZA_MINIMA,
    tolerancia_relativa: float = TOLERANCIA_RELATIVA,
) -> dict[str, Any]:
    if database is None:
        database = db
    coleccion = database["alimentos"]
    ahora = datetime.now(timezone.utc)
    activados = 0
    no_validos = 0
    motivos: dict[str, int] = {}
    async for documento in coleccion.find(
        {"fuente.tipo": "smae", "estado": "inactivo"}
    ):
        resultado = evaluar_documento(
            documento,
            confianza_minima=confianza_minima,
            tolerancia_relativa=tolerancia_relativa,
        )
        if not resultado.valido:
            no_validos += 1
            for motivo in resultado.motivos:
                categoria = (
                    "confianza OCR menor que el mínimo"
                    if motivo.startswith("confianza OCR")
                    else motivo
                )
                motivos[categoria] = motivos.get(categoria, 0) + 1
            continue
        if dry_run:
            activados += 1
            continue
        cambios = _cambios_para_activar(documento, resultado, ahora)
        actualizacion = await coleccion.update_one(
            {"_id": documento["_id"], "estado": "inactivo"},
            {
                "$set": cambios,
                "$unset": {"extra.motivo_inactivo": ""},
                "$inc": {"auditoria.version": 1},
            },
        )
        if actualizacion.modified_count:
            activados += 1
    return {
        "activados": activados,
        "no_validos": no_validos,
        "motivos": motivos,
        "dry_run": dry_run,
    }


async def _main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dry-run", action="store_true", help="Informa sin escribir en MongoDB"
    )
    parser.add_argument(
        "--confianza-minima",
        type=float,
        default=CONFIANZA_MINIMA,
        help="Confianza OCR mínima para activar (por defecto 60)",
    )
    parser.add_argument(
        "--tolerancia",
        type=float,
        default=TOLERANCIA_RELATIVA,
        help="Tolerancia relativa de coherencia energética (por defecto 0.30)",
    )
    argumentos = parser.parse_args()
    resultado = await validar_y_activar(
        dry_run=argumentos.dry_run,
        confianza_minima=argumentos.confianza_minima,
        tolerancia_relativa=argumentos.tolerancia,
    )
    modo = "dry-run" if argumentos.dry_run else "activación"
    print(
        f"{modo}: {resultado['activados']} activados, "
        f"{resultado['no_validos']} no válidos."
    )
    for motivo, cantidad in sorted(
        resultado["motivos"].items(), key=lambda item: (-item[1], item[0])
    ):
        print(f"  {cantidad}: {motivo}")


if __name__ == "__main__":
    asyncio.run(_main())
