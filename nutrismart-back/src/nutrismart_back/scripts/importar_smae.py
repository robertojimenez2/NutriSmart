"""Importa a MongoDB las tablas del SMAE extraídas por OCR, en cuarentena."""
import argparse
import asyncio
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
from pymongo.asynchronous.database import AsyncDatabase

from nutrismart_back.db.mongo import db
from nutrismart_back.repositories.alimentos import AlimentoRepository
from nutrismart_back.schemas.alimentos import (
    AlimentoDocumento,
    Auditoria,
    BaseNutrimental,
    Fuente,
    Indices,
    Lipidos,
    Macronutrientes,
    Minerales,
    Otros,
    Porcion,
    Vitaminas,
)
from nutrismart_back.scripts.crear_coleccion_alimentos import configurar_coleccion

ARCHIVO_POR_DEFECTO = Path("data/processed/smae_pasada_1_limpio.xlsx")
DATASET_SMAE = "Sistema Mexicano de Alimentos Equivalentes (SMAE)"
VERSION_SMAE = "5a edición 2.0 (2024)"
AUTORES_SMAE = "Ana Bertha Pérez Lizaur; Berenice Palacios González"
CONFIANZA_MINIMA = 60.0
PESO_MAXIMO_G = 5000.0
CANTIDAD_MAXIMA = 10000.0

COLUMNAS_OBLIGATORIAS = {"pagina_pdf", "alimento", "energia_kcal"}

MAPEO_NUTRIMENTOS: dict[str, str] = {
    "energia_kcal": "macronutrientes.energia_kcal",
    "proteina_g": "macronutrientes.proteina_g",
    "lipidos_g": "macronutrientes.lipidos_g",
    "hidratos_carbono_g": "macronutrientes.hidratos_carbono_g",
    "ag_saturados_g": "lipidos.ag_saturados_g",
    "ag_monoinsaturados_g": "lipidos.ag_monoinsaturados_g",
    "ag_poliinsaturados_g": "lipidos.ag_poliinsaturados_g",
    "colesterol_mg": "lipidos.colesterol_mg",
    "vitamina_a_mg_re": "vitaminas.vitamina_a_mcg_rae",
    "vitamina_c_mg": "vitaminas.vitamina_c_mg",
    "folato_mg": "vitaminas.folato_b9_mcg",
    "calcio_mg": "minerales.calcio_mg",
    "hierro_mg": "minerales.hierro_mg",
    "potasio_mg": "minerales.potasio_mg",
    "sodio_mg": "minerales.sodio_mg",
    "fosforo_mg": "minerales.fosforo_mg",
    "azucar_g": "otros.azucar_g",
    "fibra_g": "otros.fibra_g",
    "etanol_g": "otros.alcohol_g",
    "carga_glicemica": "indices.carga_glicemica",
}

LIMITES_100G: dict[str, tuple[float, float]] = {
    "macronutrientes.energia_kcal": (0.0, 900.0),
    "macronutrientes.proteina_g": (0.0, 100.0),
    "macronutrientes.lipidos_g": (0.0, 100.0),
    "macronutrientes.hidratos_carbono_g": (0.0, 100.0),
    "lipidos.ag_saturados_g": (0.0, 100.0),
    "lipidos.ag_monoinsaturados_g": (0.0, 100.0),
    "lipidos.ag_poliinsaturados_g": (0.0, 100.0),
    "lipidos.colesterol_mg": (0.0, 5000.0),
    "vitaminas.vitamina_a_mcg_rae": (0.0, 100000.0),
    "vitaminas.vitamina_c_mg": (0.0, 5000.0),
    "vitaminas.folato_b9_mcg": (0.0, 10000.0),
    "minerales.calcio_mg": (0.0, 5000.0),
    "minerales.hierro_mg": (0.0, 500.0),
    "minerales.potasio_mg": (0.0, 10000.0),
    "minerales.sodio_mg": (0.0, 10000.0),
    "minerales.fosforo_mg": (0.0, 5000.0),
    "otros.azucar_g": (0.0, 100.0),
    "otros.fibra_g": (0.0, 100.0),
    "otros.alcohol_g": (0.0, 100.0),
    "indices.carga_glicemica": (0.0, 500.0),
}

_FRACCION_MIXTA = re.compile(r"^(\d+)\s+(\d+)/(\d+)$")
_FRACCION_SIMPLE = re.compile(r"^(\d+)/(\d+)$")
_SIN_NOMBRE = {"", "nan", "none", "nd"}


@dataclass
class InformeImportacion:
    documentos: list[AlimentoDocumento] = field(default_factory=list)
    advertencias: list[str] = field(default_factory=list)
    valores_ignorados: set[tuple[str, str]] = field(default_factory=set)
    omitidas: int = 0


