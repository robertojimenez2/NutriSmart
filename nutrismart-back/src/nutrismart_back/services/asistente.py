"""Reglas del asistente: solo propone; la nutrióloga decide (RF28)."""
from datetime import date, datetime, timedelta, timezone
import json
import logging
import re
from typing import Any
from uuid import UUID, uuid4

from fastapi import Depends
from pydantic import ValidationError

from nutrismart_back.core.config import settings
from nutrismart_back.core.deps import (
    get_antropometria_repo,
    get_asistente_repo,
    get_laboratorio_repo,
    get_paciente_repo,
    get_restriccion_repo,
)
from nutrismart_back.core.exceptions import (
    Conflicto,
    NoEncontrado,
    ServicioNoDisponible,
    Validacion,
)
from nutrismart_back.domain.asistente.anonimizacion import (
    anonimizar,
    identificadores_de_paciente,
)
from nutrismart_back.domain.calculo.antropometria import calcular_imc
from nutrismart_back.models.pacientes import Paciente
from nutrismart_back.models.usuarios import Usuario
from nutrismart_back.repositories.antropometria import AntropometriaRepository
from nutrismart_back.repositories.asistente import AsistenteRepository
from nutrismart_back.repositories.laboratorios import LaboratorioRepository
from nutrismart_back.repositories.pacientes import PacienteRepository
from nutrismart_back.repositories.restricciones import RestriccionRepository
from nutrismart_back.schemas.asistente import (
    ContenidoPropuesta,
    ConversacionResumen,
    ConversacionRespuesta,
    EnvioMensajeRespuesta,
    MensajeRespuesta,
    PropuestaGenerada,
    PropuestaResumen,
    PropuestaRespuesta,
)
from nutrismart_back.schemas.comunes import Page
from nutrismart_back.schemas.menus import (
    CalculoIngrediente,
    CalculoPreviewCrear,
    Ingrediente,
    MenuCrear,
)
from nutrismart_back.services.alimentos import AlimentoService
from nutrismart_back.services.asistente_llm import ProveedorLLM
from nutrismart_back.services.bitacora import BitacoraService
from nutrismart_back.services.menus import MenuService, nutrimentos_por_100g
from nutrismart_back.services.restricciones import RestriccionService

logger = logging.getLogger(__name__)

INSTRUCCIONES = """Eres un asistente de apoyo para nutriólogas. No eres el profesional
responsable y nunca aplicas cambios: solo propones. No inventes datos clínicos.
Usa exclusivamente los alimentos incluidos en el contexto y sus identificadores.
No incluyas nombres, correos, teléfonos, fechas de nacimiento ni otros datos
identificables. Si faltan datos, dilo; no supongas valores. Revisa restricciones
y laboratorios disponibles, pero no emitas diagnósticos ni sustituyas el juicio
clínico. Responde en español.

Devuelve SOLO un objeto JSON con esta forma:
{
  "respuesta": "explicación breve para la nutrióloga",
  "propuesta": null
}
o, si propones un menú:
{
  "respuesta": "explicación breve",
  "propuesta": {
    "titulo": "título breve",
    "resumen": "qué contiene y qué debe revisar la nutrióloga",
    "advertencias": ["..."],
    "menu": {
      "nombre": "nombre del menú",
      "descripcion": null,
      "tipo": "diario",
      "fecha_inicio": null,
      "estructura": {
        "dias": [{
          "dia": 1,
          "comidas": [{
            "nombre": "Desayuno",
            "platillos": [{
              "nombre": "Platillo",
              "ingredientes": [{
                "alimento_id": "identificador exacto del contexto",
                "nombre": "nombre exacto",
                "peso_g": 100
              }]
            }]
          }]
        }]
      }
    }
  }
}
No agregues ids de comidas ni platillos. La propuesta queda pendiente hasta que
la nutrióloga la acepte o rechace explícitamente."""

_SISTEMA = {"role": "system", "content": INSTRUCCIONES}


