"""Servicio de laboratorios (RF15): estudios con N resultados, catálogo y RNF17.

Un estudio con N resultados es una sola operación atómica: si un resultado es
inválido no se guarda ninguno (RNF18). Los valores fuera del rango de
referencia se guardan y se marcan; los valores imposibles (fuera del rango
plausible del analito) se rechazan con 422.
"""
from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import UUID

from fastapi import Depends

from nutrismart_back.core.deps import get_analito_repo, get_laboratorio_repo
from nutrismart_back.core.exceptions import NoEncontrado, Validacion
from nutrismart_back.models.laboratorios import (
    Analito,
    Laboratorio,
    ResultadoLaboratorio,
)
from nutrismart_back.models.usuarios import Usuario
from nutrismart_back.repositories.analitos import AnalitoRepository
from nutrismart_back.repositories.laboratorios import LaboratorioRepository
from nutrismart_back.schemas.comunes import Page
from nutrismart_back.schemas.laboratorios import (
    LaboratorioActualizar,
    LaboratorioRegistrar,
    LaboratorioRespuesta,
    LaboratorioResumenRespuesta,
    ResultadoRegistrar,
    ResultadoRespuesta,
)
from nutrismart_back.services.bitacora import BitacoraService

if TYPE_CHECKING:
    from nutrismart_back.models.pacientes import Paciente


