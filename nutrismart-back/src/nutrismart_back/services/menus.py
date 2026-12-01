"""Reglas de menús, cálculo y asignación. Sin acceso directo a bases de datos."""
from copy import deepcopy
from datetime import date, datetime, timezone
import random
from typing import Any
from uuid import UUID, uuid4

from fastapi import Depends

from nutrismart_back.core.deps import (
    get_menu_repo,
    get_nutriologo_repo,
    get_paciente_repo,
)
from nutrismart_back.core.exceptions import Conflicto, NoEncontrado, Validacion
from nutrismart_back.domain.calculo.generador import (
    AlimentoGenerable,
    ComidaObjetivo,
    MenuGenerado,
    ObjetivoDiario,
    generar_intento,
)
from nutrismart_back.domain.calculo.motor import (
    Nutrimentos,
    Resultado,
    aporte_porcion,
    sumar,
)
from nutrismart_back.models.menus import (
    AsignacionMenu,
    ComidaGuardada,
    EstadoMenu,
    Menu,
    TipoMenu,
)
from nutrismart_back.models.pacientes import Paciente
from nutrismart_back.models.usuarios import Usuario
from nutrismart_back.repositories.menus import MenuRepository
from nutrismart_back.repositories.nutriologos import NutriologoRepository
from nutrismart_back.repositories.pacientes import PacienteRepository
from nutrismart_back.schemas.comunes import Page
from nutrismart_back.schemas.restricciones import (
    EvaluacionRestricciones,
    EvaluacionSolicitud,
)
from nutrismart_back.schemas.menus import (
    AjusteManualCrear,
    AsignacionMenuRespuesta,
    CalculoIngrediente,
    CalculoPreviewCrear,
    Comida,
    ComidaActualizar,
    ComidaCrear,
    ComidaGuardadaActualizar,
    ComidaGuardadaCrear,
    ComidaGuardadaRespuesta,
    DiaMenu,
    EstructuraMenu,
    Ingrediente,
    MenuActualizar,
    MenuAsignar,
    MenuCrear,
    MenuGeneradoRespuesta,
    MenuGenerar,
    MenuPacienteRespuesta,
    MenuRespuesta,
    Platillo,
)
from nutrismart_back.services.alimentos import AlimentoService
from nutrismart_back.services.bitacora import BitacoraService
from nutrismart_back.services.exportacion import (
    ArchivoExportado,
    FormatoExportacion,
    exportar,
    plan_desde_asignacion,
    plan_desde_menu,
)
from nutrismart_back.services.restricciones import RestriccionService