class AsistenteService:
    def __init__(
        self,
        repo: AsistenteRepository = Depends(get_asistente_repo),
        pacientes: PacienteRepository = Depends(get_paciente_repo),
        antropometria: AntropometriaRepository = Depends(get_antropometria_repo),
        laboratorios: LaboratorioRepository = Depends(get_laboratorio_repo),
        restricciones_repo: RestriccionRepository = Depends(get_restriccion_repo),
        alimentos: AlimentoService = Depends(),
        menus: MenuService = Depends(),
        restricciones: RestriccionService = Depends(),
        bitacora: BitacoraService = Depends(),
    ) -> None:
        self.repo = repo
        self.pacientes = pacientes
        self.antropometria = antropometria
        self.laboratorios = laboratorios
        self.restricciones_repo = restricciones_repo
        self.alimentos = alimentos
        self.menus = menus
        self.restricciones = restricciones
        self.bitacora = bitacora

    async def listar_conversaciones(
        self,
        usuario: Usuario,
        *,
        page: int,
        size: int,
        paciente_id: UUID | None,
    ) -> Page[ConversacionResumen]:
        paciente = await self._paciente_opcional(usuario, paciente_id)
        documentos, total = await self.repo.listar_conversaciones(
            str(usuario.id),
            page=page,
            size=size,
            paciente_ref=str(paciente.id) if paciente else None,
        )
        return Page(
            items=[_resumen_conversacion(documento) for documento in documentos],
            total=total,
            page=page,
            size=size,
        )

    async def crear_conversacion(
        self,
        usuario: Usuario,
        *,
        paciente_id: UUID | None,
        titulo: str | None,
        ip: str | None,
    ) -> ConversacionRespuesta:
        paciente = await self._paciente_opcional(usuario, paciente_id)
        ahora = _ahora()
        titulo_limpio = (titulo or "").strip() or "Consulta general"
        if paciente:
            titulo_limpio = anonimizar(
                titulo_limpio, _identificadores(paciente)
            )
        documento: dict[str, Any] = {
            "_id": str(uuid4()),
            "nutriologo_id": str(usuario.id),
            "paciente_ref": str(paciente.id) if paciente else None,
            "titulo": titulo_limpio[:160],
            "mensajes": [],
            "creado_en": ahora,
            "actualizado_en": ahora,
            "expira_en": _expira(ahora),
        }
        creada = await self.repo.crear_conversacion(documento)
        await self._auditar(
            usuario,
            "crear_conversacion_asistente",
            creada["_id"],
            paciente,
            ip,
        )
        return _respuesta_conversacion(creada)

    async def obtener_conversacion(
        self, usuario: Usuario, conversacion_id: UUID, *, ip: str | None
    ) -> ConversacionRespuesta:
        documento = await self._conversacion(usuario, conversacion_id)
        paciente = await self._paciente_ref_opcional(usuario, documento)
        await self._auditar(
            usuario,
            "leer_conversacion_asistente",
            str(conversacion_id),
            paciente,
            ip,
        )
        return _respuesta_conversacion(documento)

    async def eliminar_conversacion(
        self, usuario: Usuario, conversacion_id: UUID, *, ip: str | None
    ) -> None:
        documento = await self._conversacion(usuario, conversacion_id)
        paciente = await self._paciente_ref_opcional(usuario, documento)
        if not await self.repo.eliminar_conversacion(
            str(conversacion_id), str(usuario.id)
        ):
            raise NoEncontrado("Conversación no encontrada")
        await self._auditar(
            usuario,
            "eliminar_conversacion_asistente",
            str(conversacion_id),
            paciente,
            ip,
        )

    async def enviar_mensaje(
        self,
        usuario: Usuario,
        conversacion_id: UUID,
        *,
        contenido: str,
        proveedor: ProveedorLLM,
        ip: str | None,
    ) -> EnvioMensajeRespuesta:
        conversacion = await self._conversacion(usuario, conversacion_id)
        paciente = await self._paciente_ref_activo(usuario, conversacion)
        identificadores = _identificadores(paciente) if paciente else ()
        texto = contenido.strip()
        if not texto:
            raise Validacion("El mensaje no puede estar vacío")
        texto = anonimizar(texto, identificadores)

        memoria = await self.repo.memoria_para_contexto(
            str(usuario.id),
            paciente_ref=str(paciente.id) if paciente else None,
            limite=20,
        )
        recuerdos = [
            anonimizar(str(item["contenido"]), identificadores)
            for item in memoria
        ]
        contexto = await self._contexto(
            usuario, paciente, recuerdos, consulta=texto
        )
        historial = _historial(conversacion, identificadores)
        mensajes = [
            _SISTEMA,
            {
                "role": "system",
                "content": "Contexto clínico estructurado y anonimizado:\n"
                + json.dumps(contexto, ensure_ascii=False, default=str),
            },
            *historial,
            {"role": "user", "content": texto},
        ]
        salida = await proveedor.completar(mensajes)
        generada = _parsear_salida(salida, identificadores)

        ahora = _ahora()
        propuesta_documento: dict[str, Any] | None = None
        propuesta_id: UUID | None = None
        if generada.propuesta is not None:
            try:
                propuesta_documento = await self._preparar_propuesta(
                    usuario,
                    paciente,
                    conversacion,
                    generada.propuesta,
                    identificadores,
                    ahora,
                )
                propuesta_id = UUID(propuesta_documento["_id"])
            except (Validacion, ValidationError):
                logger.info("Propuesta del asistente descartada por validación")
                generada = generada.model_copy(
                    update={
                        "propuesta": None,
                        "respuesta": generada.respuesta
                        + "\n\nNo pude validar la propuesta de menú; "
                        "revisa la respuesta y vuelve a solicitarla.",
                    }
                )

        mensaje_usuario = {
            "id": str(uuid4()),
            "rol": "usuario",
            "contenido": texto,
            "propuesta_id": None,
            "creado_en": ahora,
        }
        mensaje_asistente = {
            "id": str(uuid4()),
            "rol": "asistente",
            "contenido": anonimizar(generada.respuesta, identificadores),
            "propuesta_id": str(propuesta_id) if propuesta_id else None,
            "creado_en": ahora,
        }

        if propuesta_documento is not None:
            await self.repo.crear_propuesta(propuesta_documento)

        titulo = _titulo_nuevo(conversacion, texto)
        actualizada = await self.repo.agregar_mensajes(
            str(conversacion_id),
            str(usuario.id),
            [mensaje_usuario, mensaje_asistente],
            actualizado_en=ahora,
            expira_en=_expira(ahora),
            max_mensajes=max(settings.asistente_max_mensajes * 2, 10),
            nuevo_titulo=titulo,
        )
        if actualizada is None:
            raise NoEncontrado("Conversación no encontrada")

        await self._auditar(
            usuario,
            "consultar_asistente",
            str(conversacion_id),
            paciente,
            ip,
        )
        return EnvioMensajeRespuesta(
            conversacion=_respuesta_conversacion(actualizada),
            propuesta=(
                _respuesta_propuesta(propuesta_documento)
                if propuesta_documento is not None
                else None
            ),
        )

    async def listar_propuestas(
        self,
        usuario: Usuario,
        *,
        page: int,
        size: int,
        estado: str | None,
        paciente_id: UUID | None,
    ) -> Page[PropuestaResumen]:
        paciente = await self._paciente_opcional(usuario, paciente_id)
        documentos, total = await self.repo.listar_propuestas(
            str(usuario.id),
            page=page,
            size=size,
            estado=estado,
            paciente_ref=str(paciente.id) if paciente else None,
        )
        return Page(
            items=[_resumen_propuesta(documento) for documento in documentos],
            total=total,
            page=page,
            size=size,
        )

    async def obtener_propuesta(
        self, usuario: Usuario, propuesta_id: UUID, *, ip: str | None
    ) -> PropuestaRespuesta:
        documento = await self._propuesta(usuario, propuesta_id)
        paciente = await self._paciente_ref_opcional(usuario, documento)
        await self._auditar(
            usuario,
            "leer_propuesta_asistente",
            str(propuesta_id),
            paciente,
            ip,
        )
        return _respuesta_propuesta(documento)

    async def aceptar_propuesta(
        self,
        usuario: Usuario,
        propuesta_id: UUID,
        *,
        motivo: str | None,
        ip: str | None,
    ) -> PropuestaRespuesta:
        documento = await self._propuesta(usuario, propuesta_id)
        if documento["estado"] == "aceptada":
            return _respuesta_propuesta(documento)
        if documento["estado"] == "rechazada":
            raise Conflicto("La propuesta ya fue rechazada")
        if documento["estado"] == "procesando":
            raise Conflicto("La propuesta se está procesando")

        ahora = _ahora()
        reclamada = await self.repo.reclamar_propuesta(
            str(propuesta_id), str(usuario.id), ahora=ahora
        )
        if reclamada is None:
            actual = await self._propuesta(usuario, propuesta_id)
            if actual["estado"] == "aceptada":
                return _respuesta_propuesta(actual)
            raise Conflicto("La propuesta ya no está pendiente")

        paciente = await self._paciente_ref_opcional(usuario, reclamada)
        menu_creado = None
        try:
            menu_crear = MenuCrear.model_validate(reclamada["menu"])
            await self._validar_menu_actual(usuario, menu_crear)
            menu_creado = await self.menus.crear(usuario, menu_crear, ip=ip)
            final = await self.repo.finalizar_propuesta(
                str(propuesta_id),
                str(usuario.id),
                estado="aceptada",
                menu_id=str(menu_creado.id),
                motivo=(motivo or "").strip() or None,
                ahora=_ahora(),
            )
            if final is None:
                raise ServicioNoDisponible(
                    "El menú se creó, pero no se pudo actualizar la propuesta"
                )
        except Exception:
            if menu_creado is None:
                await self.repo.revertir_propuesta(
                    str(propuesta_id), str(usuario.id), ahora=_ahora()
                )
            raise

        await self._auditar(
            usuario,
            "aceptar_propuesta_asistente",
            str(propuesta_id),
            paciente,
            ip,
        )
        return _respuesta_propuesta(final)

    async def rechazar_propuesta(
        self,
        usuario: Usuario,
        propuesta_id: UUID,
        *,
        motivo: str | None,
        ip: str | None,
    ) -> PropuestaRespuesta:
        documento = await self._propuesta(usuario, propuesta_id)
        if documento["estado"] == "rechazada":
            return _respuesta_propuesta(documento)
        if documento["estado"] in {"aceptada", "procesando"}:
            raise Conflicto("La propuesta ya no está pendiente")

        paciente = await self._paciente_ref_opcional(usuario, documento)
        identificadores = _identificadores(paciente) if paciente else ()
        decision = (motivo or "").strip() or None
        actualizada = await self.repo.rechazar_propuesta(
            str(propuesta_id),
            str(usuario.id),
            motivo=anonimizar(decision, identificadores) if decision else None,
            ahora=_ahora(),
        )
        if actualizada is None:
            raise Conflicto("La propuesta ya no está pendiente")
        await self._auditar(
            usuario,
            "rechazar_propuesta_asistente",
            str(propuesta_id),
            paciente,
            ip,
        )
        return _respuesta_propuesta(actualizada)

    async def listar_memoria(
        self,
        usuario: Usuario,
        *,
        page: int,
        size: int,
        paciente_id: UUID | None,
    ):
        paciente = await self._paciente_opcional(usuario, paciente_id)
        documentos, total = await self.repo.listar_memoria(
            str(usuario.id),
            page=page,
            size=size,
            paciente_ref=str(paciente.id) if paciente else None,
        )
        return Page(
            items=[_respuesta_memoria(documento) for documento in documentos],
            total=total,
            page=page,
            size=size,
        )

    async def crear_memoria(
        self,
        usuario: Usuario,
        *,
        paciente_id: UUID | None,
        contenido: str,
        ip: str | None,
    ):
        paciente = await self._paciente_opcional(usuario, paciente_id)
        texto = contenido.strip()
        if not texto:
            raise Validacion("La memoria no puede estar vacía")
        identificadores = _identificadores(paciente) if paciente else ()
        ahora = _ahora()
        documento: dict[str, Any] = {
            "_id": str(uuid4()),
            "nutriologo_id": str(usuario.id),
            "paciente_ref": str(paciente.id) if paciente else None,
            "contenido": anonimizar(texto, identificadores),
            "creado_en": ahora,
            "actualizado_en": ahora,
        }
        creada = await self.repo.crear_memoria(documento)
        await self._auditar(
            usuario, "crear_memoria_asistente", creada["_id"], paciente, ip
        )
        return _respuesta_memoria(creada)

    async def actualizar_memoria(
        self,
        usuario: Usuario,
        memoria_id: UUID,
        *,
        contenido: str,
        ip: str | None,
    ):
        documento = await self.repo.obtener_memoria(
            str(memoria_id), str(usuario.id)
        )
        if documento is None:
            raise NoEncontrado("Memoria no encontrada")
        paciente = await self._paciente_ref_opcional(usuario, documento)
        texto = contenido.strip()
        if not texto:
            raise Validacion("La memoria no puede estar vacía")
        identificadores = _identificadores(paciente) if paciente else ()
        actualizada = await self.repo.actualizar_memoria(
            str(memoria_id),
            str(usuario.id),
            contenido=anonimizar(texto, identificadores),
            actualizado_en=_ahora(),
        )
        if actualizada is None:
            raise NoEncontrado("Memoria no encontrada")
        await self._auditar(
            usuario, "actualizar_memoria_asistente", str(memoria_id), paciente, ip
        )
        return _respuesta_memoria(actualizada)

    async def eliminar_memoria(
        self, usuario: Usuario, memoria_id: UUID, *, ip: str | None
    ) -> None:
        documento = await self.repo.obtener_memoria(
            str(memoria_id), str(usuario.id)
        )
        if documento is None:
            raise NoEncontrado("Memoria no encontrada")
        paciente = await self._paciente_ref_opcional(usuario, documento)
        if not await self.repo.eliminar_memoria(str(memoria_id), str(usuario.id)):
            raise NoEncontrado("Memoria no encontrada")
        await self._auditar(
            usuario, "eliminar_memoria_asistente", str(memoria_id), paciente, ip
        )

    async def _preparar_propuesta(
        self,
        usuario: Usuario,
        paciente: Paciente | None,
        conversacion: dict[str, Any],
        contenido: ContenidoPropuesta,
        identificadores: tuple[str, ...],
        ahora: datetime,
    ) -> dict[str, Any]:
        menu = await self._normalizar_menu(usuario, contenido.menu)
        ingredientes = _ingredientes(menu)
        preview = await self.menus.previsualizar(
            usuario, CalculoPreviewCrear(ingredientes=ingredientes)
        )
        propuesta_id = uuid4()
        evaluacion = None
        if paciente is not None:
            evaluacion = await self.restricciones.evaluar(
                paciente,
                preview["totales"],
                menu_id=propuesta_id,
                version=1,
            )
        advertencias = [
            anonimizar(advertencia.strip(), identificadores)
            for advertencia in [*contenido.advertencias, *preview["advertencias"]]
            if advertencia.strip()
        ]
        return {
            "_id": str(propuesta_id),
            "nutriologo_id": str(usuario.id),
            "conversacion_id": conversacion["_id"],
            "paciente_ref": str(paciente.id) if paciente else None,
            "titulo": anonimizar(contenido.titulo, identificadores)[:160],
            "resumen": anonimizar(contenido.resumen, identificadores),
            "menu": menu.model_dump(mode="json"),
            "totales": preview["totales"],
            "evaluacion_restricciones": (
                evaluacion.model_dump(mode="json") if evaluacion else None
            ),
            "advertencias": list(dict.fromkeys(advertencias))[:20],
            "estado": "pendiente",
            "motivo_decision": None,
            "menu_id": None,
            "creado_en": ahora,
            "actualizado_en": ahora,
            "decidido_en": None,
        }

    async def _normalizar_menu(
        self, usuario: Usuario, menu: MenuCrear
    ) -> MenuCrear:
        ingredientes = _ingredientes_menu(menu)
        documentos = await self.alimentos.obtener_por_ids(
            [ingrediente.alimento_id for ingrediente in ingredientes], usuario
        )
        for ingrediente in ingredientes:
            documento = documentos.get(ingrediente.alimento_id)
            if documento is None:
                raise Validacion(
                    "La propuesta incluye un alimento inexistente o no accesible"
                )
            ingrediente.nombre = documento["nombre"]
            ingrediente.nutrimentos_snapshot = None
        return menu

    async def _validar_menu_actual(
        self, usuario: Usuario, menu: MenuCrear
    ) -> None:
        await self._normalizar_menu(usuario, menu)
        await self.menus.previsualizar(
            usuario, CalculoPreviewCrear(ingredientes=_ingredientes(menu))
        )

    async def _contexto(
        self,
        usuario: Usuario,
        paciente: Paciente | None,
        memoria: list[str],
        *,
        consulta: str,
    ) -> dict[str, Any]:
        contexto: dict[str, Any] = {
            "paciente": None,
            "antropometria_reciente": None,
            "laboratorios_recientes": [],
            "restricciones": [],
            "alimentos_candidatos": [],
            "memoria": memoria,
        }
        if paciente is not None:
            contexto["paciente"] = {
                "edad_anios": _edad(paciente.fecha_nacimiento),
                "sexo": paciente.sexo,
            }
            contexto["antropometria_reciente"] = await self._antropometria(paciente)
            contexto["laboratorios_recientes"] = await self._laboratorios(paciente)
            contexto["restricciones"] = [
                {
                    "nutrimento": restriccion.nutrimento,
                    "minimo": restriccion.minimo,
                    "maximo": restriccion.maximo,
                    "estricta": restriccion.estricta,
                }
                for restriccion in await self.restricciones_repo.listar_de_paciente(
                    paciente.id
                )
            ]
        contexto["alimentos_candidatos"] = await self._alimentos(usuario)
        return contexto

    async def _antropometria(self, paciente: Paciente) -> dict[str, Any] | None:
        registros = await self.antropometria.listar_evolucion(
            paciente.id, limite=1
        )
        if not registros:
            return None
        registro = registros[0]
        peso = float(registro.peso_kg)
        talla = float(registro.talla_cm)
        try:
            imc = calcular_imc(peso, talla)
        except ValueError:
            imc = None
        return {
            "peso_kg": peso,
            "talla_cm": talla,
            "imc": imc,
            "cintura_cm": (
                float(registro.cintura_cm)
                if registro.cintura_cm is not None
                else None
            ),
            "grasa_pct": (
                float(registro.grasa_pct)
                if registro.grasa_pct is not None
                else None
            ),
        }

    async def _laboratorios(self, paciente: Paciente) -> list[dict[str, Any]]:
        estudios = await self.laboratorios.listar_evolucion(
            paciente.id, limite=1
        )
        if not estudios:
            return []
        salida: list[dict[str, Any]] = []
        for resultado in estudios[0].resultados[:40]:
            analito = resultado.analito
            valor = float(resultado.valor)
            ref_min = float(analito.ref_min) if analito.ref_min is not None else None
            ref_max = float(analito.ref_max) if analito.ref_max is not None else None
            fuera = None
            if ref_min is not None or ref_max is not None:
                fuera = (ref_min is not None and valor < ref_min) or (
                    ref_max is not None and valor > ref_max
                )
            salida.append(
                {
                    "analito": analito.clave,
                    "nombre": analito.nombre,
                    "valor": valor,
                    "unidad": resultado.unidad_snapshot,
                    "fuera_de_referencia": fuera,
                }
            )
        return salida

    async def _alimentos(self, usuario: Usuario) -> list[dict[str, Any]]:
        limite = settings.asistente_max_alimentos_contexto
        propios = await self.alimentos.listar(
            usuario,
            q=None,
            grupo=None,
            fuente=None,
            alcance="propios",
            page=1,
            size=limite,
        )
        globales = await self.alimentos.listar(
            usuario,
            q=None,
            grupo=None,
            fuente=None,
            alcance="global",
            page=1,
            size=limite,
        )
        salida: list[dict[str, Any]] = []
        vistos: set[str] = set()
        for alimento in [*propios.items, *globales.items]:
            if alimento.id in vistos:
                continue
            vistos.add(alimento.id)
            salida.append(
                {
                    "id": alimento.id,
                    "nombre": alimento.nombre,
                    "por_100g": nutrimentos_por_100g(
                        alimento.model_dump(mode="python")
                    ),
                }
            )
            if len(salida) >= limite:
                break
        return salida

    async def _conversacion(
        self, usuario: Usuario, conversacion_id: UUID
    ) -> dict[str, Any]:
        documento = await self.repo.obtener_conversacion(
            str(conversacion_id), str(usuario.id)
        )
        if documento is None:
            raise NoEncontrado("Conversación no encontrada")
        return documento

    async def _propuesta(
        self, usuario: Usuario, propuesta_id: UUID
    ) -> dict[str, Any]:
        documento = await self.repo.obtener_propuesta(
            str(propuesta_id), str(usuario.id)
        )
        if documento is None:
            raise NoEncontrado("Propuesta no encontrada")
        return documento

    async def _paciente_opcional(
        self, usuario: Usuario, paciente_id: UUID | None
    ) -> Paciente | None:
        if paciente_id is None:
            return None
        paciente = await self.pacientes.get_activo_de_nutriologo(
            paciente_id, usuario.id
        )
        if paciente is None:
            raise NoEncontrado("Paciente no encontrado")
        return paciente

    async def _paciente_ref_opcional(
        self, usuario: Usuario, documento: dict[str, Any]
    ) -> Paciente | None:
        referencia = documento.get("paciente_ref")
        if not referencia:
            return None
        return await self.pacientes.get_activo_de_nutriologo(
            UUID(str(referencia)), usuario.id
        )

    async def _paciente_ref_activo(
        self, usuario: Usuario, conversacion: dict[str, Any]
    ) -> Paciente | None:
        referencia = conversacion.get("paciente_ref")
        if not referencia:
            return None
        paciente = await self._paciente_ref_opcional(usuario, conversacion)
        if paciente is None:
            raise Conflicto(
                "El paciente de esta conversación ya no está vinculado"
            )
        return paciente

    async def _auditar(
        self,
        usuario: Usuario,
        accion: str,
        recurso_id: str,
        paciente: Paciente | None,
        ip: str | None,
    ) -> None:
        await self.bitacora.registrar(
            usuario_id=usuario.id,
            accion=accion,
            recurso="asistente",
            recurso_id=recurso_id,
            paciente_id=paciente.id if paciente else None,
            ip=ip,
        )
        await self.bitacora.repo.commit()