def _normalizar_columna(valor: Any) -> str:
    return str(valor).strip().lower().replace(" ", "_")


def _leer_hoja(archivo: Path) -> pd.DataFrame:
    hojas = pd.read_excel(archivo, sheet_name=None, header=None)
    for hoja in hojas.values():
        for posicion, (_, fila) in enumerate(hoja.iterrows()):
            nombres = {_normalizar_columna(valor) for valor in fila.tolist()}
            if COLUMNAS_OBLIGATORIAS <= nombres:
                datos = hoja.iloc[posicion + 1 :].copy()
                datos.columns = [
                    _normalizar_columna(valor) for valor in fila.tolist()
                ]
                return datos.reset_index(drop=True)
    raise ValueError("El archivo no contiene una hoja reconocible del SMAE")


def _texto(valor: Any) -> str:
    if valor is None:
        return ""
    try:
        if pd.isna(valor):
            return ""
    except (TypeError, ValueError):
        pass
    texto = str(valor).strip()
    if texto.lower() in _SIN_NOMBRE:
        return ""
    return re.sub(r"\s+", " ", texto).strip()


def _limpiar_numero(texto: str) -> str:
    return texto.strip().strip("()[]{}|\\!¡?¿“”\"'.,;: ").replace(",", ".")


def _numero(
    valor: Any, *, columna: str, informe: InformeImportacion
) -> float | None:
    if valor is None:
        return None
    if isinstance(valor, float) and pd.isna(valor):
        return None
    if isinstance(valor, str):
        texto = _limpiar_numero(valor)
        if not texto or texto.upper() in {"ND", "NAN", "NONE", "-"}:
            return None
        mixta = _FRACCION_MIXTA.fullmatch(texto)
        if mixta is not None:
            entero, numerador, denominador = mixta.groups()
            if int(denominador) == 0:
                informe.valores_ignorados.add((columna, valor))
                return None
            return int(entero) + int(numerador) / int(denominador)
        simple = _FRACCION_SIMPLE.fullmatch(texto)
        if simple is not None:
            numerador, denominador = simple.groups()
            if int(denominador) == 0:
                informe.valores_ignorados.add((columna, valor))
                return None
            if len(numerador) > 1 and denominador in {"2", "3", "4", "8"}:
                return int(numerador[:-1]) + int(numerador[-1]) / int(denominador)
            return int(numerador) / int(denominador)
        try:
            numero = float(texto)
        except ValueError:
            informe.valores_ignorados.add((columna, valor))
            return None
    else:
        try:
            numero = float(valor)
        except (TypeError, ValueError):
            informe.valores_ignorados.add((columna, str(valor)))
            return None
    if pd.isna(numero):
        return None
    if numero < 0:
        informe.valores_ignorados.add((columna, str(valor)))
        return None
    return numero


def _entero(valor: Any) -> int:
    try:
        return int(float(str(valor).strip()))
    except (TypeError, ValueError, OverflowError):
        return 0


def _nombre(valor: Any) -> str:
    nombre = _texto(valor)
    nombre = re.sub(r"^[=+@\s]+", "", nombre)
    nombre = re.sub(r"^\d+\s+(?=[A-Za-zÁÉÍÓÚÜÑáéíóúüñ])", "", nombre)
    nombre = nombre.strip(" -—–|")
    nombre = re.sub(r"\s+", " ", nombre).strip()
    return nombre[:200]


def _unidad(valor: Any) -> str:
    unidad = _texto(valor).strip(" -—–|")
    if not unidad:
        return "pendiente"
    return unidad[:30]


def _peso(
    valor: Any, *, columna: str, informe: InformeImportacion
) -> float | None:
    peso = _numero(valor, columna=columna, informe=informe)
    if peso is None or peso <= 0 or peso > PESO_MAXIMO_G:
        if peso is not None:
            informe.valores_ignorados.add((columna, str(valor)))
        return None
    return peso


def _cantidad(valor: Any, *, informe: InformeImportacion) -> float | None:
    cantidad = _numero(valor, columna="cantidad_sugerida", informe=informe)
    if cantidad is None or cantidad > CANTIDAD_MAXIMA:
        return None
    return cantidad


def _anidar_valor(destino: dict[str, Any], ruta: str, valor: float | None) -> None:
    grupo, campo = ruta.split(".", 1)
    destino[grupo][campo] = valor


def _obtener_valor(destino: dict[str, Any], ruta: str) -> float | None:
    grupo, campo = ruta.split(".", 1)
    return destino[grupo][campo]


def _nutrimentos_base() -> dict[str, dict[str, float | None]]:
    return {
        "macronutrientes": {campo: None for campo in Macronutrientes.model_fields},
        "lipidos": {campo: None for campo in Lipidos.model_fields},
        "vitaminas": {campo: None for campo in Vitaminas.model_fields},
        "minerales": {campo: None for campo in Minerales.model_fields},
        "otros": {campo: None for campo in Otros.model_fields},
        "indices": {campo: None for campo in Indices.model_fields},
    }