class MenuService:
    def __init__(
        self,
        repo: MenuRepository = Depends(get_menu_repo),
        nutriologos: NutriologoRepository = Depends(get_nutriologo_repo),
        pacientes: PacienteRepository = Depends(get_paciente_repo),
        alimentos: AlimentoService = Depends(),
        bitacora: BitacoraService = Depends(),
        restricciones: RestriccionService = Depends(),
    ) -> None:
        self.repo = repo
        self.nutriologos = nutriologos
        self.pacientes = pacientes
        self.alimentos = alimentos
        self.bitacora = bitacora
        self.restricciones = restricciones

    async def listar(
        self, usuario: Usuario, *, page: int, size: int, ip: str | None
    ) -> Page[MenuRespuesta]:
        items = await self.repo.listar(usuario.id, page=page, size=size)
        total = await self.repo.contar(usuario.id)
        await self._auditar(usuario, "leer", None, ip=ip)
        await self.repo.commit()
        return Page(
            items=[_respuesta(menu) for menu in items],
            total=total,
            page=page,
            size=size,
        )

    async def crear(
        self, usuario: Usuario, data: MenuCrear, *, ip: str | None
    ) -> MenuRespuesta:
        _validar_tipo_estructura(data.tipo, data.estructura)
        nutriologo = await self.nutriologos.get_by_usuario_id(usuario.id)
        if nutriologo is None:
            raise NoEncontrado("Perfil de nutriólogo no encontrado")
        estructura = _limpiar_snapshots(data.estructura)
        menu = Menu(
            nutriologo_id=nutriologo.id,
            nombre=data.nombre,
            descripcion=data.descripcion,
            tipo=data.tipo,
            estado=EstadoMenu.borrador,
            version=1,
            estructura=estructura.model_dump(mode="json"),
            schema_version=1,
            totales=None,
            calculado_version=None,
            ajustes_manuales=[],
            ciclo_dias=(
                len(estructura.dias)
                if data.tipo == TipoMenu.ciclico
                else None
            ),
            fecha_inicio=data.fecha_inicio,
        )
        await self.repo.crear(menu)
        await self._auditar(usuario, "crear", menu.id, ip=ip)
        await self.repo.commit()
        return _respuesta(menu)

    async def generar(
        self, usuario: Usuario, data: MenuGenerar, *, ip: str | None
    ) -> MenuGeneradoRespuesta:
        paciente = await self.pacientes.get_activo_de_nutriologo(
            data.paciente_id, usuario.id
        )
        if paciente is None:
            raise NoEncontrado("Paciente no encontrado")
        nutriologo = await self.nutriologos.get_by_usuario_id(usuario.id)
        if nutriologo is None:
            raise NoEncontrado("Perfil de nutriólogo no encontrado")
        documentos = await self.alimentos.obtener_por_ids(data.alimentos, usuario)
        if set(documentos) != set(data.alimentos):
            raise Validacion(
                "Uno o más alimentos no existen, están inactivos o no son accesibles"
            )

        objetivo = ObjetivoDiario(
            energia_kcal=data.energia_kcal,
            proteina_g=data.proteina_g,
            lipidos_g=data.lipidos_g,
            hidratos_carbono_g=data.hidratos_carbono_g,
        )
        comidas = [
            ComidaObjetivo(
                nombre=comida.nombre,
                porcentaje_energia=comida.porcentaje_energia,
            )
            for comida in data.comidas
        ]
        alimentos = [
            AlimentoGenerable(
                alimento_id=alimento_id,
                nombre=documentos[alimento_id]["nombre"],
                por_100g=nutrimentos_por_100g(documentos[alimento_id]),
            )
            for alimento_id in data.alimentos
        ]
        restricciones = await self.restricciones.listar_modelos(paciente)
        requeridos = {
            restriccion.nutrimento
            for restriccion in restricciones
            if restriccion.estricta
        }
        menu_id = uuid4()
        rng = random.Random(data.semilla)  # nosec B311
        mejor: tuple[
            float, EstructuraMenu, Resultado, EvaluacionRestricciones, MenuGenerado
        ] | None = None
        bloqueado: tuple[
            float, EstructuraMenu, Resultado, EvaluacionRestricciones, MenuGenerado
        ] | None = None

        for _ in range(40):
            try:
                generado = generar_intento(
                    alimentos,
                    comidas,
                    objetivo,
                    rng=rng,
                    alimentos_por_comida=data.alimentos_por_comida,
                    peso_min_g=data.peso_min_g,
                    peso_max_g=data.peso_max_g,
                    nutrimentos_requeridos=requeridos,
                )
            except ValueError as exc:
                raise Validacion(str(exc)) from exc
            estructura, resultado = _estructura_generada(generado, documentos)
            evaluacion = self.restricciones.evaluar_con_lista(
                restricciones,
                resultado.totales,
                menu_id=menu_id,
                paciente_id=paciente.id,
                version=1,
            )
            candidato = (
                generado.error_objetivo,
                estructura,
                resultado,
                evaluacion,
                generado,
            )
            if evaluacion.bloqueada:
                if bloqueado is None or candidato[0] < bloqueado[0]:
                    bloqueado = candidato
                continue
            if mejor is None or candidato[0] < mejor[0]:
                mejor = candidato

        if mejor is None:
            detalle = ""
            if bloqueado is not None:
                detalle = " ".join(
                    restriccion.mensaje
                    for restriccion in bloqueado[3].restricciones
                    if restriccion.estricta and restriccion.estado != "cumple"
                )
            raise Conflicto(
                "No se pudo generar un menú que cumpla las restricciones estrictas. "
                f"{detalle} Ajusta los alimentos candidatos o las restricciones."
            )

        _, estructura, resultado, evaluacion, generado = mejor
        menu = Menu(
            id=menu_id,
            nutriologo_id=nutriologo.id,
            nombre=data.nombre,
            descripcion=data.descripcion,
            tipo=TipoMenu.diario,
            estado=EstadoMenu.calculado,
            version=1,
            estructura=estructura.model_dump(mode="json"),
            schema_version=1,
            totales={
                "nutrimentos": resultado.totales,
                "incompletos": sorted(resultado.incompletos),
                "advertencias": resultado.advertencias,
                "generacion": {
                    "objetivo": {
                        "energia_kcal": data.energia_kcal,
                        "proteina_g": data.proteina_g,
                        "lipidos_g": data.lipidos_g,
                        "hidratos_carbono_g": data.hidratos_carbono_g,
                    },
                    "error_objetivo": generado.error_objetivo,
                },
            },
            calculado_version=1,
            ajustes_manuales=[],
        )
        await self.repo.crear(menu)
        await self._auditar(
            usuario, "generar", menu.id, paciente_id=paciente.id, ip=ip
        )
        await self.repo.commit()
        return MenuGeneradoRespuesta(
            menu=_respuesta(menu),
            evaluacion_restricciones=evaluacion,
            objetivo={
                "energia_kcal": data.energia_kcal,
                "proteina_g": data.proteina_g,
                "lipidos_g": data.lipidos_g,
                "hidratos_carbono_g": data.hidratos_carbono_g,
            },
            logrado={
                clave: resultado.totales.get(clave)
                for clave in (
                    "energia_kcal",
                    "proteina_g",
                    "lipidos_g",
                    "hidratos_carbono_g",
                )
            },
            error_objetivo=generado.error_objetivo,
        )

    async def obtener(
        self, usuario: Usuario, menu_id: UUID, *, ip: str | None
    ) -> MenuRespuesta:
        menu = await self._menu_propietario(menu_id, usuario.id)
        await self._auditar(usuario, "leer", menu.id, ip=ip)
        await self.repo.commit()
        return _respuesta(menu)

    async def actualizar(
        self,
        usuario: Usuario,
        menu_id: UUID,
        data: MenuActualizar,
        *,
        ip: str | None,
    ) -> MenuRespuesta:
        menu = await self._menu_propietario(menu_id, usuario.id, bloquear=True)
        self._validar_version(menu, data.version)
        self._validar_editable(menu)
        if "nombre" in data.model_fields_set:
            menu.nombre = data.nombre or ""
        if "descripcion" in data.model_fields_set:
            menu.descripcion = data.descripcion
        if "fecha_inicio" in data.model_fields_set:
            if menu.tipo != TipoMenu.ciclico:
                raise Validacion(
                    "Solo los menús cíclicos pueden tener fecha de inicio de referencia"
                )
            menu.fecha_inicio = data.fecha_inicio
        if data.estructura is not None:
            _validar_tipo_estructura(menu.tipo, data.estructura)
            self._invalidar_calculo(menu, _limpiar_snapshots(data.estructura))
        else:
            menu.version += 1
        await self._auditar(usuario, "actualizar", menu.id, ip=ip)
        await self.repo.commit()
        return _respuesta(menu)

    async def eliminar(
        self, usuario: Usuario, menu_id: UUID, *, ip: str | None
    ) -> None:
        menu = await self._menu_propietario(menu_id, usuario.id, bloquear=True)
        cantidad = await self.repo.asignaciones_de_menu(menu.id)
        if cantidad:
            menu.estado = EstadoMenu.archivado
        else:
            menu.eliminado_en = datetime.now(timezone.utc)
        await self._auditar(usuario, "eliminar", menu.id, ip=ip)
        await self.repo.commit()

    async def listar_comidas_guardadas(
        self, usuario: Usuario, *, page: int, size: int, ip: str | None
    ) -> Page[ComidaGuardadaRespuesta]:
        items, total = await self.repo.listar_comidas_guardadas(
            usuario.id, page=page, size=size
        )
        await self._auditar_comida(usuario, "leer", None, ip=ip)
        await self.repo.commit()
        return Page(
            items=[_comida_guardada_respuesta(item) for item in items],
            total=total,
            page=page,
            size=size,
        )

    async def obtener_comida_guardada(
        self, usuario: Usuario, comida_id: UUID, *, ip: str | None
    ) -> ComidaGuardadaRespuesta:
        comida = await self._comida_guardada_propietaria(comida_id, usuario.id)
        await self._auditar_comida(usuario, "leer", comida.id, ip=ip)
        await self.repo.commit()
        return _comida_guardada_respuesta(comida)

    async def crear_comida_guardada(
        self,
        usuario: Usuario,
        data: ComidaGuardadaCrear,
        *,
        ip: str | None,
    ) -> ComidaGuardadaRespuesta:
        nutriologo = await self.nutriologos.get_by_usuario_id(usuario.id)
        if nutriologo is None:
            raise NoEncontrado("Perfil de nutriólogo no encontrado")
        platillos = _limpiar_snapshots_platillos(data.platillos)
        comida = ComidaGuardada(
            nutriologo_id=nutriologo.id,
            nombre=data.nombre,
            platillos=[platillo.model_dump(mode="json") for platillo in platillos],
        )
        await self.repo.crear_comida_guardada(comida)
        await self._auditar_comida(usuario, "crear", comida.id, ip=ip)
        await self.repo.commit()
        return _comida_guardada_respuesta(comida)

    async def actualizar_comida_guardada(
        self,
        usuario: Usuario,
        comida_id: UUID,
        data: ComidaGuardadaActualizar,
        *,
        ip: str | None,
    ) -> ComidaGuardadaRespuesta:
        comida = await self._comida_guardada_propietaria(
            comida_id, usuario.id, bloquear=True
        )
        if "nombre" in data.model_fields_set:
            comida.nombre = data.nombre or ""
        if data.platillos is not None:
            comida.platillos = [
                platillo.model_dump(mode="json")
                for platillo in _limpiar_snapshots_platillos(data.platillos)
            ]
        await self._auditar_comida(usuario, "actualizar", comida.id, ip=ip)
        await self.repo.commit()
        return _comida_guardada_respuesta(comida)

    async def eliminar_comida_guardada(
        self, usuario: Usuario, comida_id: UUID, *, ip: str | None
    ) -> None:
        comida = await self._comida_guardada_propietaria(
            comida_id, usuario.id, bloquear=True
        )
        comida.eliminado_en = datetime.now(timezone.utc)
        await self._auditar_comida(usuario, "eliminar", comida.id, ip=ip)
        await self.repo.commit()

    async def agregar_comida(
        self,
        usuario: Usuario,
        menu_id: UUID,
        data: ComidaCrear,
        *,
        ip: str | None,
    ) -> MenuRespuesta:
        menu = await self._menu_propietario(menu_id, usuario.id, bloquear=True)
        self._validar_version(menu, data.version)
        self._validar_editable(menu)
        estructura = EstructuraMenu.model_validate(menu.estructura)
        comidas = [dia for dia in estructura.dias if dia.dia == data.dia]
        nueva = Comida(
            id=uuid4(), nombre=data.comida.nombre, platillos=data.comida.platillos
        )
        if comidas:
            comidas[0].comidas.append(nueva)
        else:
            estructura.dias.append(DiaMenu(dia=data.dia, comidas=[nueva]))
        _validar_tipo_estructura(menu.tipo, estructura)
        self._invalidar_calculo(menu, _limpiar_snapshots(estructura))
        await self._auditar(usuario, "agregar_comida", menu.id, ip=ip)
        await self.repo.commit()
        return _respuesta(menu)

    async def actualizar_comida(
        self,
        usuario: Usuario,
        menu_id: UUID,
        comida_id: UUID,
        data: ComidaActualizar,
        *,
        ip: str | None,
    ) -> MenuRespuesta:
        menu = await self._menu_propietario(menu_id, usuario.id, bloquear=True)
        self._validar_version(menu, data.version)
        self._validar_editable(menu)
        estructura = EstructuraMenu.model_validate(menu.estructura)
        encontrada: Comida | None = None
        for dia in estructura.dias:
            for indice, comida in enumerate(dia.comidas):
                if comida.id == comida_id:
                    encontrada = Comida(
                        id=comida_id,
                        nombre=data.comida.nombre,
                        platillos=data.comida.platillos,
                    )
                    dia.comidas.pop(indice)
                    break
            if encontrada is not None:
                if not dia.comidas:
                    estructura.dias.remove(dia)
                break
        if encontrada is None:
            raise NoEncontrado("Comida no encontrada")
        destino = next((dia for dia in estructura.dias if dia.dia == data.dia), None)
        if destino is None:
            estructura.dias.append(DiaMenu(dia=data.dia, comidas=[encontrada]))
        else:
            destino.comidas.append(encontrada)
        if menu.tipo == TipoMenu.ciclico:
            _normalizar_dias_ciclo(estructura)
        _validar_tipo_estructura(menu.tipo, estructura)
        self._invalidar_calculo(menu, _limpiar_snapshots(estructura))
        await self._auditar(usuario, "actualizar_comida", menu.id, ip=ip)
        await self.repo.commit()
        return _respuesta(menu)

    async def eliminar_comida(
        self,
        usuario: Usuario,
        menu_id: UUID,
        comida_id: UUID,
        version: int,
        *,
        ip: str | None,
    ) -> None:
        menu = await self._menu_propietario(menu_id, usuario.id, bloquear=True)
        self._validar_version(menu, version)
        self._validar_editable(menu)
        estructura = EstructuraMenu.model_validate(menu.estructura)
        for dia in list(estructura.dias):
            original = len(dia.comidas)
            dia.comidas = [comida for comida in dia.comidas if comida.id != comida_id]
            if len(dia.comidas) != original:
                if not dia.comidas:
                    estructura.dias.remove(dia)
                if not estructura.dias:
                    raise Validacion("El menú debe conservar al menos un día con comidas")
                if menu.tipo == TipoMenu.ciclico:
                    _normalizar_dias_ciclo(estructura)
                self._invalidar_calculo(menu, _limpiar_snapshots(estructura))
                await self._auditar(usuario, "eliminar_comida", menu.id, ip=ip)
                await self.repo.commit()
                return
        raise NoEncontrado("Comida no encontrada")

    async def calcular(
        self, usuario: Usuario, menu_id: UUID, *, ip: str | None
    ) -> MenuRespuesta:
        menu = await self._menu_propietario(menu_id, usuario.id, bloquear=True)
        self._validar_editable(menu)
        estructura = EstructuraMenu.model_validate(menu.estructura)
        ingredientes = [
            CalculoIngrediente(alimento_id=ingrediente.alimento_id, peso_g=ingrediente.peso_g)
            for dia in estructura.dias
            for comida in dia.comidas
            for platillo in comida.platillos
            for ingrediente in platillo.ingredientes
        ]
        resultado, estructura_calculada = await self._calcular_ingredientes(
            ingredientes, usuario, estructura
        )
        if estructura_calculada is None:
            raise RuntimeError("El cálculo de un menú debe devolver su estructura")
        menu.estructura = estructura_calculada.model_dump(mode="json")
        menu.totales = {
            "nutrimentos": resultado.totales,
            "incompletos": sorted(resultado.incompletos),
            "advertencias": resultado.advertencias,
        }
        menu.ajustes_manuales = [
            {**ajuste, "vigente": False} for ajuste in menu.ajustes_manuales
        ]
        menu.estado = EstadoMenu.calculado
        menu.calculado_version = menu.version
        await self._auditar(usuario, "calcular", menu.id, ip=ip)
        await self.repo.commit()
        return _respuesta(menu)

    async def ajustar(
        self,
        usuario: Usuario,
        menu_id: UUID,
        data: AjusteManualCrear,
        *,
        ip: str | None,
    ) -> MenuRespuesta:
        menu = await self._menu_propietario(menu_id, usuario.id, bloquear=True)
        self._validar_version(menu, data.version)
        if menu.estado != EstadoMenu.calculado or menu.calculado_version != menu.version:
            raise Conflicto("El menú debe estar calculado y vigente antes de ajustarlo")
        totales = (menu.totales or {}).get("nutrimentos", {})
        efectivos = _totales_efectivos(totales, menu.ajustes_manuales)
        historial = [
            (
                {**ajuste, "vigente": False}
                if ajuste.get("nutrimento") == data.nutrimento
                else ajuste
            )
            for ajuste in menu.ajustes_manuales
        ]
        historial.append(
            {
                "usuario_id": str(usuario.id),
                "nutrimento": data.nutrimento,
                "valor_anterior": efectivos.get(data.nutrimento),
                "valor_nuevo": data.valor_nuevo,
                "motivo": data.motivo.strip(),
                "fecha": datetime.now(timezone.utc).isoformat(),
                "vigente": True,
            }
        )
        menu.ajustes_manuales = historial
        await self._auditar(usuario, "ajustar", menu.id, ip=ip)
        await self.repo.commit()
        return _respuesta(menu)

    async def evaluar(
        self,
        usuario: Usuario,
        menu_id: UUID,
        data: EvaluacionSolicitud,
        *,
        ip: str | None,
    ) -> EvaluacionRestricciones:
        menu = await self._menu_propietario(menu_id, usuario.id)
        self._validar_calculado(menu)
        paciente = await self.pacientes.get_activo_de_nutriologo(
            data.paciente_id, usuario.id
        )
        if paciente is None:
            raise NoEncontrado("Paciente no encontrado")
        evaluacion = await self._evaluar_restricciones(menu, paciente)
        await self._auditar(
            usuario,
            "evaluar_restricciones",
            menu.id,
            paciente_id=paciente.id,
            ip=ip,
        )
        await self.repo.commit()
        return evaluacion

    async def asignar(
        self,
        usuario: Usuario,
        menu_id: UUID,
        data: MenuAsignar,
        *,
        ip: str | None,
    ) -> AsignacionMenuRespuesta:
        menu = await self._menu_propietario(menu_id, usuario.id, bloquear=True)
        self._validar_calculado(menu, mensaje="Solo se pueden asignar menús calculados y vigentes")
        paciente = await self.pacientes.get_activo_de_nutriologo(
            data.paciente_id, usuario.id
        )
        if paciente is None:
            raise NoEncontrado("Paciente no encontrado")
        evaluacion = await self._evaluar_restricciones(menu, paciente)
        if evaluacion.bloqueada:
            detalle = " ".join(
                restriccion.mensaje
                for restriccion in evaluacion.restricciones
                if restriccion.estricta and restriccion.estado != "cumple"
            )
            raise Conflicto(
                "El menú no cumple una o más restricciones estrictas. "
                f"{detalle}".strip()
            )
        snapshot = {
            "version": menu.version,
            "nombre": menu.nombre,
            "tipo": menu.tipo.value,
            "ciclo_dias": menu.ciclo_dias,
            "fecha_inicio_referencia": (
                menu.fecha_inicio.isoformat() if menu.fecha_inicio else None
            ),
            "estructura": deepcopy(menu.estructura),
            "totales": deepcopy(menu.totales),
            "totales_efectivos": _totales_efectivos(
                (menu.totales or {}).get("nutrimentos", {}), menu.ajustes_manuales
            ),
            "ajustado": any(a.get("vigente") for a in menu.ajustes_manuales),
            "ajustes_manuales": deepcopy(menu.ajustes_manuales),
            "incompletos": deepcopy((menu.totales or {}).get("incompletos", [])),
            "advertencias": deepcopy((menu.totales or {}).get("advertencias", [])),
            "evaluacion_restricciones": evaluacion.model_dump(mode="json"),
        }
        asignacion = AsignacionMenu(
            menu_id=menu.id,
            paciente_id=paciente.id,
            asignado_por=usuario.id,
            fecha_inicio=data.fecha_inicio,
            fecha_fin=data.fecha_fin,
            snapshot=snapshot,
        )
        await self.repo.crear_asignacion(asignacion)
        await self._auditar(
            usuario, "asignar", menu.id, paciente_id=paciente.id, ip=ip
        )
        await self.repo.commit()
        return _asignacion_respuesta(asignacion)

    async def listar_menus_paciente(
        self,
        usuario: Usuario,
        paciente: Paciente,
        *,
        page: int,
        size: int,
        ip: str | None,
    ) -> Page[AsignacionMenuRespuesta]:
        items, total = await self.repo.listar_asignaciones_de_nutriologo(
            paciente.id, usuario.id, page=page, size=size
        )
        await self._auditar(usuario, "leer_asignaciones", None, paciente_id=paciente.id, ip=ip)
        await self.repo.commit()
        return Page(
            items=[_asignacion_respuesta(item) for item in items],
            total=total,
            page=page,
            size=size,
        )

    async def listar_mis_menus(
        self,
        usuario: Usuario,
        paciente: Paciente,
        *,
        page: int,
        size: int,
        ip: str | None,
    ) -> Page[MenuPacienteRespuesta]:
        items, total = await self.repo.listar_asignaciones_de_paciente(
            paciente.id, page=page, size=size
        )
        await self._auditar(usuario, "leer_mis_menus", None, paciente_id=paciente.id, ip=ip)
        await self.repo.commit()
        return Page(
            items=[_menu_paciente(item) for item in items],
            total=total,
            page=page,
            size=size,
        )

    async def obtener_mi_menu(
        self,
        usuario: Usuario,
        paciente: Paciente,
        asignacion_id: UUID,
        *,
        ip: str | None,
    ) -> MenuPacienteRespuesta:
        asignacion = await self.repo.obtener_asignacion_paciente(
            asignacion_id, paciente.id
        )
        if asignacion is None:
            raise NoEncontrado("Menú asignado no encontrado")
        await self._auditar(
            usuario, "leer_mi_menu", asignacion.menu_id, paciente_id=paciente.id, ip=ip
        )
        await self.repo.commit()
        return _menu_paciente(asignacion)

    async def exportar_menu(
        self,
        usuario: Usuario,
        menu_id: UUID,
        formato: FormatoExportacion,
        *,
        ip: str | None,
    ) -> ArchivoExportado:
        menu = await self._menu_propietario(menu_id, usuario.id)
        archivo = exportar(plan_desde_menu(menu), formato)
        await self._auditar(usuario, "exportar_menu", menu.id, ip=ip)
        await self.repo.commit()
        return archivo

    async def exportar_mi_menu(
        self,
        usuario: Usuario,
        paciente: Paciente,
        asignacion_id: UUID,
        formato: FormatoExportacion,
        *,
        ip: str | None,
    ) -> ArchivoExportado:
        asignacion = await self.repo.obtener_asignacion_paciente(
            asignacion_id, paciente.id
        )
        if asignacion is None:
            raise NoEncontrado("Menú asignado no encontrado")
        archivo = exportar(plan_desde_asignacion(asignacion, paciente), formato)
        await self._auditar(
            usuario,
            "exportar_mi_menu",
            asignacion.menu_id,
            paciente_id=paciente.id,
            ip=ip,
        )
        await self.repo.commit()
        return archivo

    async def exportar_menu_de_paciente(
        self,
        usuario: Usuario,
        paciente: Paciente,
        asignacion_id: UUID,
        formato: FormatoExportacion,
        *,
        ip: str | None,
    ) -> ArchivoExportado:
        asignacion = await self.repo.obtener_asignacion_de_nutriologo(
            asignacion_id, paciente.id, usuario.id
        )
        if asignacion is None:
            raise NoEncontrado("Menú asignado no encontrado")
        archivo = exportar(plan_desde_asignacion(asignacion, paciente), formato)
        await self._auditar(
            usuario,
            "exportar_menu_paciente",
            asignacion.menu_id,
            paciente_id=paciente.id,
            ip=ip,
        )
        await self.repo.commit()
        return archivo

    async def previsualizar(
        self, usuario: Usuario, data: CalculoPreviewCrear
    ) -> dict[str, Any]:
        resultado, _ = await self._calcular_ingredientes(data.ingredientes, usuario)
        return {
            "totales": resultado.totales,
            "incompletos": sorted(resultado.incompletos),
            "advertencias": resultado.advertencias,
        }

    async def _calcular_ingredientes(
        self,
        ingredientes: list[CalculoIngrediente],
        usuario: Usuario,
        estructura: EstructuraMenu | None = None,
    ) -> tuple[Resultado, EstructuraMenu | None]:
        ids = [ingrediente.alimento_id for ingrediente in ingredientes]
        alimentos = await self.alimentos.obtener_por_ids(ids, usuario)
        if set(alimentos) != set(ids):
            raise Validacion("Uno o más alimentos no existen, están inactivos o no son accesibles")

        aportes: list[Nutrimentos] = []
        # El menú puede contener el mismo alimento con distintos pesos; el catálogo se consulta una vez.
        if estructura is None:
            for ingrediente in ingredientes:
                documento = alimentos[ingrediente.alimento_id]
                por_100g = nutrimentos_por_100g(documento)
                aportes.append(aporte_porcion(por_100g, ingrediente.peso_g))
            return sumar(aportes), None

        for dia in estructura.dias:
            for comida in dia.comidas:
                for platillo in comida.platillos:
                    for ingrediente_estructura in platillo.ingredientes:
                        documento = alimentos[ingrediente_estructura.alimento_id]
                        por_100g = nutrimentos_por_100g(documento)
                        aporte = aporte_porcion(por_100g, ingrediente_estructura.peso_g)
                        ingrediente_estructura.nombre = documento["nombre"]
                        ingrediente_estructura.nutrimentos_snapshot = {
                            "por_100g": por_100g,
                            "aporte_porcion": aporte,
                        }
                        aportes.append(aporte)
        return sumar(aportes), estructura

    async def _evaluar_restricciones(
        self, menu: Menu, paciente: Paciente
    ) -> EvaluacionRestricciones:
        base = (menu.totales or {}).get("nutrimentos")
        if not isinstance(base, dict):
            raise Conflicto("El menú debe estar calculado y vigente antes de evaluarlo")
        totales = _totales_efectivos(base, menu.ajustes_manuales)
        return await self.restricciones.evaluar(
            paciente,
            totales,
            menu_id=menu.id,
            version=menu.version,
        )

    async def _menu_propietario(
        self, menu_id: UUID, usuario_id: UUID, *, bloquear: bool = False
    ) -> Menu:
        menu = await self.repo.get_propietario(menu_id, usuario_id, bloquear=bloquear)
        if menu is None:
            raise NoEncontrado("Menú no encontrado")
        return menu

    async def _comida_guardada_propietaria(
        self, comida_id: UUID, usuario_id: UUID, *, bloquear: bool = False
    ) -> ComidaGuardada:
        comida = await self.repo.get_comida_guardada(
            comida_id, usuario_id, bloquear=bloquear
        )
        if comida is None:
            raise NoEncontrado("Comida guardada no encontrada")
        return comida

    async def _auditar_comida(
        self,
        usuario: Usuario,
        accion: str,
        recurso_id: UUID | None,
        *,
        ip: str | None,
    ) -> None:
        await self.bitacora.registrar(
            usuario_id=usuario.id,
            accion=accion,
            recurso="comidas_guardadas",
            recurso_id=str(recurso_id) if recurso_id else None,
            ip=ip,
        )

    async def _auditar(
        self,
        usuario: Usuario,
        accion: str,
        recurso_id: UUID | None,
        *,
        paciente_id: UUID | None = None,
        ip: str | None,
    ) -> None:
        await self.bitacora.registrar(
            usuario_id=usuario.id,
            accion=accion,
            recurso="menus",
            recurso_id=str(recurso_id) if recurso_id else None,
            paciente_id=paciente_id,
            ip=ip,
        )

    @staticmethod
    def _validar_version(menu: Menu, version: int) -> None:
        if menu.version != version:
            raise Conflicto("La versión del menú cambió; vuelve a cargarlo antes de editar")

    @staticmethod
    def _validar_editable(menu: Menu) -> None:
        if menu.estado == EstadoMenu.archivado:
            raise Conflicto("Un menú archivado no se puede modificar")

    @staticmethod
    def _validar_calculado(
        menu: Menu,
        *,
        mensaje: str = "El menú debe estar calculado y vigente antes de evaluarlo",
    ) -> None:
        if menu.estado != EstadoMenu.calculado or menu.calculado_version != menu.version:
            raise Conflicto(mensaje)

    @staticmethod
    def _invalidar_calculo(menu: Menu, estructura: EstructuraMenu) -> None:
        menu.estructura = estructura.model_dump(mode="json")
        menu.ciclo_dias = (
            len(estructura.dias) if menu.tipo == TipoMenu.ciclico else None
        )
        menu.version += 1
        menu.estado = EstadoMenu.borrador
        menu.totales = None
        menu.ajustes_manuales = [
            {**ajuste, "vigente": False} for ajuste in menu.ajustes_manuales
        ]