def _ahora() -> datetime:
    return datetime.now(timezone.utc)


def _expira(ahora: datetime) -> datetime:
    return ahora + timedelta(days=settings.asistente_retencion_dias)


def _identificadores(paciente: Paciente | None) -> tuple[str, ...]:
    if paciente is None:
        return ()
    return identificadores_de_paciente(
        nombre=paciente.nombre,
        apellidos=paciente.apellidos,
        correo=paciente.correo,
        telefono=paciente.telefono,
    )


def _edad(fecha_nacimiento: date | None) -> int | None:
    if fecha_nacimiento is None:
        return None
    hoy = date.today()
    return hoy.year - fecha_nacimiento.year - (
        (hoy.month, hoy.day) < (fecha_nacimiento.month, fecha_nacimiento.day)
    )


def _historial(
    conversacion: dict[str, Any], identificadores: tuple[str, ...]
) -> list[dict[str, str]]:
    mensajes = conversacion.get("mensajes") or []
    seleccionados = mensajes[-settings.asistente_max_mensajes :]
    return [
        {
            "role": "assistant" if mensaje["rol"] == "asistente" else "user",
            "content": anonimizar(str(mensaje["contenido"]), identificadores),
        }
        for mensaje in seleccionados
    ]


def _titulo_nuevo(
    conversacion: dict[str, Any], texto: str
) -> str | None:
    if conversacion.get("mensajes"):
        return None
    if conversacion.get("titulo") != "Consulta general":
        return None
    titulo = re.sub(r"\s+", " ", texto).strip()
    return titulo[:80] or None


