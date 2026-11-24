"""Importación de menús desde CSV/XLSX y su procesamiento en segundo plano (RF29)."""
from __future__ import annotations

import logging
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID

from fastapi import Depends

from nutrismart_back.core.cola import encolar_importacion
from nutrismart_back.core.config import settings
from nutrismart_back.core.deps import (
    get_importacion_repo,
    get_menu_repo,
    get_nutriologo_repo,
    get_usuario_repo,
)
from nutrismart_back.core.exceptions import NoEncontrado, Validacion
from nutrismart_back.domain.calculo.motor import Resultado, aporte_porcion, sumar
from nutrismart_back.domain.importacion.plantilla import (
    FORMATO_CSV,
    FORMATO_XLSX,
    ErrorImportacion,
    FilaImportacion,
    MenuImportado,
    leer_plantilla,
    normalizar_texto,
)
from nutrismart_back.models.importaciones import EstadoImportacion, Importacion
from nutrismart_back.models.menus import EstadoMenu, Menu, TipoMenu
from nutrismart_back.models.usuarios import Usuario
from nutrismart_back.repositories.importaciones import ImportacionRepository
from nutrismart_back.repositories.menus import MenuRepository
from nutrismart_back.repositories.nutriologos import NutriologoRepository
from nutrismart_back.repositories.usuarios import UsuarioRepository
from nutrismart_back.schemas.importaciones import (
    ErrorImportacionRespuesta,
    ImportacionRespuesta,
)
from nutrismart_back.schemas.menus import EstructuraMenu
from nutrismart_back.services.alimentos import AlimentoService
from nutrismart_back.services.bitacora import BitacoraService
from nutrismart_back.services.menus import nutrimentos_por_100g
from nutrismart_back.services.plantillas_importacion import generar_plantilla

logger = logging.getLogger(__name__)

_ESTADOS_TERMINALES = {
    EstadoImportacion.completada,
    EstadoImportacion.con_errores,
    EstadoImportacion.fallida,
}