def _estructura_generada(
    generado: MenuGenerado, documentos: dict[str, dict[str, Any]]
) -> tuple[EstructuraMenu, Resultado]:
    aportes: list[Nutrimentos] = []
    comidas: list[Comida] = []
    for comida in generado.comidas:
        platillos: list[Platillo] = []
        for platillo in comida.platillos:
            ingredientes: list[Ingrediente] = []
            for ingrediente in platillo.ingredientes:
                documento = documentos[ingrediente.alimento_id]
                por_100g = nutrimentos_por_100g(documento)
                aporte = aporte_porcion(por_100g, ingrediente.peso_g)
                aportes.append(aporte)
                ingredientes.append(
                    Ingrediente(
                        alimento_id=ingrediente.alimento_id,
                        nombre=documento["nombre"],
                        peso_g=ingrediente.peso_g,
                        nutrimentos_snapshot={
                            "por_100g": por_100g,
                            "aporte_porcion": aporte,
                        },
                    )
                )
            platillos.append(
                Platillo(nombre=platillo.nombre, ingredientes=ingredientes)
            )
        comidas.append(Comida(nombre=comida.nombre, platillos=platillos))
    estructura = EstructuraMenu(dias=[DiaMenu(dia=1, comidas=comidas)])
    return estructura, sumar(aportes)