def _ingredientes_menu(menu: MenuCrear) -> list[Ingrediente]:
    return [
        ingrediente
        for dia in menu.estructura.dias
        for comida in dia.comidas
        for platillo in comida.platillos
        for ingrediente in platillo.ingredientes
    ]


def _ingredientes(menu: MenuCrear) -> list[CalculoIngrediente]:
    return [
        CalculoIngrediente(
            alimento_id=ingrediente.alimento_id,
            peso_g=ingrediente.peso_g,
        )
        for dia in menu.estructura.dias
        for comida in dia.comidas
        for platillo in comida.platillos
        for ingrediente in platillo.ingredientes
    ]


def _candidato_json(texto: str) -> str:
    limpio = texto.strip()
    if limpio.startswith("```"):
        lineas = limpio.splitlines()
        if lineas and lineas[0].startswith("```"):
            lineas = lineas[1:]
        if lineas and lineas[-1].strip() == "```":
            lineas = lineas[:-1]
        limpio = "\n".join(lineas).strip()
    inicio = limpio.find("{")
    fin = limpio.rfind("}")
    if inicio >= 0 and fin > inicio:
        return limpio[inicio : fin + 1]
    return limpio


def _parsear_salida(
    texto: str, identificadores: tuple[str, ...]
) -> PropuestaGenerada:
    candidato = _candidato_json(texto)
    try:
        datos = json.loads(candidato)
    except json.JSONDecodeError:
        return PropuestaGenerada(
            respuesta=anonimizar(texto.strip()[:12000], identificadores)
        )
    if not isinstance(datos, dict):
        return PropuestaGenerada(
            respuesta=anonimizar(texto.strip()[:12000], identificadores)
        )
    try:
        return PropuestaGenerada.model_validate(datos)
    except ValidationError:
        respuesta = datos.get("respuesta")
        if isinstance(respuesta, str) and respuesta.strip():
            return PropuestaGenerada(
                respuesta=anonimizar(respuesta.strip()[:12000], identificadores)
            )
        return PropuestaGenerada(
            respuesta=anonimizar(texto.strip()[:12000], identificadores)
        )


