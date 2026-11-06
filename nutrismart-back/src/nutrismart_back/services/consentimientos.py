"""Flujo transaccional del aviso de privacidad y consentimiento expreso."""
from datetime import date, datetime, timezone
from hashlib import sha256
from uuid import UUID

from fastapi import Depends

from nutrismart_back.core.config import settings
from nutrismart_back.core.deps import (
    get_consentimiento_repo,
    get_paciente_repo,
)
from nutrismart_back.core.exceptions import (
    Conflicto,
    NoEncontrado,
    Prohibido,
    ServicioNoDisponible,
    Validacion,
)
from nutrismart_back.models.consentimientos import Consentimiento
from nutrismart_back.models.pacientes import EstadoVinculo, Paciente
from nutrismart_back.models.usuarios import Usuario
from nutrismart_back.repositories.consentimientos import ConsentimientoRepository
from nutrismart_back.repositories.pacientes import PacienteRepository
from nutrismart_back.schemas.consentimientos import (
    AvisoPrivacidadRespuesta,
    ConsentimientoAceptar,
    ConsentimientoRespuesta,
)
from nutrismart_back.schemas.pacientes import PacienteRespuesta
from nutrismart_back.services.bitacora import BitacoraService


class ConsentimientoService:
    def __init__(
        self,
        consentimientos: ConsentimientoRepository = Depends(get_consentimiento_repo),
        pacientes: PacienteRepository = Depends(get_paciente_repo),
        bitacora: BitacoraService = Depends(),
    ) -> None:
        self.consentimientos = consentimientos
        self.pacientes = pacientes
        self.bitacora = bitacora

    @staticmethod
    def aviso_vigente() -> AvisoPrivacidadRespuesta:
        version = settings.aviso_privacidad_version
        texto = settings.aviso_privacidad_texto
        if not version or not version.strip() or not texto or not texto.strip():
            raise ServicioNoDisponible(
                "El aviso de privacidad vigente aún no está configurado"
            )
        return AvisoPrivacidadRespuesta(
            version=version,
            texto=texto,
            sha256=sha256(texto.encode("utf-8")).hexdigest(),
        )

    async def aceptar_vinculo(
        self,
        usuario: Usuario,
        paciente: Paciente,
        data: ConsentimientoAceptar,
        *,
        ip: str | None,
    ) -> PacienteRespuesta:
        paciente_bloqueado = await self.pacientes.get_por_id_bloqueado(paciente.id)
        if paciente_bloqueado is None:
            raise NoEncontrado("Perfil de paciente no encontrado")
        paciente = paciente_bloqueado
        aviso = self.aviso_vigente()
        if data.aviso_version != aviso.version:
            raise Conflicto("El aviso cambió. Consulta y acepta la versión vigente")
        self._validar_mayoria_de_edad(paciente.fecha_nacimiento)
        if paciente.estado_vinculo not in (
            EstadoVinculo.pendiente,
            EstadoVinculo.activo,
        ):
            raise Conflicto("No hay un vínculo pendiente por aceptar")
        if paciente.estado_vinculo == EstadoVinculo.pendiente and paciente.nutriologo_id is None:
            raise Conflicto("No hay un vínculo pendiente por aceptar")

        consentimiento = await self.consentimientos.obtener_vigente(
            paciente.id, aviso.version
        )
        if consentimiento is None:
            consentimiento = await self.consentimientos.crear(
                Consentimiento(
                    paciente_id=paciente.id,
                    usuario_id=usuario.id,
                    aviso_version=aviso.version,
                    aviso_texto=aviso.texto,
                    aviso_sha256=aviso.sha256,
                    acepto_aviso_privacidad=data.acepto_aviso_privacidad,
                    consintio_datos_sensibles=data.consiento_datos_sensibles,
                    ip_aceptacion=ip,
                )
            )

        paciente.estado_vinculo = EstadoVinculo.activo
        paciente.consentimiento_pendiente = False
        await self.bitacora.registrar(
            usuario_id=usuario.id,
            accion="aceptar_aviso_y_vinculo",
            recurso="consentimientos",
            recurso_id=str(consentimiento.id),
            paciente_id=paciente.id,
            ip=ip,
        )
        await self.consentimientos.commit()
        return PacienteRespuesta.model_validate(paciente)

    async def listar(
        self, usuario: Usuario, paciente: Paciente, *, ip: str | None
    ) -> list[ConsentimientoRespuesta]:
        registros = await self.consentimientos.listar_de_paciente(paciente.id)
        await self.bitacora.registrar(
            usuario_id=usuario.id,
            accion="leer_consentimientos",
            recurso="consentimientos",
            paciente_id=paciente.id,
            ip=ip,
        )
        await self.consentimientos.commit()
        return [ConsentimientoRespuesta.model_validate(registro) for registro in registros]

    async def revocar(
        self,
        usuario: Usuario,
        paciente: Paciente,
        consentimiento_id: UUID,
        *,
        ip: str | None,
    ) -> ConsentimientoRespuesta:
        consentimiento = await self.consentimientos.obtener_de_paciente(
            consentimiento_id, paciente.id
        )
        if consentimiento is None:
            raise NoEncontrado("Consentimiento no encontrado")
        if consentimiento.revocado_en is not None:
            return ConsentimientoRespuesta.model_validate(consentimiento)
        ultimo = await self.consentimientos.obtener_ultimo_no_revocado(paciente.id)
        if ultimo is not None and ultimo.id != consentimiento.id:
            raise Conflicto(
                "Este consentimiento fue sustituido; consulta tu historial y revoca el vigente"
            )

        consentimiento.revocado_en = datetime.now(timezone.utc)
        paciente.estado_vinculo = EstadoVinculo.revocado
        paciente.nutriologo_id = None
        paciente.nutriologo = None
        paciente.consentimiento_pendiente = False
        await self.bitacora.registrar(
            usuario_id=usuario.id,
            accion="revocar_consentimiento",
            recurso="consentimientos",
            recurso_id=str(consentimiento.id),
            paciente_id=paciente.id,
            ip=ip,
        )
        await self.consentimientos.commit()
        return ConsentimientoRespuesta.model_validate(consentimiento)

    @staticmethod
    def _validar_mayoria_de_edad(fecha_nacimiento: date | None) -> None:
        if fecha_nacimiento is None:
            raise Validacion(
                "Registra tu fecha de nacimiento antes de aceptar el vínculo"
            )
        hoy = date.today()
        if fecha_nacimiento > hoy:
            raise Validacion("La fecha de nacimiento no puede ser futura")
        edad = hoy.year - fecha_nacimiento.year - (
            (hoy.month, hoy.day) < (fecha_nacimiento.month, fecha_nacimiento.day)
        )
        if edad < 18:
            raise Prohibido(
                "El registro de pacientes menores de 18 años aún no está habilitado"
            )