def _validar_tipo_estructura(tipo: TipoMenu, estructura: EstructuraMenu) -> None:
    if tipo == TipoMenu.diario and (
        len(estructura.dias) != 1 or estructura.dias[0].dia != 1
    ):
        raise Validacion("Un menú diario debe contener únicamente el día 1")
    if tipo == TipoMenu.semanal and len(estructura.dias) > 7:
        raise Validacion("Un menú semanal no puede contener más de 7 días")
    if tipo == TipoMenu.ciclico:
        numeros = sorted(dia.dia for dia in estructura.dias)
        if numeros != list(range(1, len(numeros) + 1)):
            raise Validacion(
                "Los días de un menú cíclico deben ser consecutivos desde 1"
            )


def _normalizar_dias_ciclo(estructura: EstructuraMenu) -> None:
    ordenados = sorted(estructura.dias, key=lambda dia: dia.dia)
    for numero, dia in enumerate(ordenados, start=1):
        dia.dia = numero
    estructura.dias = ordenados


def _limpiar_snapshots(estructura: EstructuraMenu) -> EstructuraMenu:
    copia = EstructuraMenu.model_validate(estructura.model_dump(mode="python"))
    for dia in copia.dias:
        for comida in dia.comidas:
            for platillo in comida.platillos:
                for ingrediente in platillo.ingredientes:
                    ingrediente.nutrimentos_snapshot = None
    return copia