class ImportacionService:
    def __init__(
        self,
        repo: ImportacionRepository = Depends(get_importacion_repo),
        menus: MenuRepository = Depends(get_menu_repo),
        usuarios: UsuarioRepository = Depends(get_usuario_repo),
        nutriologos: NutriologoRepository = Depends(get_nutriologo_repo),
        alimentos: AlimentoService = Depends(),
        bitacora: BitacoraService = Depends(),
    ) -> None:
        self.repo = repo
        self.menus = menus
        self.usuarios = usuarios
        self.nutriologos = nutriologos
        self.alimentos = alimentos
        self.bitacora = bitacora

    async def plantilla(self, formato: str):
        return generar_plantilla(formato)

    async def crear(
        self,
        usuario: Usuario,
        *,
        nombre_archivo: str,
        contenido: bytes,
        ip: str | None,
    ) -> ImportacionRespuesta:
        nombre = _nombre_archivo(nombre_archivo)
        formato = _formato(nombre)
        if not contenido:
            raise Validacion("El archivo está vacío.")
        if len(contenido) > settings.importacion_max_bytes:
            limite_kb = settings.importacion_max_bytes // 1000
            raise Validacion(
                f"El archivo supera el máximo de {limite_kb} KB. "
                "Divide los menús en varios archivos."
            )
        nutriologo = await self.nutriologos.get_by_usuario_id(usuario.id)
        if nutriologo is None:
            raise NoEncontrado("Perfil de nutriólogo no encontrado")

        importacion = Importacion(
            nutriologo_id=nutriologo.id,
            estado=EstadoImportacion.pendiente,
            formato=formato,
            nombre_archivo=nombre,
            tamano_bytes=len(contenido),
            contenido=contenido,
            filas=0,
            resumen=None,
            errores=[],
            menu_ids=[],
        )
        await self.repo.crear(importacion)
        await self.bitacora.registrar(
            usuario_id=usuario.id,
            accion="crear",
            recurso="importaciones",
            recurso_id=str(importacion.id),
            ip=ip,
        )
        await self.repo.commit()

        try:
            await encolar_importacion(importacion.id)
        except Exception as exc:
            importacion.estado = EstadoImportacion.fallida
            importacion.error_general = (
                "No se pudo iniciar el procesamiento. Vuelve a cargar el archivo."
            )
            importacion.terminado_en = datetime.now(timezone.utc)
            await self.repo.commit()
            raise exc
        return _respuesta(importacion)

    async def listar(
        self, usuario: Usuario, *, page: int, size: int
    ) -> tuple[list[ImportacionRespuesta], int]:
        items, total = await self.repo.listar(usuario.id, page=page, size=size)
        return [_respuesta(item) for item in items], total

    async def obtener(
        self, usuario: Usuario, importacion_id: UUID
    ) -> ImportacionRespuesta:
        importacion = await self.repo.get_propietario(importacion_id, usuario.id)
        if importacion is None:
            raise NoEncontrado("Importación no encontrada")
        return _respuesta(importacion)

    async def procesar(self, importacion_id: UUID) -> None:
        importacion = await self.repo.get_con_archivo(importacion_id, bloquear=True)
        if importacion is None:
            return
        if importacion.estado in _ESTADOS_TERMINALES:
            return

        if importacion.iniciado_en is None:
            importacion.iniciado_en = datetime.now(timezone.utc)
        importacion.estado = EstadoImportacion.procesando
        importacion.error_general = None
        await self.repo.commit()

        try:
            usuario = await self._usuario_de(importacion)
            if usuario is None:
                raise Validacion("La cuenta del nutriólogo ya no está disponible.")
            lectura = leer_plantilla(
                importacion.contenido,
                importacion.formato,
                max_filas=settings.importacion_max_filas,
                max_menus=settings.importacion_max_menus,
                max_ingredientes=settings.importacion_max_ingredientes,
            )
            importacion.filas = lectura.filas
            if lectura.errores:
                _marcar_con_errores(importacion, lectura.errores)
                await self.repo.commit()
                return

            menus, documentos, errores = await self._resolver_alimentos(
                usuario, lectura.menus
            )
            if errores:
                _marcar_con_errores(importacion, errores)
                await self.repo.commit()
                return

            creados: list[Menu] = []
            for importado in menus:
                menu = _construir_menu(importado, documentos)
                menu.nutriologo_id = importacion.nutriologo_id
                await self.menus.crear(menu)
                await self.bitacora.registrar(
                    usuario_id=usuario.id,
                    accion="importar",
                    recurso="menus",
                    recurso_id=str(menu.id),
                )
                creados.append(menu)

            importacion.estado = EstadoImportacion.completada
            importacion.menu_ids = [str(menu.id) for menu in creados]
            importacion.resumen = _resumen(menus, creados)
            importacion.errores = []
            importacion.error_general = None
            importacion.terminado_en = datetime.now(timezone.utc)
            await self.repo.commit()
        except Exception as exc:
            await self.repo.rollback()
            importacion = await self.repo.get_con_archivo(
                importacion_id, bloquear=True
            )
            if importacion is None:
                return
            importacion.estado = EstadoImportacion.fallida
            importacion.error_general = (
                str(exc) if isinstance(exc, Validacion) else
                "Ocurrió un error inesperado al procesar la importación."
            )
            importacion.terminado_en = datetime.now(timezone.utc)
            await self.repo.commit()
            if not isinstance(exc, Validacion):
                logger.exception("Falló la importación %s", importacion_id)

    async def _usuario_de(self, importacion: Importacion) -> Usuario | None:
        nutriologo = await self.nutriologos.get_by_id(importacion.nutriologo_id)
        if nutriologo is None:
            return None
        return await self.usuarios.get_by_id(nutriologo.usuario_id)

    async def _resolver_alimentos(
        self, usuario: Usuario, menus: tuple[MenuImportado, ...]
    ) -> tuple[list[MenuImportado], dict[str, dict[str, Any]], list[ErrorImportacion]]:
        filas = [fila for menu in menus for fila in menu.filas]
        ids = sorted({fila.alimento_id for fila in filas if fila.alimento_id})
        nombres = sorted(
            {
                fila.alimento
                for fila in filas
                if fila.alimento and not fila.alimento_id
            }
        )
        documentos = await self.alimentos.obtener_por_ids(ids, usuario)
        por_nombre = await self.alimentos.obtener_por_nombres(nombres, usuario)

        indice_nombres: dict[str, list[dict[str, Any]]] = {}
        for documento in por_nombre:
            indice_nombres.setdefault(
                normalizar_texto(str(documento.get("nombre", ""))), []
            ).append(documento)

        errores: list[ErrorImportacion] = []
        for fila in filas:
            if fila.alimento_id:
                encontrado = documentos.get(fila.alimento_id)
                if encontrado is None:
                    errores.append(
                        ErrorImportacion(
                            fila.fila,
                            "alimento_id",
                            "El alimento no existe, está inactivo o no tienes acceso.",
                        )
                    )
                continue
            coincidencias = indice_nombres.get(
                normalizar_texto(fila.alimento or ""), []
            )
            propios = [
                documento
                for documento in coincidencias
                if documento.get("propietario_id") == str(usuario.id)
            ]
            elegidos = propios or [
                documento
                for documento in coincidencias
                if documento.get("propietario_id") is None
            ]
            if not elegidos:
                errores.append(
                    ErrorImportacion(
                        fila.fila,
                        "alimento",
                        f"No se encontró un alimento activo llamado '{fila.alimento}'.",
                    )
                )
            elif len(elegidos) > 1:
                errores.append(
                    ErrorImportacion(
                        fila.fila,
                        "alimento",
                        f"Hay varios alimentos llamados '{fila.alimento}'. "
                        "Captura su alimento_id en lugar del nombre.",
                    )
                )
            else:
                documentos[str(elegidos[0]["_id"])] = elegidos[0]

        if errores:
            return [], {}, errores

        nuevos: list[MenuImportado] = []
        for menu in menus:
            nuevas_filas: list[FilaImportacion] = []
            for fila in menu.filas:
                if fila.alimento_id:
                    documento = documentos[fila.alimento_id]
                    alimento_id = fila.alimento_id
                else:
                    documento = _documento_por_nombre(
                        indice_nombres, fila.alimento or "", usuario
                    )
                    alimento_id = str(documento["_id"])
                nuevas_filas.append(
                    replace(
                        fila,
                        alimento_id=alimento_id,
                        alimento=str(documento["nombre"]),
                    )
                )
            nuevos.append(
                MenuImportado(
                    nombre=menu.nombre,
                    tipo_menu=menu.tipo_menu,
                    fecha_inicio=menu.fecha_inicio,
                    descripcion=menu.descripcion,
                    filas=nuevas_filas,
                )
            )
        return nuevos, documentos, []


