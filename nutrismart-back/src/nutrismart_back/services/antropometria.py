"""Servicio de antropometría (RF14): registro, consulta, corrección y baja lógica.

La bitácora no confirma la transacción: la confirma este servicio al final
para mantener la atomicidad de cada operación.
"""
from typing import TYPE_CHECKING
from uuid import UUID

from fastapi import Depends

from nutrismart_back.core.deps import get_antropometria_repo
from nutrismart_back.core.exceptions import NoEncontrado
from nutrismart_back.domain.calculo.antropometria import calcular_imc
from nutrismart_back.models.antropometria import Antropometria
from nutrismart_back.models.usuarios import Usuario
from nutrismart_back.repositories.antropometria import AntropometriaRepository
from nutrismart_back.schemas.antropometria import (
    AntropometriaActualizar,
    AntropometriaRegistrar,
    AntropometriaRespuesta,
)
from nutrismart_back.schemas.comunes import Page
from nutrismart_back.services.bitacora import BitacoraService

if TYPE_CHECKING:
    from nutrismart_back.models.pacientes import Paciente


class AntropometriaService:
    def __init__(
        self,
        repo: AntropometriaRepository = Depends(get_antropometria_repo),
        bitacora: BitacoraService = Depends(),
    ) -> None:
        self.repo = repo
        self.bitacora = bitacora

    async def _auditar(
        self,
        usuario: Usuario,
        accion: str,
        paciente_id: UUID,
        registro_id: UUID | None,
        *,
        ip: str | None = None,
    ) -> None:
        await self.bitacora.registrar(
            usuario_id=usuario.id,
            accion=accion,
            recurso="antropometria",
            recurso_id=str(registro_id) if registro_id is not None else None,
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
        ip: str | None = None,
    ) -> Page[AntropometriaRespuesta]:
        items = await self.repo.listar(paciente.id, page=page, size=size)
        total = await self.repo.contar(paciente.id)
        await self._auditar(usuario, "leer", paciente.id, None, ip=ip)
        await self.repo.commit()
        return Page(
            items=[_a_respuesta(registro) for registro in items],
            total=total,
            page=page,
            size=size,
        )

    async def registrar(
        self,
        usuario: Usuario,
        paciente: "Paciente",
        data: AntropometriaRegistrar,
        *,
        ip: str | None = None,
    ) -> AntropometriaRespuesta:
        registro = Antropometria(
            paciente_id=paciente.id,
            fecha=data.fecha,
            peso_kg=str(data.peso_kg),
            talla_cm=str(data.talla_cm),
            cintura_cm=None if data.cintura_cm is None else str(data.cintura_cm),
            grasa_pct=None if data.grasa_pct is None else str(data.grasa_pct),
            extra=data.extra,
            registrado_por=usuario.id,
        )
        await self.repo.crear(registro)
        await self._auditar(usuario, "crear", paciente.id, registro.id, ip=ip)
        await self.repo.commit()
        return _a_respuesta(registro)

    async def actualizar(
        self,
        usuario: Usuario,
        paciente: "Paciente",
        registro_id: UUID,
        data: AntropometriaActualizar,
        *,
        ip: str | None = None,
    ) -> AntropometriaRespuesta:
        registro = await self._obtener(registro_id, paciente.id)
        if data.fecha is not None:
            registro.fecha = data.fecha
        if data.peso_kg is not None:
            registro.peso_kg = data.peso_kg
        if data.talla_cm is not None:
            registro.talla_cm = data.talla_cm
        if data.cintura_cm is not None:
            registro.cintura_cm = data.cintura_cm
        if data.grasa_pct is not None:
            registro.grasa_pct = data.grasa_pct
        await self._auditar(usuario, "actualizar", paciente.id, registro.id, ip=ip)
        await self.repo.commit()
        return _a_respuesta(registro)

    async def eliminar(
        self,
        usuario: Usuario,
        paciente: "Paciente",
        registro_id: UUID,
        *,
        ip: str | None = None,
    ) -> None:
        registro = await self._obtener(registro_id, paciente.id)
        await self.repo.eliminar_logico(registro)
        await self._auditar(usuario, "eliminar", paciente.id, registro.id, ip=ip)
        await self.repo.commit()

    async def _obtener(self, registro_id: UUID, paciente_id: UUID) -> Antropometria:
        registro = await self.repo.get_del_paciente(registro_id, paciente_id)
        if registro is None:
            raise NoEncontrado("Registro antropométrico no encontrado")
        return registro


def _a_respuesta(registro: Antropometria) -> AntropometriaRespuesta:
    """Respuesta con el IMC calculado en el momento (nunca almacenado)."""
    return AntropometriaRespuesta(
        id=registro.id,
        paciente_id=registro.paciente_id,
        fecha=registro.fecha,
        peso_kg=float(registro.peso_kg),
        talla_cm=float(registro.talla_cm),
        cintura_cm=float(registro.cintura_cm) if registro.cintura_cm is not None else None,
        grasa_pct=float(registro.grasa_pct) if registro.grasa_pct is not None else None,
        imc=calcular_imc(float(registro.peso_kg), float(registro.talla_cm)),
        creado_en=registro.creado_en,
        actualizado_en=registro.actualizado_en,
    )
