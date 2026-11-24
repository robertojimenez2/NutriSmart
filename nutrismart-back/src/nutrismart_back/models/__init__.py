"""Modelos SQLAlchemy registrados para metadata y migraciones."""
from nutrismart_back.models.antropometria import Antropometria
from nutrismart_back.models.base import Base
from nutrismart_back.models.bitacora import Bitacora
from nutrismart_back.models.consentimientos import Consentimiento
from nutrismart_back.models.importaciones import EstadoImportacion, Importacion
from nutrismart_back.models.invitaciones import EstadoInvitacion, Invitacion
from nutrismart_back.models.laboratorios import (
    Analito,
    Laboratorio,
    ResultadoLaboratorio,
)
from nutrismart_back.models.limites_autenticacion import LimiteAutenticacion
from nutrismart_back.models.menus import (
    AsignacionMenu,
    ComidaGuardada,
    EstadoMenu,
    Menu,
    TipoMenu,
)
from nutrismart_back.models.nutriologos import EstadoSolicitud, Nutriologo, SolicitudCambio
from nutrismart_back.models.pacientes import EstadoVinculo, Paciente
from nutrismart_back.models.restricciones import RestriccionPaciente
from nutrismart_back.models.usuarios import (
    EstadoUsuario,
    RefreshToken,
    RolUsuario,
    TokenRecuperacion,
    Usuario,
)

__all__ = [
    "Analito",
    "Antropometria",
    "AsignacionMenu",
    "Base",
    "Bitacora",
    "ComidaGuardada",
    "Consentimiento",
    "EstadoImportacion",
    "EstadoInvitacion",
    "EstadoMenu",
    "EstadoSolicitud",
    "EstadoUsuario",
    "EstadoVinculo",
    "Importacion",
    "Invitacion",
    "Laboratorio",
    "LimiteAutenticacion",
    "Menu",
    "Nutriologo",
    "Paciente",
    "RefreshToken",
    "RestriccionPaciente",
    "ResultadoLaboratorio",
    "RolUsuario",
    "SolicitudCambio",
    "TipoMenu",
    "TokenRecuperacion",
    "Usuario",
]