class LaboratorioService:
    def __init__(
        self,
        labs: LaboratorioRepository = Depends(get_laboratorio_repo),
        analitos: AnalitoRepository = Depends(get_analito_repo),
        bitacora: BitacoraService = Depends(),
    ) -> None:
        self.labs = labs
        self.analitos = analitos
        self.bitacora = bitacora

    async def _auditar(
        self,
        usuario: Usuario,
        accion: str,
        paciente_id: UUID,
        laboratorio_id: UUID | None,
        *,
        ip: str | None = None,
    ) -> None:
        await self.bitacora.registrar(
            usuario_id=usuario.id,
            accion=accion,
            recurso="laboratorios",
            recurso_id=str(laboratorio_id) if laboratorio_id is not None else None,
            paciente_id=paciente_id,
            ip=ip,
        )

    async def listar(
        self,
        usuario: Usuario,
        paciente: "Paciente",
        *,
        page: int,
        size: int,
        analito: str | None = None,
        desde=None,
        hasta=None,
        ip: str | None = None,
    ) -> Page[LaboratorioResumenRespuesta]:
        items = await self.labs.listar(
            paciente.id, page=page, size=size, analito_clave=analito, desde=desde, hasta=hasta
        )
        total = await self.labs.contar(
            paciente.id, analito_clave=analito, desde=desde, hasta=hasta
        )
        await self._auditar(usuario, "leer", paciente.id, None, ip=ip)
        await self.labs.commit()
        return Page(
            items=[LaboratorioResumenRespuesta.model_validate(estudio) for estudio in items],
            total=total,
            page=page,
            size=size,
        )

    async def registrar(
        self,
        usuario: Usuario,
        paciente: "Paciente",
        data: LaboratorioRegistrar,
        *,
        ip: str | None = None,
    ) -> LaboratorioRespuesta:
        """Crea el estudio y sus resultados en una sola transacción."""
        mapa_analitos = await self._validar_resultados(data.resultados)
        resultados = self._construir_resultados(data.resultados, mapa_analitos)
        estudio = Laboratorio(
            paciente_id=paciente.id,
            fecha=data.fecha,
            notas=data.notas,
            registrado_por=usuario.id,
            resultados=resultados,
        )
        await self.labs.crear(estudio)
        await self._auditar(usuario, "crear", paciente.id, estudio.id, ip=ip)
        await self.labs.commit()
        return _a_respuesta(estudio)

    async def obtener(
        self,
        usuario: Usuario,
        paciente: "Paciente",
        laboratorio_id: UUID,
        *,
        ip: str | None = None,
    ) -> LaboratorioRespuesta:
        estudio = await self.labs.get_con_resultados(laboratorio_id, paciente.id)
        if estudio is None:
            raise NoEncontrado("Estudio de laboratorio no encontrado")
        await self._auditar(usuario, "leer", paciente.id, estudio.id, ip=ip)
        await self.labs.commit()
        return _a_respuesta(estudio)

    async def actualizar(
        self,
        usuario: Usuario,
        paciente: "Paciente",
        laboratorio_id: UUID,
        data: LaboratorioActualizar,
        *,
        ip: str | None = None,
    ) -> LaboratorioRespuesta:
        estudio = await self.labs.get_con_resultados(laboratorio_id, paciente.id)
        if estudio is None:
            raise NoEncontrado("Estudio de laboratorio no encontrado")

        if data.fecha is not None:
            estudio.fecha = data.fecha
        if "notas" in data.model_fields_set:
            estudio.notas = data.notas
        if data.resultados is not None:
            mapa_analitos = await self._validar_resultados(data.resultados)
            estudio.resultados = self._construir_resultados(data.resultados, mapa_analitos)

        await self._auditar(usuario, "actualizar", paciente.id, estudio.id, ip=ip)
        await self.labs.commit()
        return _a_respuesta(estudio)

    async def eliminar(
        self,
        usuario: Usuario,
        paciente: "Paciente",
        laboratorio_id: UUID,
        *,
        ip: str | None = None,
    ) -> None:
        estudio = await self.labs.get_del_paciente(laboratorio_id, paciente.id)
        if estudio is None:
            raise NoEncontrado("Estudio de laboratorio no encontrado")
        await self.labs.eliminar_logico(estudio)
        await self._auditar(usuario, "eliminar", paciente.id, estudio.id, ip=ip)
        await self.labs.commit()

    async def _validar_resultados(
        self, resultados: list[ResultadoRegistrar]
    ) -> dict[UUID, Analito]:
        """Un solo acceso al catálogo por lote; activo y rango plausible (RNF17)."""
        analitos = await self.analitos.get_by_ids([r.analito_id for r in resultados])
        mapa = {a.id: a for a in analitos}
        for resultado in resultados:
            analito = mapa.get(resultado.analito_id)
            if analito is None or not analito.activo:
                # El mensaje no contiene datos del paciente (privacidad).
                raise Validacion("Uno de los analitos indicados no existe o está inactivo")
            if (
                resultado.unidad is not None
                and resultado.unidad.strip() != analito.unidad
            ):
                raise Validacion(
                    f"La unidad '{resultado.unidad}' no coincide con la del analito "
                    f"'{analito.nombre}' ({analito.unidad}); no se convierten unidades"
                )
            self._validar_plausibilidad(resultado, analito)
        return mapa

    @staticmethod
    def _validar_plausibilidad(resultado: ResultadoRegistrar, analito: Analito) -> None:
        valor = Decimal(str(resultado.valor))
        if analito.plausible_min is not None and valor < analito.plausible_min:
            raise Validacion(
                f"El valor de '{analito.nombre}' ({resultado.valor} {analito.unidad}) es "
                "implausible (mínimo plausible: "
                f"{analito.plausible_min} {analito.unidad}); revisa la captura"
            )
        if analito.plausible_max is not None and valor > analito.plausible_max:
            raise Validacion(
                f"El valor de '{analito.nombre}' ({resultado.valor} {analito.unidad}) es "
                "implausible (máximo plausible: "
                f"{analito.plausible_max} {analito.unidad}); revisa la captura"
            )

    @staticmethod
    def _construir_resultados(
        resultados: list[ResultadoRegistrar], mapa: dict[UUID, Analito]
    ) -> list[ResultadoLaboratorio]:
        return [
            ResultadoLaboratorio(
                analito_id=resultado.analito_id,
                valor=Decimal(str(resultado.valor)),
                unidad_snapshot=mapa[resultado.analito_id].unidad,
            )
            for resultado in resultados
        ]


def _a_respuesta(estudio: Laboratorio) -> LaboratorioRespuesta:
    return LaboratorioRespuesta(
        id=estudio.id,
        paciente_id=estudio.paciente_id,
        fecha=estudio.fecha,
        notas=estudio.notas,
        creado_en=estudio.creado_en,
        resultados=[
            ResultadoRespuesta(
                analito_id=r.analito_id,
                valor=float(r.valor),
                unidad=r.unidad_snapshot,
                analito_clave=r.analito.clave,
                analito_nombre=r.analito.nombre,
                fuera_de_referencia=_fuera_de_referencia(r),
            )
            for r in estudio.resultados
        ],
    )


def _fuera_de_referencia(resultado: ResultadoLaboratorio) -> bool:
    """Se marca en lectura contra el catálogo; si no hay referencia, false."""
    analito = resultado.analito
    if analito.ref_min is None and analito.ref_max is None:
        return False
    fuera = False
    if analito.ref_min is not None and resultado.valor < analito.ref_min:
        fuera = True
    if analito.ref_max is not None and resultado.valor > analito.ref_max:
        fuera = True
    return fuera