def _limpiar_snapshots_platillos(platillos: list[Platillo]) -> list[Platillo]:
    copia = [
        Platillo.model_validate(platillo.model_dump(mode="python"))
        for platillo in platillos
    ]
    for platillo in copia:
        for ingrediente in platillo.ingredientes:
            ingrediente.nutrimentos_snapshot = None
    return copia


def _comida_guardada_respuesta(
    comida: ComidaGuardada,
) -> ComidaGuardadaRespuesta:
    return ComidaGuardadaRespuesta(
        id=comida.id,
        nombre=comida.nombre,
        platillos=[Platillo.model_validate(item) for item in comida.platillos],
        creado_en=comida.creado_en,
        actualizado_en=comida.actualizado_en,
    )


def nutrimentos_por_100g(documento: dict[str, Any]) -> Nutrimentos:
    claves = (
        "macronutrientes", "lipidos", "vitaminas", "minerales", "otros", "indices"
    )
    return {
        nombre: valor
        for grupo in claves
        for nombre, valor in documento[grupo].items()
    }


def _totales_efectivos(
    totales: dict[str, float | None], ajustes: list[dict[str, Any]]
) -> dict[str, float | None]:
    efectivos = dict(totales)
    for ajuste in ajustes:
        if ajuste.get("vigente"):
            efectivos[ajuste["nutrimento"]] = ajuste["valor_nuevo"]
    return efectivos