def _respuesta_conversacion(documento: dict[str, Any]) -> ConversacionRespuesta:
    return ConversacionRespuesta(
        id=UUID(str(documento["_id"])),
        titulo=documento["titulo"],
        paciente_id=(
            UUID(str(documento["paciente_ref"]))
            if documento.get("paciente_ref")
            else None
        ),
        mensajes=[
            MensajeRespuesta(
                id=UUID(str(mensaje["id"])),
                rol=mensaje["rol"],
                contenido=mensaje["contenido"],
                propuesta_id=(
                    UUID(str(mensaje["propuesta_id"]))
                    if mensaje.get("propuesta_id")
                    else None
                ),
                creado_en=mensaje["creado_en"],
            )
            for mensaje in documento.get("mensajes") or []
        ],
        creado_en=documento["creado_en"],
        actualizado_en=documento["actualizado_en"],
    )


def _resumen_conversacion(documento: dict[str, Any]) -> ConversacionResumen:
    mensajes = documento.get("mensajes") or []
    return ConversacionResumen(
        id=UUID(str(documento["_id"])),
        titulo=documento["titulo"],
        paciente_id=(
            UUID(str(documento["paciente_ref"]))
            if documento.get("paciente_ref")
            else None
        ),
        mensajes_count=len(mensajes),
        ultimo_mensaje=mensajes[-1]["contenido"][:160] if mensajes else None,
        creado_en=documento["creado_en"],
        actualizado_en=documento["actualizado_en"],
    )


