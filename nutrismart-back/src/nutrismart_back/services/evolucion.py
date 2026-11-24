"""Servicio de evolución clínica del paciente (RF26).

Entrega series ordenadas para graficar: antropometría ascendente y resultados
de laboratorio agrupados por analito. No interpreta ni categoriza los valores.
"""
from typing import TYPE_CHECKING
from uuid import UUID

from fastapi import Depends

from nutrismart_back.core.deps import get_antropometria_repo, get_laboratorio_repo
from nutrismart_back.domain.calculo.laboratorios import fuera_de_referencia
from nutrismart_back.models.laboratorios import Laboratorio
from nutrismart_back.models.usuarios import Usuario
from nutrismart_back.repositories.antropometria import AntropometriaRepository
from nutrismart_back.repositories.laboratorios import LaboratorioRepository
from nutrismart_back.schemas.evolucion import (
    EvolucionRespuesta,
    PuntoLaboratorio,
    SerieLaboratorio,
)
from nutrismart_back.services.antropometria import a_respuesta
from nutrismart_back.services.bitacora import BitacoraService

if TYPE_CHECKING:
    from nutrismart_back.models.pacientes import Paciente


class EvolucionService:
    def __init__(
        self,
        antropometria: AntropometriaRepository = Depends(get_antropometria_repo),
        laboratorios: LaboratorioRepository = Depends(get_laboratorio_repo),
        bitacora: BitacoraService = Depends(),
    ) -> None:
        self.antropometria = antropometria
        self.laboratorios = laboratorios
        self.bitacora = bitacora

    async def consultar(
        self,
        usuario: Usuario,
        paciente: "Paciente",
        *,
        desde=None,
        hasta=None,
        ip: str | None = None,
    ) -> EvolucionRespuesta:
        registros = await self.antropometria.listar_evolucion(
            paciente.id, desde=desde, hasta=hasta
        )
        estudios = await self.laboratorios.listar_evolucion(
            paciente.id, desde=desde, hasta=hasta
        )
        await self._auditar(usuario, paciente.id, ip=ip)
        await self.antropometria.commit()
        return EvolucionRespuesta(
            antropometria=[
                a_respuesta(registro) for registro in reversed(registros)
            ],
            series_laboratorio=_agrupar_series(estudios),
        )

    async def _auditar(
        self, usuario: Usuario, paciente_id: UUID, *, ip: str | None = None
    ) -> None:
        await self.bitacora.registrar(
            usuario_id=usuario.id,
            accion="leer",
            recurso="evolucion",
            recurso_id=None,
            paciente_id=paciente_id,
            ip=ip,
        )


def _agrupar_series(estudios: list[Laboratorio]) -> list[SerieLaboratorio]:
    """Agrupa resultados por analito en orden cronológico ascendente."""
    series: dict[str, SerieLaboratorio] = {}
    for estudio in reversed(estudios):
        for resultado in estudio.resultados:
            analito = resultado.analito
            serie = series.get(analito.clave)
            if serie is None:
                serie = SerieLaboratorio(
                    analito_clave=analito.clave,
                    analito_nombre=analito.nombre,
                    unidad=resultado.unidad_snapshot,
                    ref_min=(
                        float(analito.ref_min)
                        if analito.ref_min is not None
                        else None
                    ),
                    ref_max=(
                        float(analito.ref_max)
                        if analito.ref_max is not None
                        else None
                    ),
                    puntos=[],
                )
                series[analito.clave] = serie
            serie.puntos.append(
                PuntoLaboratorio(
                    fecha=estudio.fecha,
                    valor=float(resultado.valor),
                    fuera_de_referencia=fuera_de_referencia(
                        float(resultado.valor),
                        serie.ref_min,
                        serie.ref_max,
                    ),
                )
            )
    for serie in series.values():
        serie.puntos.sort(key=lambda punto: punto.fecha)
    return sorted(
        series.values(),
        key=lambda serie: (serie.analito_nombre.casefold(), serie.analito_clave),
    )
