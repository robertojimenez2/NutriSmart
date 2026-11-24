"""Reglas de restricciones nutrimentales configurables (RF27)."""
from datetime import datetime, timezone
from uuid import UUID

from fastapi import Depends
from sqlalchemy.exc import IntegrityError

from nutrismart_back.core.deps import get_restriccion_repo
from nutrismart_back.core.exceptions import Conflicto, NoEncontrado, Validacion
from nutrismart_back.domain.calculo.restricciones import (
    LimiteNutrimental,
    Nutrimento,
    evaluar_limites,
)
from nutrismart_back.models.pacientes import Paciente
from nutrismart_back.models.restricciones import RestriccionPaciente
from nutrismart_back.models.usuarios import Usuario
from nutrismart_back.repositories.restricciones import RestriccionRepository
from nutrismart_back.schemas.restricciones import (
    EvaluacionRestricciones,
    RestriccionActualizar,
    RestriccionCrear,
    RestriccionEvaluada,
    RestriccionRespuesta,
)
from nutrismart_back.services.bitacora import BitacoraService

RECURSO = "restricciones"


class RestriccionService:
    def __init__(
        self,
        repo: RestriccionRepository = Depends(get_restriccion_repo),
        bitacora: BitacoraService = Depends(),
    ) -> None:
        self.repo = repo
        self.bitacora = bitacora

    async def listar(
        self,
        usuario: Usuario,
        paciente: Paciente,
        *,
        ip: str | None,
    ) -> list[RestriccionRespuesta]:
        restricciones = await self.repo.listar_de_paciente(paciente.id)
        await self._auditar(usuario, "leer_restricciones", paciente, ip=ip)
        await self.repo.commit()
        return [
            RestriccionRespuesta.model_validate(restriccion)
            for restriccion in restricciones
        ]

    async def crear(
        self,
        usuario: Usuario,
        paciente: Paciente,
        data: RestriccionCrear,
        *,
        ip: str | None,
    ) -> RestriccionRespuesta:
        existente = await self.repo.obtener_por_nutrimento(
            paciente.id, data.nutrimento.value
        )
        if existente is not None:
            raise Conflicto(
                "Ya existe una restricción para este nutrimento. Edítala en lugar de duplicarla."
            )
        restriccion = RestriccionPaciente(
            paciente_id=paciente.id,
            nutrimento=data.nutrimento.value,
            minimo=data.minimo,
            maximo=data.maximo,
            estricta=data.estricta,
            nota=_nota(data.nota),
        )
        try:
            await self.repo.crear(restriccion)
        except IntegrityError as exc:
            await self.repo.rollback()
            raise Conflicto(
                "Ya existe una restricción para este nutrimento. Edítala en lugar de duplicarla."
            ) from exc
        await self._auditar(
            usuario,
            "crear_restriccion",
            paciente,
            recurso_id=restriccion.id,
            ip=ip,
        )
        await self.repo.commit()
        return RestriccionRespuesta.model_validate(restriccion)

    async def actualizar(
        self,
        usuario: Usuario,
        paciente: Paciente,
        restriccion_id: UUID,
        data: RestriccionActualizar,
        *,
        ip: str | None,
    ) -> RestriccionRespuesta:
        restriccion = await self._propia(paciente, restriccion_id, bloquear=True)
        campos = data.model_fields_set
        minimo = data.minimo if "minimo" in campos else restriccion.minimo
        maximo = data.maximo if "maximo" in campos else restriccion.maximo
        if minimo is None and maximo is None:
            raise Validacion("Indica un mínimo, un máximo o ambos")
        if minimo is not None and maximo is not None and minimo > maximo:
            raise Validacion("El mínimo no puede ser mayor que el máximo")

        if "minimo" in campos:
            restriccion.minimo = data.minimo
        if "maximo" in campos:
            restriccion.maximo = data.maximo
        if "estricta" in campos and data.estricta is not None:
            restriccion.estricta = data.estricta
        if "nota" in campos:
            restriccion.nota = _nota(data.nota)
        await self._auditar(
            usuario,
            "actualizar_restriccion",
            paciente,
            recurso_id=restriccion.id,
            ip=ip,
        )
        await self.repo.commit()
        return RestriccionRespuesta.model_validate(restriccion)

    async def eliminar(
        self,
        usuario: Usuario,
        paciente: Paciente,
        restriccion_id: UUID,
        *,
        ip: str | None,
    ) -> None:
        restriccion = await self._propia(paciente, restriccion_id, bloquear=True)
        await self._auditar(
            usuario,
            "eliminar_restriccion",
            paciente,
            recurso_id=restriccion.id,
            ip=ip,
        )
        await self.repo.eliminar(restriccion)
        await self.repo.commit()

    async def listar_modelos(
        self, paciente: Paciente
    ) -> list[RestriccionPaciente]:
        return await self.repo.listar_de_paciente(paciente.id)

    async def evaluar(
        self,
        paciente: Paciente,
        totales: dict[str, float | None],
        *,
        menu_id: UUID,
        version: int,
    ) -> EvaluacionRestricciones:
        restricciones = await self.listar_modelos(paciente)
        return self.evaluar_con_lista(
            restricciones,
            totales,
            menu_id=menu_id,
            paciente_id=paciente.id,
            version=version,
        )

    def evaluar_con_lista(
        self,
        restricciones: list[RestriccionPaciente],
        totales: dict[str, float | None],
        *,
        menu_id: UUID,
        paciente_id: UUID,
        version: int,
    ) -> EvaluacionRestricciones:
        limites = [
            LimiteNutrimental(
                nutrimento=Nutrimento(restriccion.nutrimento),
                minimo=restriccion.minimo,
                maximo=restriccion.maximo,
                estricta=restriccion.estricta,
            )
            for restriccion in restricciones
        ]
        resultado = evaluar_limites(totales, limites)
        por_nutrimento = {
            restriccion.nutrimento: restriccion
            for restriccion in restricciones
        }
        evaluadas = [
            RestriccionEvaluada(
                restriccion_id=por_nutrimento[hallazgo.nutrimento.value].id,
                nutrimento=hallazgo.nutrimento,
                minimo=hallazgo.minimo,
                maximo=hallazgo.maximo,
                estricta=hallazgo.estricta,
                valor=hallazgo.valor,
                estado=hallazgo.estado,
                mensaje=hallazgo.mensaje,
            )
            for hallazgo in resultado.hallazgos
        ]
        return EvaluacionRestricciones(
            menu_id=menu_id,
            paciente_id=paciente_id,
            version=version,
            evaluada_en=datetime.now(timezone.utc),
            cumple=resultado.cumple,
            bloqueada=resultado.bloqueada,
            incumplidas=resultado.incumplidas,
            no_verificables=resultado.no_verificables,
            restricciones=evaluadas,
        )

    async def _propia(
        self,
        paciente: Paciente,
        restriccion_id: UUID,
        *,
        bloquear: bool = False,
    ) -> RestriccionPaciente:
        restriccion = await self.repo.obtener_de_paciente(
            restriccion_id, paciente.id, bloquear=bloquear
        )
        if restriccion is None:
            raise NoEncontrado("Restricción no encontrada")
        return restriccion

    async def _auditar(
        self,
        usuario: Usuario,
        accion: str,
        paciente: Paciente,
        *,
        recurso_id: UUID | None = None,
        ip: str | None,
    ) -> None:
        await self.bitacora.registrar(
            usuario_id=usuario.id,
            accion=accion,
            recurso=RECURSO,
            recurso_id=str(recurso_id) if recurso_id is not None else None,
            paciente_id=paciente.id,
            ip=ip,
        )


def _nota(valor: str | None) -> str | None:
    if valor is None:
        return None
    limpia = valor.strip()
    return limpia or None