def _convertir_100g(valor: float | None, peso_g: float | None) -> float | None:
    if valor is None or peso_g is None:
        return None
    return valor * 100 / peso_g


def _fuera_de_rango(
    nutrimentos: dict[str, dict[str, float | None]]
) -> list[dict[str, object]]:
    fuera: list[dict[str, object]] = []
    for ruta, (minimo, maximo) in LIMITES_100G.items():
        valor = _obtener_valor(nutrimentos, ruta)
        if valor is not None and not (minimo <= valor <= maximo):
            fuera.append({"campo": ruta, "valor": valor, "maximo": maximo})
    lipidos = nutrimentos["macronutrientes"]["lipidos_g"]
    if lipidos is not None:
        for campo in (
            "ag_saturados_g",
            "ag_monoinsaturados_g",
            "ag_poliinsaturados_g",
        ):
            valor = nutrimentos["lipidos"][campo]
            if valor is not None and valor > lipidos + 0.5:
                fuera.append(
                    {"campo": f"lipidos.{campo}", "valor": valor, "maximo": lipidos}
                )
    hidratos = nutrimentos["macronutrientes"]["hidratos_carbono_g"]
    if hidratos is not None:
        for campo in ("azucar_g", "fibra_g"):
            valor = nutrimentos["otros"][campo]
            if valor is not None and valor > hidratos + 0.5:
                fuera.append(
                    {"campo": f"otros.{campo}", "valor": valor, "maximo": hidratos}
                )
    return fuera


def analizar_archivo(
    archivo: Path, *, confianza_minima: float = CONFIANZA_MINIMA
) -> InformeImportacion:
    datos = _leer_hoja(archivo)
    informe = InformeImportacion()
    ahora = datetime.now(timezone.utc)
    ids_vistos: set[str] = set()

    for posicion, (_, fila) in enumerate(datos.iterrows(), start=2):
        nombre = _nombre(fila.get("alimento"))
        if not nombre:
            informe.omitidas += 1
            continue
        pagina = _entero(fila.get("pagina_pdf"))
        id_externo = f"smae-2024-p{pagina:03d}-f{posicion:04d}"
        if id_externo in ids_vistos:
            informe.advertencias.append(
                f"Alimento omitido: id externo duplicado {id_externo} ({nombre})."
            )
            continue
        ids_vistos.add(id_externo)

        confianza = _numero(
            fila.get("confianza_ocr"), columna="confianza_ocr", informe=informe
        )
        confianza = min(max(confianza or 0.0, 0.0), 100.0)
        peso_bruto = _peso(
            fila.get("peso_bruto_g"), columna="peso_bruto_g", informe=informe
        )
        peso_neto = _peso(
            fila.get("peso_neto_g"), columna="peso_neto_g", informe=informe
        )
        peso_conversion = peso_neto or peso_bruto
        asumido_de_bruto = peso_neto is None and peso_bruto is not None
        cantidad = _cantidad(fila.get("cantidad_sugerida"), informe=informe)

        nutrimentos = _nutrimentos_base()
        valores_porcion: dict[str, float | None] = {}
        for columna, ruta in MAPEO_NUTRIMENTOS.items():
            valor = _numero(fila.get(columna), columna=columna, informe=informe)
            valores_porcion[columna] = valor
            _anidar_valor(
                nutrimentos, ruta, _convertir_100g(valor, peso_conversion)
            )

        indice_glicemico = _numero(
            fila.get("indice_glicemico"),
            columna="indice_glicemico",
            informe=informe,
        )
        fuera_de_rango = _fuera_de_rango(nutrimentos)
        for descartado in fuera_de_rango:
            _anidar_valor(nutrimentos, str(descartado["campo"]), None)

        motivos = [
            "importación en cuarentena: los valores provienen de OCR y requieren "
            "validación clínica antes de activarse"
        ]
        if confianza < confianza_minima:
            motivos.append(
                f"confianza OCR {confianza:.1f} menor que {confianza_minima:.1f}"
            )
        if peso_conversion is None:
            motivos.append("sin peso neto ni bruto válido para convertir a 100 g")
        elif asumido_de_bruto:
            motivos.append("peso neto ausente; se usó el peso bruto para convertir")
        if fuera_de_rango:
            motivos.append(
                f"{len(fuera_de_rango)} nutrimento(s) fuera del rango plausible por 100 g"
            )

        extra: dict[str, object] = {
            "pagina_pdf": pagina,
            "confianza_ocr": confianza,
            "requiere_revision": True,
            "motivo_inactivo": "; ".join(motivos),
            "nota": (
                "No activar hasta contrastar contra el SMAE impreso. El OCR puede "
                "perder puntos decimales y mezclar columnas."
            ),
            "fuente_autores": AUTORES_SMAE,
            "fuente_edicion": VERSION_SMAE,
            "valores_porcion": valores_porcion,
            "vitamina_a_mg_re": valores_porcion.get("vitamina_a_mg_re"),
            "acido_folico_mcg": valores_porcion.get("folato_mg"),
            "indice_glicemico": indice_glicemico,
            "peso_conversion_g": peso_conversion,
            "peso_neto_asumido_de_bruto": asumido_de_bruto,
            "unidad_vitamina_a": "mcg RE (interpretado por el usuario)",
            "unidad_folato": "mcg (interpretado por el usuario)",
        }
        if fuera_de_rango:
            extra["valores_fuera_de_rango"] = fuera_de_rango

        informe.documentos.append(
            AlimentoDocumento(
                nombre=nombre,
                nombre_en=nombre,
                grupo_smae=None,
                categoria_usda=None,
                fuente=Fuente(
                    tipo="smae",
                    id_externo=id_externo,
                    dataset=DATASET_SMAE,
                    version=VERSION_SMAE,
                ),
                porcion=Porcion(
                    cantidad_sugerida=cantidad,
                    unidad=_unidad(fila.get("unidad")),
                    peso_bruto_g=peso_bruto,
                    peso_neto_g=peso_neto,
                ),
                base_nutrimental=BaseNutrimental(),
                macronutrientes=Macronutrientes(**nutrimentos["macronutrientes"]),
                lipidos=Lipidos(**nutrimentos["lipidos"]),
                vitaminas=Vitaminas(**nutrimentos["vitaminas"]),
                minerales=Minerales(**nutrimentos["minerales"]),
                otros=Otros(**nutrimentos["otros"]),
                indices=Indices(**nutrimentos["indices"]),
                extra=extra,
                propietario_id=None,
                estado="inactivo",
                auditoria=Auditoria(
                    creado_en=ahora,
                    creado_por=None,
                    actualizado_en=ahora,
                    version=1,
                ),
            )
        )

    if informe.omitidas:
        informe.advertencias.append(
            f"{informe.omitidas} filas omitidas por nombre de alimento vacío."
        )
    for columna, valor_ignorado in sorted(informe.valores_ignorados):
        informe.advertencias.append(
            f"Valor ignorado en {columna}: {valor_ignorado!r} (se deja null)."
        )
    if informe.documentos:
        informe.advertencias.append(
            "SMAE se importa en cuarentena: todos los alimentos quedan inactivos y "
            "no aparecen en el catálogo hasta su revisión clínica."
        )
        informe.advertencias.append(
            "Vitamina A y ácido fólico se interpretan como mcg, no mg, por decisión "
            "del usuario; el valor original queda en extra.valores_porcion."
        )
        informe.advertencias.append(
            "La extracción OCR puede perder puntos decimales y mezclar columnas; "
            "contrastar extra.valores_porcion contra el PDF antes de activar."
        )
    return informe