def _documento_por_nombre(
    indice: dict[str, list[dict[str, Any]]],
    nombre: str,
    usuario: Usuario,
) -> dict[str, Any]:
    coincidencias = indice[normalizar_texto(nombre)]
    propios = [
        documento
        for documento in coincidencias
        if documento.get("propietario_id") == str(usuario.id)
    ]
    return (propios or [d for d in coincidencias if d.get("propietario_id") is None])[0]


def _construir_menu(
    importado: MenuImportado,
    documentos: dict[str, dict[str, Any]],
) -> Menu:
    dias: dict[int, dict[str, Any]] = {}
    aportes = []
    for fila in importado.filas:
        if fila.alimento_id is None:
            raise RuntimeError("La fila llegó sin alimento resuelto")
        documento = documentos[fila.alimento_id]
        dia = dias.setdefault(fila.dia, {"dia": fila.dia, "comidas": []})
        comidas: list[dict[str, Any]] = dia["comidas"]
        comida = next(
            (
                c
                for c in comidas
                if normalizar_texto(str(c["nombre"]))
                == normalizar_texto(fila.comida)
            ),
            None,
        )
        if comida is None:
            comida = {"nombre": fila.comida, "platillos": []}
            comidas.append(comida)
        platillos: list[dict[str, Any]] = comida["platillos"]
        platillo = next(
            (
                p
                for p in platillos
                if normalizar_texto(str(p["nombre"]))
                == normalizar_texto(fila.platillo)
            ),
            None,
        )
        if platillo is None:
            platillo = {"nombre": fila.platillo, "ingredientes": []}
            platillos.append(platillo)
        por_100g = nutrimentos_por_100g(documento)
        aporte = aporte_porcion(por_100g, fila.peso_g)
        platillo["ingredientes"].append(
            {
                "alimento_id": fila.alimento_id,
                "nombre": fila.alimento or str(documento["nombre"]),
                "peso_g": fila.peso_g,
                "nutrimentos_snapshot": {
                    "por_100g": por_100g,
                    "aporte_porcion": aporte,
                },
            }
        )
        aportes.append(aporte)

    estructura = EstructuraMenu.model_validate(
        {"dias": [dias[numero] for numero in sorted(dias)]}
    )
    if importado.tipo_menu == TipoMenu.diario and (
        len(estructura.dias) != 1 or estructura.dias[0].dia != 1
    ):
        raise Validacion("Un menú diario debe contener únicamente el día 1.")
    if importado.tipo_menu == TipoMenu.semanal and len(estructura.dias) > 7:
        raise Validacion("Un menú semanal no puede contener más de 7 días.")
    if importado.tipo_menu == TipoMenu.ciclico:
        numeros = [dia.dia for dia in estructura.dias]
        if numeros != list(range(1, len(numeros) + 1)):
            raise Validacion(
                "Los días de un menú cíclico deben ser consecutivos desde 1."
            )

    resultado = sumar(aportes)
    tipo = TipoMenu(importado.tipo_menu)
    return Menu(
        nombre=importado.nombre,
        descripcion=importado.descripcion,
        tipo=tipo,
        estado=EstadoMenu.calculado,
        version=1,
        estructura=estructura.model_dump(mode="json"),
        schema_version=1,
        totales=_totales(resultado),
        calculado_version=1,
        ajustes_manuales=[],
        ciclo_dias=len(estructura.dias) if tipo == TipoMenu.ciclico else None,
        fecha_inicio=importado.fecha_inicio,
    )