def _resumen_propuesta(documento: dict[str, Any]) -> PropuestaResumen:
    return PropuestaResumen(
        id=UUID(str(documento["_id"])),
        conversacion_id=UUID(str(documento["conversacion_id"])),
        paciente_id=(
            UUID(str(documento["paciente_ref"]))
            if documento.get("paciente_ref")
            else None
        ),
        titulo=documento["titulo"],
        resumen=documento["resumen"],
        estado=documento["estado"],
        menu_id=(
            UUID(str(documento["menu_id"]))
            if documento.get("menu_id")
            else None
        ),
        totales=documento.get("totales"),
        creado_en=documento["creado_en"],
        actualizado_en=documento["actualizado_en"],
        decidido_en=documento.get("decidido_en"),
    )


def _respuesta_propuesta(documento: dict[str, Any]) -> PropuestaRespuesta:
    resumen = _resumen_propuesta(documento)
    return PropuestaRespuesta(
        **resumen.model_dump(),
        menu=MenuCrear.model_validate(documento["menu"]),
        evaluacion_restricciones=documento.get("evaluacion_restricciones"),
        advertencias=documento.get("advertencias") or [],
    )


def _respuesta_memoria(documento: dict[str, Any]) -> Any:
    from nutrismart_back.schemas.asistente import MemoriaRespuesta

    return MemoriaRespuesta(
        id=UUID(str(documento["_id"])),
        paciente_id=(
            UUID(str(documento["paciente_ref"]))
            if documento.get("paciente_ref")
            else None
        ),
        contenido=documento["contenido"],
        creado_en=documento["creado_en"],
        actualizado_en=documento["actualizado_en"],
    )
