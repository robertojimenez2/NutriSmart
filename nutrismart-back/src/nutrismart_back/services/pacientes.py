"""Servicio de pacientes: datos generales y vínculo (RF12, RF14, RF16)."""
from fastapi import Depends

from nutrismart_back.core.deps import get_paciente_repo
from nutrismart_back.models.pacientes import EstadoVinculo, Paciente
from nutrismart_back.models.usuarios import Usuario
from nutrismart_back.repositories.pacientes import PacienteRepository
from nutrismart_back.schemas.comunes import Page
from nutrismart_back.schemas.pacientes import (
    PacienteActualizar,
    PacientePropioActualizar,
    PacienteRespuesta,
    VinculoRespuesta,
)
from nutrismart_back.services.bitacora import BitacoraService


class PacienteService:
    def __init__(
        self,
        pacientes: PacienteRepository = Depends(get_paciente_repo),
        bitacora: BitacoraService = Depends(),
    ) -> None:
        self.pacientes = pacientes
        self.bitacora = bitacora

    async def _auditar(
        self,
        usuario: Usuario,
        accion: str,
        paciente: Paciente | None = None,
        *,
        ip: str | None = None,
    ) -> None:
        await self.bitacora.registrar(
            usuario_id=usuario.id,
            accion=accion,
            recurso="pacientes",
            recurso_id=str(paciente.id) if paciente is not None else None,
            paciente_id=paciente.id if paciente is not None else None,
            ip=ip,
        )

    async def listar(
        self,
        usuario: Usuario,
        *,
        page: int,
        size: int,
        busqueda: str | None = None,
        ip: str | None = None,
    ) -> Page[PacienteRespuesta]:
        items = await self.pacientes.listar_de_nutriologo(
            usuario.id, page=page, size=size, busqueda=busqueda
        )
        total = await self.pacientes.contar_de_nutriologo(usuario.id, busqueda=busqueda)
        await self._auditar(usuario, "leer", ip=ip)
        await self.pacientes.commit()
        return Page(
            items=[PacienteRespuesta.model_validate(item) for item in items],
            total=total,
            page=page,
            size=size,
        )

    async def obtener(
        self, usuario: Usuario, paciente: Paciente, *, ip: str | None = None
    ) -> PacienteRespuesta:
        await self._auditar(usuario, "leer", paciente, ip=ip)
        await self.pacientes.commit()
        return PacienteRespuesta.model_validate(paciente)

    async def actualizar(
        self,
        usuario: Usuario,
        paciente: Paciente,
        data: PacienteActualizar,
        *,
        ip: str | None = None,
    ) -> PacienteRespuesta:
        self._aplicar_cambios(paciente, data)
        await self._auditar(usuario, "actualizar", paciente, ip=ip)
        await self.pacientes.commit()
        return PacienteRespuesta.model_validate(paciente)

    async def eliminar(
        self, usuario: Usuario, paciente: Paciente, *, ip: str | None = None
    ) -> None:
        paciente.estado_vinculo = EstadoVinculo.revocado
        paciente.nutriologo_id = None
        paciente.nutriologo = None
        await self._auditar(usuario, "revocar_vinculo", paciente, ip=ip)
        await self.pacientes.commit()

    async def mi_perfil(
        self, usuario: Usuario, paciente: Paciente, *, ip: str | None = None
    ) -> PacienteRespuesta:
        await self._auditar(usuario, "leer", paciente, ip=ip)
        await self.pacientes.commit()
        return PacienteRespuesta.model_validate(paciente)

    async def actualizar_mi_perfil(
        self,
        usuario: Usuario,
        paciente: Paciente,
        data: PacientePropioActualizar,
        *,
        ip: str | None = None,
    ) -> PacienteRespuesta:
        self._aplicar_cambios(paciente, data)
        await self._auditar(usuario, "actualizar", paciente, ip=ip)
        await self.pacientes.commit()
        return PacienteRespuesta.model_validate(paciente)

    async def mi_vinculo(
        self, usuario: Usuario, paciente: Paciente, *, ip: str | None = None
    ) -> VinculoRespuesta:
        await self._auditar(usuario, "leer_vinculo", paciente, ip=ip)
        await self.pacientes.commit()
        nutriologo = paciente.nutriologo
        return VinculoRespuesta(
            estado_vinculo=paciente.estado_vinculo,
            nutriologo_id=paciente.nutriologo_id,
            nutriologo_nombre=(
                f"{nutriologo.nombre} {nutriologo.apellidos}" if nutriologo is not None else None
            ),
        )

    async def revocar_vinculo(
        self, usuario: Usuario, paciente: Paciente, *, ip: str | None = None
    ) -> PacienteRespuesta:
        if paciente.estado_vinculo == EstadoVinculo.revocado:
            return PacienteRespuesta.model_validate(paciente)
        paciente.estado_vinculo = EstadoVinculo.revocado
        paciente.nutriologo_id = None
        paciente.nutriologo = None
        await self._auditar(usuario, "revocar_vinculo", paciente, ip=ip)
        await self.pacientes.commit()
        return PacienteRespuesta.model_validate(paciente)

    @staticmethod
    def _aplicar_cambios(
        paciente: Paciente, data: PacienteActualizar | PacientePropioActualizar
    ) -> None:
        for campo in ("nombre", "apellidos", "fecha_nacimiento", "sexo", "telefono"):
            valor = getattr(data, campo)
            if valor is not None:
                setattr(paciente, campo, valor)