def _respuesta(menu: Menu) -> MenuRespuesta:
    totales = menu.totales
    base = (totales or {}).get("nutrimentos")
    ajustes_vigentes = any(ajuste.get("vigente") for ajuste in menu.ajustes_manuales)
    return MenuRespuesta(
        id=menu.id,
        nutriologo_id=menu.nutriologo_id,
        nombre=menu.nombre,
        descripcion=menu.descripcion,
        tipo=menu.tipo,
        estado=menu.estado,
        version=menu.version,
        estructura=EstructuraMenu.model_validate(menu.estructura),
        schema_version=menu.schema_version,
        totales=totales,
        calculado_version=menu.calculado_version,
        ajustes_manuales=menu.ajustes_manuales,
        totales_efectivos=(
            _totales_efectivos(base, menu.ajustes_manuales) if base is not None else None
        ),
        ajustado=ajustes_vigentes,
        ciclo_dias=menu.ciclo_dias,
        fecha_inicio=menu.fecha_inicio,
        creado_en=menu.creado_en,
        actualizado_en=menu.actualizado_en,
    )


def _asignacion_respuesta(asignacion: AsignacionMenu) -> AsignacionMenuRespuesta:
    evaluacion = asignacion.snapshot.get("evaluacion_restricciones")
    return AsignacionMenuRespuesta(
        id=asignacion.id,
        menu_id=asignacion.menu_id,
        paciente_id=asignacion.paciente_id,
        fecha_inicio=asignacion.fecha_inicio,
        fecha_fin=asignacion.fecha_fin,
        snapshot=asignacion.snapshot,
        evaluacion_restricciones=(
            EvaluacionRestricciones.model_validate(evaluacion)
            if isinstance(evaluacion, dict)
            else None
        ),
        asignado_en=asignacion.asignado_en,
    )