def _totales(resultado: Resultado) -> dict[str, Any]:
    return {
        "nutrimentos": resultado.totales,
        "incompletos": sorted(resultado.incompletos),
        "advertencias": resultado.advertencias,
    }


def _resumen(
    importados: list[MenuImportado], menus: list[Menu]
) -> dict[str, Any]:
    return {
        "menus": [
            {
                "id": str(menu.id),
                "nombre": menu.nombre,
                "tipo": menu.tipo.value,
                "dias": len({fila.dia for fila in importado.filas}),
                "ingredientes": len(importado.filas),
            }
            for importado, menu in zip(importados, menus, strict=True)
        ]
    }


def _marcar_con_errores(
    importacion: Importacion, errores: tuple[ErrorImportacion, ...] | list[ErrorImportacion]
) -> None:
    importacion.estado = EstadoImportacion.con_errores
    importacion.errores = [error.como_dict() for error in errores]
    importacion.resumen = None
    importacion.menu_ids = []
    importacion.error_general = None
    importacion.terminado_en = datetime.now(timezone.utc)


def _respuesta(importacion: Importacion) -> ImportacionRespuesta:
    return ImportacionRespuesta(
        id=importacion.id,
        estado=importacion.estado,
        formato=importacion.formato,
        nombre_archivo=importacion.nombre_archivo,
        tamano_bytes=importacion.tamano_bytes,
        filas=importacion.filas,
        resumen=importacion.resumen,
        errores=[
            ErrorImportacionRespuesta.model_validate(error)
            for error in importacion.errores
        ],
        menu_ids=[UUID(menu_id) for menu_id in importacion.menu_ids],
        iniciado_en=importacion.iniciado_en,
        terminado_en=importacion.terminado_en,
        error_general=importacion.error_general,
        creado_en=importacion.creado_en,
        actualizado_en=importacion.actualizado_en,
    )


def _nombre_archivo(nombre: str) -> str:
    limpio = (nombre or "").replace("\\", "/").rsplit("/", 1)[-1].strip()
    limpio = "".join(c for c in limpio if c.isprintable() and c not in "\r\n\x00")
    if not limpio:
        return "importacion"
    return limpio[:255]


def _formato(nombre: str) -> str:
    sufijo = Path(nombre).suffix.casefold()
    if sufijo in {".xls", ".xlsm"}:
        raise Validacion(
            "El formato .xls no está soportado. Guarda el archivo como .xlsx o .csv."
        )
    if sufijo == ".csv":
        return FORMATO_CSV
    if sufijo == ".xlsx":
        return FORMATO_XLSX
    raise Validacion("Usa un archivo con extensión .xlsx o .csv.")