async def importar(
    informe: InformeImportacion,
    *,
    dry_run: bool,
    database: AsyncDatabase | None = None,
) -> int:
    if dry_run:
        return 0
    if database is None:
        database = db
    await configurar_coleccion(database)
    repo = AlimentoRepository(database["alimentos"])
    return sum(
        [await repo.insertar_si_nuevo(documento) for documento in informe.documentos]
    )


def _argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--archivo",
        type=Path,
        default=ARCHIVO_POR_DEFECTO,
        help="Archivo xlsx limpio generado por extraer_smae.py",
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="Analiza e informa sin escribir"
    )
    parser.add_argument(
        "--confianza-minima",
        type=float,
        default=CONFIANZA_MINIMA,
        help="Umbral para marcar la confianza OCR como motivo de revisión",
    )
    return parser.parse_args()


async def _main() -> None:
    args = _argumentos()
    informe = analizar_archivo(
        args.archivo, confianza_minima=args.confianza_minima
    )
    insertados = await importar(informe, dry_run=args.dry_run)
    inactivos = sum(1 for documento in informe.documentos if documento.estado == "inactivo")
    modo = "dry-run" if args.dry_run else "importación"
    print(
        f"{modo}: {len(informe.documentos)} procesados, {insertados} insertados, "
        f"{inactivos} inactivos, {len(informe.advertencias)} advertencias."
    )
    for advertencia in informe.advertencias[:100]:
        print(f"ADVERTENCIA: {advertencia}")
    if len(informe.advertencias) > 100:
        print(f"ADVERTENCIA: ... {len(informe.advertencias) - 100} más.")


def main() -> None:
    asyncio.run(_main())


if __name__ == "__main__":
    main()