def _menu_paciente(asignacion: AsignacionMenu) -> MenuPacienteRespuesta:
    snapshot: dict[str, Any] = {
        clave: deepcopy(asignacion.snapshot[clave])
        for clave in (
            "version", "estructura", "totales", "totales_efectivos",
            "incompletos", "advertencias", "ciclo_dias",
            "fecha_inicio_referencia",
        )
        if clave in asignacion.snapshot
    }
    ciclo_dias = asignacion.snapshot.get("ciclo_dias")
    ciclo = ciclo_dias if isinstance(ciclo_dias, int) else None
    return MenuPacienteRespuesta(
        id=asignacion.id,
        menu_id=asignacion.menu_id,
        nombre=asignacion.snapshot.get("nombre", ""),
        tipo=asignacion.snapshot.get("tipo", TipoMenu.diario.value),
        ciclo_dias=ciclo,
        dia_ciclo_actual=_dia_ciclo_actual(asignacion.fecha_inicio, ciclo),
        fecha_inicio=asignacion.fecha_inicio,
        fecha_fin=asignacion.fecha_fin,
        snapshot=snapshot,
        asignado_en=asignacion.asignado_en,
    )


def _dia_ciclo_actual(fecha_inicio: date, ciclo_dias: int | None) -> int | None:
    if ciclo_dias is None or ciclo_dias < 1:
        return None
    hoy = date.today()
    if hoy < fecha_inicio:
        return None
    return (hoy - fecha_inicio).days % ciclo_dias + 1
