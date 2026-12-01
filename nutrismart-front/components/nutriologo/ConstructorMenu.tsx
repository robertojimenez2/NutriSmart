"use client";

import Link from "next/link";
import {
  useCallback,
  useEffect,
  useId,
  useMemo,
  useRef,
  useState,
  type FormEvent,
  type KeyboardEvent,
} from "react";

import {
  Aviso,
  Boton,
  Campo,
  CampoArea,
  Dialogo,
  Esqueleto,
  Icono,
  ResumenErrores,
  useToasts,
  type ErrorFormulario,
} from "@/components/ui";
import { apiCliente } from "@/lib/api/cliente";
import { ErrorApi, mensajeDeError } from "@/lib/api/errores";
import { formatearNumero, formatearValor } from "@/lib/formato";
import type {
  Alimento,
  ComidaGuardada,
  EvaluacionRestricciones,
  Menu,
  Paciente,
  Pagina,
} from "@/lib/api/tipos";
import {
  CRITICOS,
  ETIQUETAS,
  UNIDADES,
  type ClaveNutrimento,
} from "@/lib/nutrientes";
import type { components } from "@/types/api";

import { ExportarPlan } from "@/components/menus/ExportarPlan";
import {
  SelectorFuente,
  type FuenteAlimento,
} from "./SelectorFuente";
import { VentanaInformacionNutricional } from "./VentanaInformacionNutricional";

type Estructura = components["schemas"]["EstructuraMenu"];
type Dia = Estructura["dias"][number];
type Comida = Dia["comidas"][number];
type Platillo = Comida["platillos"][number];
type Ingrediente = Platillo["ingredientes"][number];
type Preview = {
  totales: Record<string, number | null>;
  incompletos: string[];
  advertencias: string[];
};
type FilaIngrediente = {
  platilloIndice: number;
  ingredienteIndice: number;
  ingrediente: Ingrediente;
};
type DestinoBusqueda = { dia: number; comida: number };

const ESTADOS_RESTRICCION = {
  cumple: "Cumple",
  bajo: "Por debajo",
  alto: "Por encima",
  sin_dato: "Sin dato",
} as const;

const NUTRIMENTOS_AJUSTE = [
  "energia_kcal",
  "proteina_g",
  "lipidos_g",
  "hidratos_carbono_g",
  "sodio_mg",
  "potasio_mg",
  "fosforo_mg",
] as const;

function clonar(menu: Menu): Estructura {
  return structuredClone(menu.estructura);
}

function fecha(valor: string | null): string {
  if (!valor) return "Sin fecha";
  return new Intl.DateTimeFormat("es-MX", { dateStyle: "medium" }).format(
    new Date(`${valor}T12:00:00`),
  );
}

function erroresDeEstructura(
  estructura: Estructura,
  idPeso: (
    dia: number,
    comida: number,
    platillo: number,
    ingrediente: number,
  ) => string,
  baseId: string,
): ErrorFormulario[] {
  const errores: ErrorFormulario[] = [];

  for (const dia of estructura.dias) {
    const panelId = `${baseId}-panel-${dia.dia}`;
    if (dia.comidas.length === 0) {
      errores.push({
        id: panelId,
        mensaje: `Agrega al menos una comida al día ${dia.dia}.`,
      });
      continue;
    }

    dia.comidas.forEach((comida, indiceComida) => {
      if (comida.platillos.length === 0) {
        errores.push({
          id: panelId,
          mensaje: `Agrega un alimento a la comida ${comida.nombre}.`,
        });
        return;
      }

      comida.platillos.forEach((platillo, indicePlatillo) => {
        if (platillo.ingredientes.length === 0) {
          errores.push({
            id: panelId,
            mensaje: `Agrega un alimento a la comida ${comida.nombre}.`,
          });
          return;
        }
        platillo.ingredientes.forEach((ingrediente, indiceIngrediente) => {
          if (
            !Number.isFinite(ingrediente.peso_g) ||
            ingrediente.peso_g <= 0 ||
            ingrediente.peso_g > 5000
          ) {
            errores.push({
              id: idPeso(
                dia.dia,
                indiceComida,
                indicePlatillo,
                indiceIngrediente,
              ),
              mensaje: `Revisa el peso de ${ingrediente.nombre}; debe ser mayor que 0 y hasta 5000 g.`,
            });
          }
        });
      });
    });
  }
  return errores;
}

function mover<T>(lista: T[], indice: number, direccion: -1 | 1): T[] {
  const destino = indice + direccion;
  if (destino < 0 || destino >= lista.length) return lista;
  const copia = [...lista];
  [copia[indice], copia[destino]] = [copia[destino], copia[indice]];
  return copia;
}

function filasDeComida(comida: Comida): FilaIngrediente[] {
  return comida.platillos.flatMap((platillo, platilloIndice) =>
    platillo.ingredientes.map((ingrediente, ingredienteIndice) => ({
      platilloIndice,
      ingredienteIndice,
      ingrediente,
    })),
  );
}

function ingredientesDeDia(dia: Dia | undefined) {
  if (!dia) return [];
  return dia.comidas
    .flatMap((comida) =>
      comida.platillos.flatMap((platillo) =>
        platillo.ingredientes.map((ingrediente) => ({
          alimento_id: ingrediente.alimento_id,
          peso_g: ingrediente.peso_g,
        })),
      ),
    )
    .filter((ingrediente) => ingrediente.peso_g > 0);
}

function valorBase(
  alimento: Alimento,
  clave: ClaveNutrimento,
): number | null {
  if (clave === "energia_kcal") {
    return alimento.macronutrientes.energia_kcal ?? null;
  }
  if (clave === "proteina_g") {
    return alimento.macronutrientes.proteina_g ?? null;
  }
  if (clave === "potasio_mg") return alimento.minerales.potasio_mg ?? null;
  if (clave === "fosforo_mg") return alimento.minerales.fosforo_mg ?? null;
  return alimento.minerales.sodio_mg ?? null;
}

function valorSnapshot(
  ingrediente: Ingrediente,
  clave: ClaveNutrimento,
): number | null | undefined {
  const snapshot = ingrediente.nutrimentos_snapshot as
    | { por_100g?: Record<string, unknown> }
    | null
    | undefined;
  const valor = snapshot?.por_100g?.[clave];
  if (typeof valor === "number") return valor;
  if (valor === null) return null;
  return undefined;
}

function valorNutrimento(
  ingrediente: Ingrediente,
  clave: ClaveNutrimento,
  alimentos: Record<string, Alimento>,
): number | null {
  const alimento = alimentos[ingrediente.alimento_id];
  const por100 = alimento
    ? valorBase(alimento, clave)
    : valorSnapshot(ingrediente, clave);
  if (por100 === undefined || por100 === null) return null;
  return (por100 * ingrediente.peso_g) / 100;
}

function fuenteDe(alimento: Alimento | undefined): string | null {
  if (!alimento) return null;
  if (alimento.propietario_id) return "Propio";
  const dataset = alimento.fuente.dataset ?? "";
  if (dataset.toLowerCase().includes("usda")) return "USDA";
  if (alimento.fuente.tipo === "bam") return "BAM";
  if (alimento.fuente.tipo === "smae") return "SMAE";
  return alimento.fuente.tipo || null;
}

function energiaDeComida(
  comida: Comida,
  alimentos: Record<string, Alimento>,
): number | null {
  const valores = filasDeComida(comida).map((fila) =>
    valorNutrimento(fila.ingrediente, "energia_kcal", alimentos),
  );
  if (valores.length === 0 || valores.some((valor) => valor === null)) {
    return null;
  }
  return valores.reduce<number>((total, valor) => total + (valor ?? 0), 0);
}

function textoFaltantes(
  claves: ClaveNutrimento[],
  nombres: string[],
): string {
  const nutrientes = claves
    .map((clave) => ETIQUETAS[clave]?.toLowerCase() ?? clave)
    .join(", ");
  if (nombres.length === 0) {
    return `Total incompleto. Hay alimentos sin dato de ${nutrientes}, por eso no se suma como cero.`;
  }
  const cantidad = nombres.length;
  const encabezado =
    cantidad === 1
      ? "Total incompleto, falta 1 alimento."
      : `Total incompleto, faltan ${cantidad} alimentos.`;
  const lista =
    nombres.length <= 2
      ? nombres.join(" y ")
      : `${nombres.slice(0, 2).join(", ")} y ${nombres.length - 2} más`;
  return `${encabezado} ${lista} ${
    cantidad === 1 ? "no tiene" : "no tienen"
  } dato de ${nutrientes}, por eso no se suma como cero.`;
}

export function ConstructorMenu({
  menuInicial,
  pacientes,
}: {
  menuInicial: Menu;
  pacientes: Paciente[];
}) {
  const baseId = useId();
  const { mostrarToast } = useToasts();
  const [menu, setMenu] = useState(menuInicial);
  const [estructura, setEstructura] = useState<Estructura>(() =>
    clonar(menuInicial),
  );
  const [nombre, setNombre] = useState(menuInicial.nombre);
  const [descripcion, setDescripcion] = useState(menuInicial.descripcion ?? "");
  const [diaActivo, setDiaActivo] = useState(
    menuInicial.estructura.dias[0]?.dia ?? 1,
  );
  const [preview, setPreview] = useState<Preview | null>(null);
  const [previewClave, setPreviewClave] = useState<string | null>(null);
  const [estadoPreview, setEstadoPreview] = useState<
    "inactivo" | "calculando" | "listo" | "error"
  >("inactivo");
  const [guardando, setGuardando] = useState(false);
  const [calculando, setCalculando] = useState(false);
  const [conflicto, setConflicto] = useState(false);
  const [mensaje, setMensaje] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [alimentos, setAlimentos] = useState<Record<string, Alimento>>({});
  const [busqueda, setBusqueda] = useState("");
  const [fuenteBusqueda, setFuenteBusqueda] = useState<FuenteAlimento | null>(
    null,
  );
  const [resultados, setResultados] = useState<Alimento[]>([]);
  const [buscando, setBuscando] = useState(false);
  const [sinResultados, setSinResultados] = useState(false);
  const [indiceResultado, setIndiceResultado] = useState(0);
  const [destino, setDestino] = useState<DestinoBusqueda | null>(null);
  const [ajuste, setAjuste] = useState<{
    nutrimento: string;
    valor: string;
    motivo: string;
  } | null>(null);
  const [ajustando, setAjustando] = useState(false);
  const [pacienteId, setPacienteId] = useState(pacientes[0]?.id ?? "");
  const [fechaInicio, setFechaInicio] = useState(() =>
    new Date().toISOString().slice(0, 10),
  );
  const [asignando, setAsignando] = useState(false);
  const [dialogoDatos, setDialogoDatos] = useState(false);
  const [dialogoNutrientes, setDialogoNutrientes] = useState(false);
  const [dialogoAjuste, setDialogoAjuste] = useState(false);
  const [dialogoAsignar, setDialogoAsignar] = useState(false);
  const [evaluacion, setEvaluacion] =
    useState<EvaluacionRestricciones | null>(null);
  const [evaluandoRestricciones, setEvaluandoRestricciones] = useState(false);
  const [errorRestricciones, setErrorRestricciones] = useState<string | null>(
    null,
  );
  const [dialogoComidaGuardada, setDialogoComidaGuardada] = useState(false);
  const [comidasGuardadas, setComidasGuardadas] = useState<ComidaGuardada[]>([]);
  const [cargandoComidas, setCargandoComidas] = useState(false);
  const [busquedaComida, setBusquedaComida] = useState("");
  const [guardandoComida, setGuardandoComida] = useState(false);
  const [borradorNombre, setBorradorNombre] = useState(menuInicial.nombre);
  const [borradorDescripcion, setBorradorDescripcion] = useState(
    menuInicial.descripcion ?? "",
  );
  const [fechaReferencia, setFechaReferencia] = useState(
    menuInicial.fecha_inicio ?? "",
  );
  const [borradorFechaInicio, setBorradorFechaInicio] = useState(
    menuInicial.fecha_inicio ?? "",
  );
  const [intentoGuardar, setIntentoGuardar] = useState(false);
  const [intentoGuardarDatos, setIntentoGuardarDatos] = useState(false);
  const aviso = useRef<HTMLDivElement>(null);
  const solicitados = useRef<Set<string>>(new Set());
  const ultimoErrorAutoguardado = useRef<string | null>(null);

  const vigente =
    menu.estado === "calculado" && menu.calculado_version === menu.version;
  const editable = menu.estado !== "archivado";
  const dirty =
    nombre !== menu.nombre ||
    (descripcion || null) !== menu.descripcion ||
    (menu.tipo === "ciclico" &&
      (fechaReferencia || null) !== menu.fecha_inicio) ||
    JSON.stringify(estructura) !== JSON.stringify(menu.estructura);
  const valorEdicion = JSON.stringify({
    nombre,
    descripcion,
    fechaReferencia,
    estructura,
  });
  const valorEdicionRef = useRef(valorEdicion);
  useEffect(() => {
    valorEdicionRef.current = valorEdicion;
  }, [valorEdicion]);
  const idPeso = (
    diaNumero: number,
    indiceComida: number,
    indicePlatillo: number,
    indiceIngrediente: number,
  ) =>
    `${baseId}-peso-${diaNumero}-${indiceComida}-${indicePlatillo}-${indiceIngrediente}`;
  const erroresEstructura = erroresDeEstructura(estructura, idPeso, baseId);
  const erroresVisibles = intentoGuardar ? erroresEstructura : [];
  const erroresDatos: ErrorFormulario[] = intentoGuardarDatos
    ? [
        ...(borradorNombre.trim()
          ? []
          : [
              {
                id: "menu-nombre-editor",
                mensaje: "Escribe el nombre del menú.",
              },
            ]),
        ...(menu.tipo === "ciclico" && !borradorFechaInicio
          ? [
              {
                id: "menu-fecha-referencia-editor",
                mensaje: "Indica la fecha de inicio del ciclo.",
              },
            ]
          : []),
      ]
    : [];
  const maxDias = menu.tipo === "ciclico" ? 28 : 7;
  const dia =
    estructura.dias.find((item) => item.dia === diaActivo) ??
    estructura.dias[0];
  const ingredientesPreview = useMemo(
    () => ingredientesDeDia(dia),
    [dia],
  );
  const clavePreview = useMemo(
    () => JSON.stringify(ingredientesPreview),
    [ingredientesPreview],
  );
  const previewPendiente =
    ingredientesPreview.length > 0 && previewClave !== clavePreview;
  const previewVisible =
    ingredientesPreview.length > 0 && !previewPendiente ? preview : null;
  const estructuraValida = erroresEstructura.length === 0;

  const idsIngredientes = useMemo(
    () => [
      ...new Set(
        estructura.dias.flatMap((item) =>
          item.comidas.flatMap((comida) =>
            comida.platillos.flatMap((platillo) =>
              platillo.ingredientes.map(
                (ingrediente) => ingrediente.alimento_id,
              ),
            ),
          ),
        ),
      ),
    ],
    [estructura],
  );
  const claveIds = idsIngredientes.join(",");
  const fuentesUsadas = useMemo(() => {
    const nombres = new Set<string>();
    for (const id of idsIngredientes) {
      const fuente = fuenteDe(alimentos[id]);
      if (fuente) nombres.add(fuente);
    }
    return [...nombres].sort();
  }, [alimentos, idsIngredientes]);

  useEffect(() => {
    const faltantes = idsIngredientes.filter(
      (id) => !solicitados.current.has(id),
    );
    if (faltantes.length === 0) return;
    let cancelado = false;
    for (const id of faltantes) solicitados.current.add(id);
    void Promise.all(
      faltantes.map(async (id) => {
        try {
          const alimento = await apiCliente<Alimento>(
            `/api/v1/alimentos/${id}` as never,
          );
          return [id, alimento] as const;
        } catch {
          return null;
        }
      }),
    ).then((pares) => {
      if (cancelado) return;
      setAlimentos((actual) => {
        const copia = { ...actual };
        for (const par of pares) {
          if (par) copia[par[0]] = par[1];
        }
        return copia;
      });
    });
    return () => {
      cancelado = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [claveIds]);

  useEffect(() => {
    if (ingredientesPreview.length === 0) return;
    const controlador = new AbortController();
    const temporizador = window.setTimeout(async () => {
      setEstadoPreview("calculando");
      try {
        const datos = await apiCliente<Preview>("/api/v1/calculos/preview", {
          method: "POST",
          body: JSON.stringify({ ingredientes: ingredientesPreview }),
          signal: controlador.signal,
        });
        if (controlador.signal.aborted) return;
        setPreview(datos);
        setPreviewClave(clavePreview);
        setEstadoPreview("listo");
      } catch {
        if (controlador.signal.aborted) return;
        setPreview(null);
        setPreviewClave(clavePreview);
        setEstadoPreview("error");
      }
    }, 350);
    return () => {
      window.clearTimeout(temporizador);
      controlador.abort();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [clavePreview]);

  useEffect(() => {
    if (!destino) return;
    const texto = busqueda.trim();
    if (texto.length < 2) return;
    const controlador = new AbortController();
    const temporizador = window.setTimeout(async () => {
      setBuscando(true);
      setError(null);
      try {
        const consulta = new URLSearchParams({ q: texto, size: "8" });
        if (fuenteBusqueda) consulta.set("fuente", fuenteBusqueda);
        const datos = await apiCliente<Pagina<Alimento>>(
          `/api/v1/alimentos?${consulta}` as never,
          { signal: controlador.signal },
        );
        if (controlador.signal.aborted) return;
        setResultados(datos.items);
        setIndiceResultado(0);
        setSinResultados(datos.items.length === 0);
      } catch (fallo) {
        if (controlador.signal.aborted) return;
        setResultados([]);
        setSinResultados(false);
        setError(mensajeDeError(fallo));
      } finally {
        if (!controlador.signal.aborted) setBuscando(false);
      }
    }, 300);
    return () => {
      window.clearTimeout(temporizador);
      controlador.abort();
    };
  }, [busqueda, destino, fuenteBusqueda]);

  const faltantesCriticos = useMemo(() => {
    if (!previewVisible) return [];
    return CRITICOS.filter((clave) =>
      previewVisible.incompletos.includes(clave),
    ).map((clave) => {
      const nombres = [
        ...new Set(
          (dia?.comidas ?? [])
            .flatMap((comida) =>
              comida.platillos.flatMap((platillo) =>
                platillo.ingredientes.filter(
                  (ingrediente) =>
                    valorNutrimento(ingrediente, clave, alimentos) === null,
                ),
              ),
            )
            .map((ingrediente) => ingrediente.nombre),
        ),
      ];
      return { clave, nombres };
    });
  }, [alimentos, dia, previewVisible]);

  const guardar = useCallback(
    async (
      version: number,
      cambios?: {
        nombre?: string;
        descripcion?: string | null;
        fecha_inicio?: string | null;
      },
      automatico = false,
    ): Promise<boolean> => {
      if (!estructuraValida) {
        setIntentoGuardar(true);
        window.requestAnimationFrame(() =>
          document.getElementById(`${baseId}-resumen-errores`)?.focus(),
        );
        return false;
      }
      setGuardando(true);
      setError(null);
      setMensaje(null);
      setConflicto(false);
      const nombreFinal = cambios?.nombre ?? nombre;
      const descripcionFinal =
        cambios?.descripcion === undefined
          ? descripcion || null
          : cambios.descripcion;
      const fechaFinal =
        cambios?.fecha_inicio === undefined
          ? fechaReferencia || null
          : cambios.fecha_inicio;
      const edicionAlGuardar = valorEdicion;
      try {
        const actualizado = await apiCliente<Menu>(
          `/api/v1/menus/${menu.id}` as never,
          {
            method: "PATCH",
            body: JSON.stringify({
              version,
              nombre: nombreFinal,
              descripcion: descripcionFinal,
              estructura,
              ...(menu.tipo === "ciclico"
                ? { fecha_inicio: fechaFinal }
                : {}),
            }),
          },
        );
        setMenu(actualizado);
        if (valorEdicionRef.current === edicionAlGuardar) {
          setEstructura(clonar(actualizado));
          setNombre(actualizado.nombre);
          setDescripcion(actualizado.descripcion ?? "");
          setFechaReferencia(actualizado.fecha_inicio ?? "");
        }
        setIntentoGuardar(false);
        if (!automatico) {
          setMensaje("Borrador guardado. Vuelve a calcular para asignarlo.");
          mostrarToast({
            tono: "exito",
            titulo: "Cambios guardados",
            descripcion: "El borrador está actualizado.",
          });
        }
        return true;
      } catch (fallo) {
        if (fallo instanceof ErrorApi && fallo.estado === 409) {
          setConflicto(true);
        }
        setError(mensajeDeError(fallo));
        if (!automatico) aviso.current?.focus();
        return false;
      } finally {
        setGuardando(false);
      }
    },
    [
      descripcion,
      estructura,
      estructuraValida,
      fechaReferencia,
      baseId,
      menu.id,
      menu.tipo,
      mostrarToast,
      nombre,
      valorEdicion,
    ],
  );

  useEffect(() => {
    if (!dirty) {
      ultimoErrorAutoguardado.current = null;
      return;
    }
    if (!editable || !estructuraValida || guardando || conflicto) return;
    if (ultimoErrorAutoguardado.current === valorEdicion) {
      return;
    }

    const temporizador = window.setTimeout(() => {
      void guardar(menu.version, undefined, true).then((guardado) => {
        if (guardado) {
          ultimoErrorAutoguardado.current = null;
        } else {
          ultimoErrorAutoguardado.current = valorEdicion;
        }
      });
    }, 800);

    return () => window.clearTimeout(temporizador);
  }, [
    conflicto,
    dirty,
    editable,
    estructuraValida,
    guardar,
    guardando,
    menu.version,
    valorEdicion,
  ]);

  async function reintentarConVersionReciente(): Promise<void> {
    setGuardando(true);
    setError(null);
    try {
      const reciente = await apiCliente<Menu>(
        `/api/v1/menus/${menu.id}` as never,
      );
      setMenu(reciente);
      setConflicto(false);
      await guardar(reciente.version);
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
      setGuardando(false);
    }
  }

  async function calcular(): Promise<void> {
    setCalculando(true);
    setError(null);
    setMensaje(null);
    try {
      const calculado = await apiCliente<Menu>(
        `/api/v1/menus/${menu.id}/calcular` as never,
        { method: "POST" },
      );
      setMenu(calculado);
      setEstructura(clonar(calculado));
      setMensaje("Menú calculado y vigente. Ya se puede asignar.");
    } catch (fallo) {
      if (fallo instanceof ErrorApi && fallo.estado === 409) {
        setConflicto(true);
      }
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
    } finally {
      setCalculando(false);
    }
  }

  function abrirBuscador(diaNumero: number, indiceComida: number): void {
    setDestino({ dia: diaNumero, comida: indiceComida });
    setBusqueda("");
    setResultados([]);
    setSinResultados(false);
    setBuscando(false);
    setIndiceResultado(0);
    setError(null);
  }

  function cerrarBuscador(): void {
    setDestino(null);
    setBusqueda("");
    setResultados([]);
    setSinResultados(false);
    setBuscando(false);
  }

  function agregarIngrediente(alimento: Alimento): void {
    if (!destino) return;
    setEstructura((actual) => {
      const copia = structuredClone(actual);
      const diaActual = copia.dias.find((item) => item.dia === destino.dia);
      const comida = diaActual?.comidas[destino.comida];
      if (!comida) return actual;
      let platillo = comida.platillos[0];
      if (!platillo) {
        platillo = {
          id: crypto.randomUUID(),
          nombre: "Platillo 1",
          ingredientes: [],
        };
        comida.platillos.push(platillo);
      }
      platillo.ingredientes.push({
        alimento_id: alimento.id,
        nombre: alimento.nombre,
        peso_g: 100,
      });
      return copia;
    });
    solicitados.current.add(alimento.id);
    setAlimentos((actual) => ({ ...actual, [alimento.id]: alimento }));
    setBusqueda("");
    setResultados([]);
    setSinResultados(false);
    setBuscando(false);
    setIndiceResultado(0);
  }

  function cambiarPeso(
    diaNumero: number,
    indiceComida: number,
    indicePlatillo: number,
    indiceIngrediente: number,
    peso: number,
  ): void {
    setEstructura((actual) => {
      const copia = structuredClone(actual);
      const objetivo = copia.dias
        .find((item) => item.dia === diaNumero)
        ?.comidas[indiceComida]?.platillos[indicePlatillo]
        ?.ingredientes[indiceIngrediente];
      if (objetivo) objetivo.peso_g = peso;
      return copia;
    });
  }

  function quitarIngrediente(
    diaNumero: number,
    indiceComida: number,
    indicePlatillo: number,
    indiceIngrediente: number,
  ): void {
    setEstructura((actual) => {
      const copia = structuredClone(actual);
      const comida = copia.dias.find((item) => item.dia === diaNumero)
        ?.comidas[indiceComida];
      const platillo = comida?.platillos[indicePlatillo];
      if (!platillo) return actual;
      platillo.ingredientes.splice(indiceIngrediente, 1);
      if (platillo.ingredientes.length === 0) {
        comida?.platillos.splice(indicePlatillo, 1);
      }
      return copia;
    });
  }

  function moverIngrediente(
    diaNumero: number,
    indiceComida: number,
    indicePlatillo: number,
    indiceIngrediente: number,
    direccion: -1 | 1,
  ): void {
    setEstructura((actual) => {
      const copia = structuredClone(actual);
      const platillo = copia.dias.find((item) => item.dia === diaNumero)
        ?.comidas[indiceComida]?.platillos[indicePlatillo];
      if (platillo) {
        platillo.ingredientes = mover(
          platillo.ingredientes,
          indiceIngrediente,
          direccion,
        );
      }
      return copia;
    });
  }

  function agregarComida(diaNumero: number): void {
    const indiceNuevo =
      estructura.dias.find((item) => item.dia === diaNumero)?.comidas.length ??
      0;
    setEstructura((actual) => {
      const copia = structuredClone(actual);
      const diaActual = copia.dias.find((item) => item.dia === diaNumero);
      if (!diaActual) return actual;
      diaActual.comidas.push({
        id: crypto.randomUUID(),
        nombre: "Comida nueva",
        platillos: [
          {
            id: crypto.randomUUID(),
            nombre: "Platillo 1",
            ingredientes: [],
          },
        ],
      });
      return copia;
    });
    setDiaActivo(diaNumero);
    abrirBuscador(diaNumero, indiceNuevo);
  }

  function quitarComida(diaNumero: number, indice: number): void {
    setEstructura((actual) => {
      const copia = structuredClone(actual);
      const diaActual = copia.dias.find((item) => item.dia === diaNumero);
      if (!diaActual || diaActual.comidas.length <= 1) return actual;
      diaActual.comidas.splice(indice, 1);
      return copia;
    });
    cerrarBuscador();
  }

  function moverComida(
    diaNumero: number,
    indice: number,
    direccion: -1 | 1,
  ): void {
    setEstructura((actual) => {
      const copia = structuredClone(actual);
      const diaActual = copia.dias.find((item) => item.dia === diaNumero);
      if (diaActual) {
        diaActual.comidas = mover(diaActual.comidas, indice, direccion);
      }
      return copia;
    });
  }

  function cambiarComidaNombre(
    diaNumero: number,
    indice: number,
    nuevoNombre: string,
  ): void {
    setEstructura((actual) => {
      const copia = structuredClone(actual);
      const comida = copia.dias.find((item) => item.dia === diaNumero)
        ?.comidas[indice];
      if (comida) comida.nombre = nuevoNombre;
      return copia;
    });
  }

  function agregarDia(): void {
    if (menu.tipo === "diario") return;
    const siguiente = Math.max(...estructura.dias.map((item) => item.dia)) + 1;
    if (siguiente > maxDias) return;
    setEstructura((actual) => ({
      dias: [
        ...actual.dias,
        {
          dia: siguiente,
          comidas: [
            {
              id: crypto.randomUUID(),
              nombre: "Comida nueva",
              platillos: [
                {
                  id: crypto.randomUUID(),
                  nombre: "Platillo 1",
                  ingredientes: [],
                },
              ],
            },
          ],
        },
      ],
    }));
    setDiaActivo(siguiente);
    abrirBuscador(siguiente, 0);
  }

  async function abrirComidasGuardadas(): Promise<void> {
    setDialogoComidaGuardada(true);
    setBusquedaComida("");
    setCargandoComidas(true);
    setError(null);
    try {
      const datos = await apiCliente<Pagina<ComidaGuardada>>(
        "/api/v1/comidas?size=100" as never,
      );
      setComidasGuardadas(datos.items);
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
    } finally {
      setCargandoComidas(false);
    }
  }

  function agregarComidaGuardada(comida: ComidaGuardada): void {
    setEstructura((actual) => {
      const copia = structuredClone(actual);
      const diaActual = copia.dias.find((item) => item.dia === diaActivo);
      if (!diaActual) return actual;
      diaActual.comidas.push({
        id: crypto.randomUUID(),
        nombre: comida.nombre,
        platillos: comida.platillos.map((platillo) => ({
          ...platillo,
          id: crypto.randomUUID(),
          ingredientes: platillo.ingredientes.map((ingrediente) => ({
            ...ingrediente,
            nutrimentos_snapshot: null,
          })),
        })),
      });
      return copia;
    });
    setDialogoComidaGuardada(false);
    setMensaje(`"${comida.nombre}" se agregó al día ${diaActivo}.`);
  }

  async function guardarComidaEnBiblioteca(
    diaNumero: number,
    indice: number,
  ): Promise<void> {
    const comida = estructura.dias
      .find((item) => item.dia === diaNumero)
      ?.comidas[indice];
    if (!comida) return;
    if (comida.platillos.some((platillo) => platillo.ingredientes.length === 0)) {
      setError("Agrega al menos un alimento a la comida antes de guardarla.");
      aviso.current?.focus();
      return;
    }
    setGuardandoComida(true);
    setError(null);
    setMensaje(null);
    try {
      const guardada = await apiCliente<ComidaGuardada>(
        "/api/v1/comidas" as never,
        {
          method: "POST",
          body: JSON.stringify({
            nombre: comida.nombre,
            platillos: comida.platillos,
          }),
        },
      );
      setMensaje(`"${guardada.nombre}" se guardó en tus comidas.`);
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
    } finally {
      setGuardandoComida(false);
    }
  }

  async function guardarAjuste(
    evento: FormEvent<HTMLFormElement>,
  ): Promise<void> {
    evento.preventDefault();
    if (!ajuste || ajustando) return;
    setAjustando(true);
    setError(null);
    try {
      const actualizado = await apiCliente<Menu>(
        `/api/v1/menus/${menu.id}/ajustes` as never,
        {
          method: "PATCH",
          body: JSON.stringify({
            version: menu.version,
            nutrimento: ajuste.nutrimento,
            valor_nuevo: Number(ajuste.valor),
            motivo: ajuste.motivo,
          }),
        },
      );
      setMenu(actualizado);
      setAjuste(null);
      setDialogoAjuste(false);
      setMensaje("Ajuste manual registrado con su motivo.");
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
    } finally {
      setAjustando(false);
    }
  }

  useEffect(() => {
    if (!dialogoAsignar || !vigente || !pacienteId) return;
    let cancelado = false;
    void apiCliente<EvaluacionRestricciones>(
      `/api/v1/menus/${menu.id}/evaluar` as never,
      {
        method: "POST",
        body: JSON.stringify({ paciente_id: pacienteId }),
      },
    )
      .then((resultado) => {
        if (!cancelado) setEvaluacion(resultado);
      })
      .catch((fallo) => {
        if (!cancelado) setErrorRestricciones(mensajeDeError(fallo));
      })
      .finally(() => {
        if (!cancelado) setEvaluandoRestricciones(false);
      });
    return () => {
      cancelado = true;
    };
  }, [dialogoAsignar, menu.id, menu.version, pacienteId, vigente]);

  async function asignar(): Promise<void> {
    if (!pacienteId || asignando) return;
    setAsignando(true);
    setError(null);
    try {
      await apiCliente(`/api/v1/menus/${menu.id}/asignar` as never, {
        method: "POST",
        body: JSON.stringify({
          paciente_id: pacienteId,
          fecha_inicio: fechaInicio,
        }),
      });
      setMensaje("Menú asignado. El paciente recibió una copia fija.");
      cerrarDialogoAsignar();
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
    } finally {
      setAsignando(false);
    }
  }

  function abrirDialogoAsignar(): void {
    setEvaluacion(null);
    setErrorRestricciones(null);
    setEvaluandoRestricciones(true);
    setDialogoAsignar(true);
  }

  function cerrarDialogoAsignar(): void {
    setDialogoAsignar(false);
    setEvaluacion(null);
    setErrorRestricciones(null);
    setEvaluandoRestricciones(false);
  }

  function cambiarPaciente(nuevo: string): void {
    setPacienteId(nuevo);
    setEvaluacion(null);
    setErrorRestricciones(null);
    setEvaluandoRestricciones(true);
  }

  function abrirDialogoDatos(): void {
    setBorradorNombre(nombre);
    setBorradorDescripcion(descripcion);
    setBorradorFechaInicio(fechaReferencia);
    setIntentoGuardarDatos(false);
    setDialogoDatos(true);
  }

  async function guardarDatos(): Promise<void> {
    setIntentoGuardarDatos(true);
    const errores = [
      !borradorNombre.trim(),
      menu.tipo === "ciclico" && !borradorFechaInicio,
    ];
    if (errores.some(Boolean)) {
      window.requestAnimationFrame(() =>
        document.getElementById("menu-datos-resumen-errores")?.focus(),
      );
      return;
    }
    const guardado = await guardar(menu.version, {
      nombre: borradorNombre.trim(),
      descripcion: borradorDescripcion || null,
      ...(menu.tipo === "ciclico"
        ? { fecha_inicio: borradorFechaInicio || null }
        : {}),
    });
    if (guardado) setDialogoDatos(false);
  }

  function cancelarCambios(): void {
    if (!dirty || guardando) return;
    setEstructura(clonar(menu));
    setNombre(menu.nombre);
    setDescripcion(menu.descripcion ?? "");
    setFechaReferencia(menu.fecha_inicio ?? "");
    setError(null);
    setConflicto(false);
    setIntentoGuardar(false);
    ultimoErrorAutoguardado.current = null;
  }

  function abrirAjuste(): void {
    setAjuste({
      nutrimento: "energia_kcal",
      valor: String(
        previewVisible?.totales.energia_kcal ??
          menu.totales_efectivos?.energia_kcal ??
          "",
      ),
      motivo: "",
    });
    setDialogoAjuste(true);
  }

  function navegarResultados(evento: KeyboardEvent<HTMLInputElement>): void {
    if (evento.key === "ArrowDown") {
      evento.preventDefault();
      setIndiceResultado((actual) =>
        resultados.length === 0 ? 0 : (actual + 1) % resultados.length,
      );
      return;
    }
    if (evento.key === "ArrowUp") {
      evento.preventDefault();
      setIndiceResultado((actual) =>
        resultados.length === 0
          ? 0
          : (actual - 1 + resultados.length) % resultados.length,
      );
      return;
    }
    if (evento.key === "Escape") {
      evento.preventDefault();
      cerrarBuscador();
      return;
    }
    if (evento.key === "Enter") {
      evento.preventDefault();
      const elegido = resultados[indiceResultado];
      if (elegido) agregarIngrediente(elegido);
    }
  }

  const listadoId = `${baseId}-resultados`;
  const opcionActiva =
    resultados.length > 0
      ? `${baseId}-opcion-${resultados[indiceResultado]?.id}`
      : undefined;
  const desactualizado = dirty || !vigente;
  const estadoPreviewVisible =
    ingredientesPreview.length === 0
      ? "inactivo"
      : previewPendiente
        ? "calculando"
        : estadoPreview;
  const textoEstadoPreview =
    estadoPreviewVisible === "calculando"
      ? "Calculando…"
      : estadoPreviewVisible === "listo"
        ? "Cálculo actualizado"
        : estadoPreviewVisible === "error"
          ? "Sin cálculo"
          : "Sin ingredientes";
  const energiaTotal = previewVisible?.totales.energia_kcal;
  const clavesFaltantes = faltantesCriticos.map((item) => item.clave);
  const nombresFaltantes = [
    ...new Set(faltantesCriticos.flatMap((item) => item.nombres)),
  ];
  const terminoComida = busquedaComida.trim().toLocaleLowerCase("es");
  const comidasFiltradas = comidasGuardadas.filter((comida) =>
    comida.nombre.toLocaleLowerCase("es").includes(terminoComida),
  );

  function valorCritico(clave: ClaveNutrimento) {
    const valor = previewVisible?.totales[clave];
    if (valor === null || valor === undefined) return null;
    return valor;
  }

  function renderCritico(clave: ClaveNutrimento) {
    const valor = valorCritico(clave);
    const incompleto = previewVisible?.incompletos.includes(clave) ?? false;
    return (
      <div className="menu-etiqueta__fila" key={clave}>
        <span>{ETIQUETAS[clave]}</span>
        <span
          className={`menu-etiqueta__valor${
            incompleto ? " menu-etiqueta__valor--incompleto" : ""
          }`}
        >
          {valor === null ? (
            "Sin dato"
          ) : (
            <>
              {formatearNumero(valor)} {UNIDADES[clave]}
              {incompleto ? " o más" : ""}
            </>
          )}
        </span>
      </div>
    );
  }

  return (
    <div className="menu-constructor">
      <header className="menu-constructor__cabecera">
        <div className="menu-constructor__identidad">
          <nav className="menu-constructor__migas" aria-label="Ruta">
            <Link href="/nutriologo/menus">Menús</Link>
            <span aria-hidden="true">/</span>
            <span>{menu.nombre}</span>
          </nav>
          <div className="menu-constructor__titulo-fila">
            <h1 className="t-h1">{nombre}</h1>
            <span className="menu-chip">
              {menu.estado === "borrador"
                ? "Borrador"
                : menu.estado === "calculado"
                  ? "Calculado"
                  : "Archivado"}{" "}
              · versión {menu.version}
            </span>
            {menu.tipo === "ciclico" ? (
              <span className="menu-chip">
                Ciclo de {estructura.dias.length} días
              </span>
            ) : null}
            {desactualizado ? (
              <span className="menu-chip menu-chip--advertencia">
                <Icono nombre="advertencia" tamano={15} />
                Cálculo desactualizado
              </span>
            ) : (
              <span className="menu-chip menu-chip--exito">
                <Icono nombre="exito" tamano={15} />
                Cálculo vigente
              </span>
            )}
            <button
              type="button"
              className="menu-enlace"
              onClick={abrirDialogoDatos}
            >
              Editar datos
            </button>
          </div>
        </div>
        <div className="menu-constructor__acciones">
          <ExportarPlan
            urlBase={`/api/gateway/api/v1/menus/${menu.id}/exportar`}
            nombre={menu.nombre}
          />
          <Boton
            cargando={calculando}
            disabled={!editable || !estructuraValida || dirty}
            onClick={() => void calcular()}
          >
            Calcular menú
          </Boton>
          <Boton
            variante="secundario"
            disabled={!vigente || pacientes.length === 0}
            onClick={abrirDialogoAsignar}
          >
            Asignar menú
          </Boton>
        </div>
      </header>

      {dirty ? (
        <p className="menu-constructor__nota">
          Cambiaste ingredientes después del último cálculo. Recalcula para
          poder asignar.
        </p>
      ) : !vigente ? (
        <p className="menu-constructor__nota">
          Este menú aún no tiene un cálculo vigente. Guárdalo y calcúlalo para
          asignarlo.
        </p>
      ) : null}

      {!estructuraValida ? (
        <Aviso tono="advertencia" titulo="Estructura incompleta">
          Cada comida necesita al menos un alimento y cada ingrediente un peso
          mayor que 0 y hasta 5000 g.
        </Aviso>
      ) : null}
      <ResumenErrores
        id={`${baseId}-resumen-errores`}
        errores={erroresVisibles}
      />
      {dirty && estructuraValida ? (
        <Aviso tono="info" titulo="Cambios sin guardar">
          Los cambios se guardarán automáticamente. Después habrá que recalcular
          el menú antes de asignarlo.
        </Aviso>
      ) : null}

      {conflicto ? (
        <Aviso tono="peligro" titulo="La versión cambió en otra pestaña">
          Conserva tu borrador local y reintenta con la versión más reciente, o
          recarga para descartarlo.
          <div className="formulario__acciones">
            <Boton
              variante="secundario"
              cargando={guardando}
              onClick={() => void reintentarConVersionReciente()}
            >
              Conservar borrador y reintentar
            </Boton>
            <Boton
              variante="terciario"
              onClick={() => window.location.reload()}
            >
              Recargar y descartar
            </Boton>
          </div>
        </Aviso>
      ) : null}

      {error ? (
        <div ref={aviso} tabIndex={-1}>
          <Aviso tono="peligro" titulo="No se pudo completar la acción">
            {error}
          </Aviso>
        </div>
      ) : null}
      {mensaje ? (
        <Aviso tono="exito" titulo="Listo">
          {mensaje}
        </Aviso>
      ) : null}

      <div className="menu-constructor__rejilla">
        <div className="menu-constructor__contenido">
          <div className="menu-dias" role="tablist" aria-label="Días del menú">
            {estructura.dias.map((item) => {
              const seleccionado = item.dia === diaActivo;
              return (
                <button
                  key={item.dia}
                  type="button"
                  role="tab"
                  id={`${baseId}-tab-${item.dia}`}
                  aria-selected={seleccionado}
                  aria-controls={`${baseId}-panel-${item.dia}`}
                  tabIndex={seleccionado ? 0 : -1}
                  className="menu-dia-tab"
                  onClick={() => {
                    setDiaActivo(item.dia);
                    cerrarBuscador();
                  }}
                >
                  Día {item.dia}
                </button>
              );
            })}
            {menu.tipo !== "diario" &&
            estructura.dias.length < maxDias ? (
              <button
                type="button"
                className="menu-dias__agregar"
                onClick={agregarDia}
              >
                + Día
              </button>
            ) : null}
          </div>

          {estructura.dias.map((item) => (
            <div
              key={item.dia}
              role="tabpanel"
              id={`${baseId}-panel-${item.dia}`}
              aria-labelledby={`${baseId}-tab-${item.dia}`}
              hidden={item.dia !== diaActivo}
              tabIndex={0}
              className="menu-dia"
            >
              {item.dia === diaActivo
                ? item.comidas.map((comida, indiceComida) => {
                    const filas = filasDeComida(comida);
                    const energia = energiaDeComida(comida, alimentos);
                    const buscadorAbierto =
                      destino?.dia === item.dia &&
                      destino.comida === indiceComida;
                    const inputId = `${baseId}-buscar-${item.dia}-${indiceComida}`;
                    return (
                      <article
                        className="menu-comida"
                        key={comida.id ?? indiceComida}
                      >
                        <div className="menu-comida__cabecera">
                          <div className="menu-comida__titulo-grupo">
                            <input
                              className="menu-comida__nombre"
                              value={comida.nombre}
                              onChange={(evento) =>
                                cambiarComidaNombre(
                                  item.dia,
                                  indiceComida,
                                  evento.target.value,
                                )
                              }
                              aria-label={`Nombre de la comida ${
                                indiceComida + 1
                              }`}
                            />
                            <span className="menu-comida__meta">
                              {filas.length}{" "}
                              {filas.length === 1 ? "alimento" : "alimentos"}
                            </span>
                          </div>
                          <div className="menu-comida__resumen">
                            <span className="menu-comida__kcal">
                              {filas.length === 0
                                ? "Sin alimentos"
                                : energia === null
                                  ? "Sin dato"
                                  : `${formatearNumero(energia)} kcal`}
                            </span>
                            <details className="menu-opciones">
                              <summary
                                aria-label={`Opciones de ${comida.nombre}`}
                              >
                                ···
                              </summary>
                              <div className="menu-opciones__panel">
                                <button
                                  type="button"
                                  onClick={() =>
                                    moverComida(
                                      item.dia,
                                      indiceComida,
                                      -1,
                                    )
                                  }
                                  disabled={indiceComida === 0}
                                >
                                  Subir comida
                                </button>
                                <button
                                  type="button"
                                  onClick={() =>
                                    moverComida(item.dia, indiceComida, 1)
                                  }
                                  disabled={
                                    indiceComida === item.comidas.length - 1
                                  }
                                >
                                  Bajar comida
                                </button>
                                <button
                                  type="button"
                                  onClick={() =>
                                    void guardarComidaEnBiblioteca(
                                      item.dia,
                                      indiceComida,
                                    )
                                  }
                                  disabled={guardandoComida || filas.length === 0}
                                >
                                  Guardar en mis comidas
                                </button>
                                <button
                                  type="button"
                                  className="menu-opciones__peligro"
                                  onClick={() =>
                                    quitarComida(item.dia, indiceComida)
                                  }
                                  disabled={item.comidas.length <= 1}
                                >
                                  Quitar comida
                                </button>
                              </div>
                            </details>
                          </div>
                        </div>

                        {filas.length > 0 ? (
                          <div className="menu-tabla-scroll">
                            <table className="menu-tabla">
                              <caption className="visualmente-oculto">
                                Alimentos de {comida.nombre}
                              </caption>
                              <colgroup>
                                <col />
                                <col className="menu-col-peso" />
                                <col className="menu-col-num" />
                                <col className="menu-col-num" />
                                <col className="menu-col-num" />
                                <col className="menu-col-num" />
                                <col className="menu-col-num" />
                                <col className="menu-col-acciones" />
                              </colgroup>
                              <thead>
                                <tr>
                                  <th scope="col">Alimento</th>
                                  <th scope="col">Peso</th>
                                  <th scope="col">
                                    <span>Energía</span>
                                    <span>kcal</span>
                                  </th>
                                  <th scope="col">
                                    <span>Proteína</span>
                                    <span>g</span>
                                  </th>
                                  <th scope="col">
                                    <span>Potasio</span>
                                    <span>mg</span>
                                  </th>
                                  <th scope="col">
                                    <span>Fósforo</span>
                                    <span>mg</span>
                                  </th>
                                  <th scope="col">
                                    <span>Sodio</span>
                                    <span>mg</span>
                                  </th>
                                  <th scope="col">
                                    <span className="visualmente-oculto">
                                      Acciones
                                    </span>
                                  </th>
                                </tr>
                              </thead>
                              <tbody>
                                {comida.platillos.flatMap(
                                  (platillo, indicePlatillo) =>
                                    platillo.ingredientes.map(
                                      (ingrediente, indiceIngrediente) => {
                                        const alimento =
                                          alimentos[ingrediente.alimento_id];
                                        const fuente = fuenteDe(alimento);
                                        const energiaFila = valorNutrimento(
                                          ingrediente,
                                          "energia_kcal",
                                          alimentos,
                                        );
                                        const proteinaFila = valorNutrimento(
                                          ingrediente,
                                          "proteina_g",
                                          alimentos,
                                        );
                                        const potasioFila = valorNutrimento(
                                          ingrediente,
                                          "potasio_mg",
                                          alimentos,
                                        );
                                        const fosforoFila = valorNutrimento(
                                          ingrediente,
                                          "fosforo_mg",
                                          alimentos,
                                        );
                                        const sodioFila = valorNutrimento(
                                          ingrediente,
                                          "sodio_mg",
                                          alimentos,
                                        );
                                        const dato = (valor: number | null) =>
                                          valor === null ? (
                                            <span
                                              className="menu-dato-faltante"
                                              title="Sin dato"
                                            >
                                              Sin dato
                                            </span>
                                          ) : (
                                            formatearNumero(valor)
                                          );
                                        const pesoId = idPeso(
                                          item.dia,
                                          indiceComida,
                                          indicePlatillo,
                                          indiceIngrediente,
                                        );
                                        const errorPeso = erroresVisibles.find(
                                          (error) => error.id === pesoId,
                                        )?.mensaje;
                                        return (
                                          <tr
                                            key={`${platillo.id ?? indicePlatillo}-${ingrediente.alimento_id}-${indiceIngrediente}`}
                                          >
                                            <td>
                                              <div className="menu-alimento">
                                                <span>
                                                  {ingrediente.nombre}
                                                </span>
                                                {fuente ? (
                                                  <span className="menu-fuente">
                                                    {fuente}
                                                  </span>
                                                ) : null}
                                              </div>
                                              {comida.platillos.length > 1 ? (
                                                <span className="menu-platillo">
                                                  {platillo.nombre}
                                                </span>
                                              ) : null}
                                            </td>
                                            <td>
                                              <label className="menu-peso">
                                                <span className="visualmente-oculto">
                                                  Peso (g) de{" "}
                                                  {ingrediente.nombre}
                                                </span>
                                                <input
                                                  id={pesoId}
                                                  className="entrada"
                                                  type="number"
                                                  min="1"
                                                  max="5000"
                                                  step="1"
                                                  value={ingrediente.peso_g}
                                                  aria-invalid={
                                                    errorPeso ? true : undefined
                                                  }
                                                  aria-describedby={
                                                    errorPeso
                                                      ? `${pesoId}-error`
                                                      : undefined
                                                  }
                                                  onChange={(evento) =>
                                                    cambiarPeso(
                                                      item.dia,
                                                      indiceComida,
                                                      indicePlatillo,
                                                      indiceIngrediente,
                                                      Number(
                                                        evento.target.value,
                                                      ),
                                                    )
                                                  }
                                                />
                                                <span
                                                  className="menu-peso__unidad"
                                                  aria-hidden="true"
                                                >
                                                  g
                                                </span>
                                              </label>
                                              {errorPeso ? (
                                                <span
                                                  className="campo__error menu-peso__error"
                                                  id={`${pesoId}-error`}
                                                >
                                                  {errorPeso}
                                                </span>
                                              ) : null}
                                            </td>
                                            <td className="menu-num">
                                              {dato(energiaFila)}
                                            </td>
                                            <td className="menu-num">
                                              {dato(proteinaFila)}
                                            </td>
                                            <td className="menu-num">
                                              {dato(potasioFila)}
                                            </td>
                                            <td className="menu-num">
                                              {dato(fosforoFila)}
                                            </td>
                                            <td className="menu-num">
                                              {dato(sodioFila)}
                                            </td>
                                            <td className="menu-fila__acciones">
                                              <button
                                                type="button"
                                                aria-label={`Subir ${ingrediente.nombre}`}
                                                disabled={indiceIngrediente === 0}
                                                onClick={() =>
                                                  moverIngrediente(
                                                    item.dia,
                                                    indiceComida,
                                                    indicePlatillo,
                                                    indiceIngrediente,
                                                    -1,
                                                  )
                                                }
                                              >
                                                ↑
                                              </button>
                                              <button
                                                type="button"
                                                aria-label={`Bajar ${ingrediente.nombre}`}
                                                disabled={
                                                  indiceIngrediente ===
                                                  platillo.ingredientes.length -
                                                    1
                                                }
                                                onClick={() =>
                                                  moverIngrediente(
                                                    item.dia,
                                                    indiceComida,
                                                    indicePlatillo,
                                                    indiceIngrediente,
                                                    1,
                                                  )
                                                }
                                              >
                                                ↓
                                              </button>
                                              <button
                                                type="button"
                                                aria-label={`Quitar ${ingrediente.nombre}`}
                                                onClick={() =>
                                                  quitarIngrediente(
                                                    item.dia,
                                                    indiceComida,
                                                    indicePlatillo,
                                                    indiceIngrediente,
                                                  )
                                                }
                                              >
                                                ×
                                              </button>
                                            </td>
                                          </tr>
                                        );
                                      },
                                    ),
                                )}
                              </tbody>
                            </table>
                          </div>
                        ) : (
                          <p className="menu-comida__vacia">
                            Esta comida aún no tiene alimentos.
                          </p>
                        )}

                        {buscadorAbierto ? (
                          <div className="menu-buscador">
                            <div className="menu-buscador__fuente">
                              <SelectorFuente
                                valor={fuenteBusqueda}
                                etiqueta="Buscar en"
                                onCambiar={(fuente) => {
                                  setFuenteBusqueda(fuente);
                                  setResultados([]);
                                  setSinResultados(false);
                                  setIndiceResultado(0);
                                }}
                              />
                            </div>
                            <label
                              className="menu-buscador__campo"
                              htmlFor={inputId}
                            >
                              <span className="menu-buscador__etiqueta">
                                Agregar a {comida.nombre}
                              </span>
                              <div className="menu-buscador__control">
                                <input
                                  id={inputId}
                                  className="menu-buscador__input"
                                  role="combobox"
                                  aria-expanded={resultados.length > 0}
                                  aria-controls={listadoId}
                                  aria-autocomplete="list"
                                  aria-activedescendant={opcionActiva}
                                  autoComplete="off"
                                  autoFocus
                                  placeholder="Busca un alimento"
                                  value={busqueda}
                                  onChange={(evento) => {
                                    const texto = evento.target.value;
                                    setBusqueda(texto);
                                    setSinResultados(false);
                                    if (texto.trim().length < 2) {
                                      setResultados([]);
                                      setBuscando(false);
                                    }
                                  }}
                                  onKeyDown={navegarResultados}
                                />
                                {buscando ? (
                                  <span className="menu-buscador__estado">
                                    Buscando…
                                  </span>
                                ) : null}
                              </div>
                            </label>
                            {buscando ? (
                              <div
                                className="menu-resultados__cargando"
                                role="status"
                                aria-label="Cargando alimentos"
                              >
                                <Esqueleto forma="fila" />
                                <Esqueleto forma="fila" />
                                <Esqueleto forma="fila" />
                              </div>
                            ) : null}
                            {resultados.length > 0 ? (
                              <ul
                                className="menu-resultados"
                                role="listbox"
                                id={listadoId}
                                aria-label={`Resultados para ${comida.nombre}`}
                              >
                                {resultados.map((alimento, indice) => {
                                  const activo = indice === indiceResultado;
                                  const energiaOpcion =
                                    alimento.macronutrientes.energia_kcal;
                                  const potasioOpcion =
                                    alimento.minerales.potasio_mg;
                                  const fosforoOpcion =
                                    alimento.minerales.fosforo_mg;
                                  return (
                                    <li
                                      key={alimento.id}
                                      id={`${baseId}-opcion-${alimento.id}`}
                                      role="option"
                                      aria-selected={activo}
                                      className={`menu-resultado${
                                        activo
                                          ? " menu-resultado--activo"
                                          : ""
                                      }`}
                                      onMouseEnter={() =>
                                        setIndiceResultado(indice)
                                      }
                                      onClick={() =>
                                        agregarIngrediente(alimento)
                                      }
                                    >
                                      <span className="menu-resultado__nombre">
                                        {alimento.nombre}
                                      </span>
                                      <span className="menu-resultado__meta">
                                        por 100 g ·{" "}
                                        {energiaOpcion === null ||
                                        energiaOpcion === undefined
                                          ? "Sin dato"
                                          : `${formatearNumero(energiaOpcion)} kcal`}{" "}
                                        · K{" "}
                                        {potasioOpcion === null ||
                                        potasioOpcion === undefined
                                          ? "Sin dato"
                                          : `${formatearNumero(potasioOpcion)} mg`}{" "}
                                        · P{" "}
                                        {fosforoOpcion === null ||
                                        fosforoOpcion === undefined
                                          ? "Sin dato"
                                          : `${formatearNumero(fosforoOpcion)} mg`}{" "}
                                        · {fuenteDe(alimento) ?? "Sin fuente"}
                                      </span>
                                    </li>
                                  );
                                })}
                              </ul>
                            ) : sinResultados && !buscando ? (
                              <p className="menu-buscador__vacio">
                                No encontramos alimentos con ese nombre.
                              </p>
                            ) : null}
                            <div className="menu-buscador__ayuda">
                              <span>
                                <kbd>↑</kbd>
                                <kbd>↓</kbd> elegir
                              </span>
                              <span>
                                <kbd>Enter</kbd> agregar
                              </span>
                              <span>
                                <kbd>Esc</kbd> cerrar
                              </span>
                              <button
                                type="button"
                                className="menu-enlace"
                                onClick={cerrarBuscador}
                              >
                                Cerrar
                              </button>
                            </div>
                          </div>
                        ) : (
                          <div className="menu-comida__pie">
                            <button
                              type="button"
                              className="menu-enlace"
                              onClick={() =>
                                abrirBuscador(item.dia, indiceComida)
                              }
                            >
                              + Agregar alimento
                            </button>
                          </div>
                        )}
                      </article>
                    );
                  })
                : null}
            </div>
          ))}

          <div className="menu-dia__pie">
            <Boton
              variante="secundario"
              onClick={() => agregarComida(diaActivo)}
            >
              Agregar comida
            </Boton>
            <Boton
              variante="terciario"
              onClick={() => void abrirComidasGuardadas()}
            >
              Usar comida guardada
            </Boton>
          </div>
        </div>

        <aside
          className="menu-etiqueta"
          aria-label="Panel nutrimental en vivo"
        >
          <div className="menu-etiqueta__cabecera">
            <h2 className="t-h2">Etiqueta nutrimental</h2>
            <p className="menu-etiqueta__sub">
              Día {dia?.dia ?? 1} · vista previa en vivo ·{" "}
              {vigente && !dirty ? "cálculo vigente" : "sin calcular"}
            </p>
          </div>

          <div className="menu-etiqueta__energia">
            <span>Energía</span>
            <span className="menu-etiqueta__energia-valor">
              {energiaTotal === null || energiaTotal === undefined
                ? "Sin dato"
                : formatearNumero(energiaTotal)}
              {energiaTotal === null || energiaTotal === undefined ? null : (
                <span className="menu-etiqueta__unidad">kcal</span>
              )}
            </span>
          </div>

          <section className="menu-etiqueta__grupo">
            <h3 className="menu-etiqueta__grupo-titulo">Críticos</h3>
            {CRITICOS.map((clave) => renderCritico(clave))}
          </section>

          <section className="menu-etiqueta__grupo">
            <h3 className="menu-etiqueta__grupo-titulo">
              Macronutrientes
            </h3>
            <div className="menu-etiqueta__fila">
              <span>Lípidos</span>
              <span className="menu-etiqueta__valor">
                {previewVisible?.totales.lipidos_g === null ||
                previewVisible?.totales.lipidos_g === undefined
                  ? "Sin dato"
                  : `${formatearNumero(previewVisible.totales.lipidos_g)} g`}
              </span>
            </div>
            <div className="menu-etiqueta__fila">
              <span>Hidratos de carbono</span>
              <span className="menu-etiqueta__valor">
                {previewVisible?.totales.hidratos_carbono_g === null ||
                previewVisible?.totales.hidratos_carbono_g === undefined
                  ? "Sin dato"
                  : `${formatearNumero(
                      previewVisible.totales.hidratos_carbono_g,
                    )} g`}
              </span>
            </div>
          </section>

          {clavesFaltantes.length > 0 ? (
            <div className="menu-etiqueta__aviso">
              <Icono nombre="advertencia" tamano={18} />
              <div>
                <p>
                  {textoFaltantes(clavesFaltantes, nombresFaltantes)}{" "}
                  <button
                    type="button"
                    className="menu-enlace menu-enlace--fuerte"
                    onClick={() => setDialogoNutrientes(true)}
                  >
                    Ver alimento
                  </button>
                </p>
              </div>
            </div>
          ) : null}

          <div className="menu-etiqueta__acciones">
            <Boton
              variante="secundario"
              anchoCompleto
              onClick={() => setDialogoNutrientes(true)}
            >
              Ver todos los nutrientes
            </Boton>
            <button
              type="button"
              className="menu-enlace"
              onClick={abrirAjuste}
              disabled={!vigente}
            >
              Ajustar un total
            </button>
          </div>

          <p className="menu-etiqueta__nota">
            {fuentesUsadas.length > 0
              ? `Fuentes de este menú: ${fuentesUsadas.join(", ")}.`
              : "Fuentes: USDA, SMAE, BAM y alimentos propios."}{" "}
            Apoyo a la decisión: la responsabilidad clínica es del nutriólogo.
          </p>
          <p
            className="visualmente-oculto"
            role="status"
            aria-live="polite"
          >
            {textoEstadoPreview}
          </p>
        </aside>
      </div>

      <div className="acciones-sticky menu-constructor__acciones-sticky">
        <p
          className="menu-constructor__estado-autoguardado"
          aria-live="polite"
        >
          {!dirty
            ? "Guardado"
            : guardando
              ? "Guardando…"
              : ultimoErrorAutoguardado.current === valorEdicion
                ? "No se pudo guardar automáticamente"
                : "Cambios pendientes de guardar"}
        </p>
        <div className="formulario__acciones">
          <Boton
            variante="terciario"
            disabled={!dirty || guardando}
            onClick={cancelarCambios}
          >
            Cancelar cambios
          </Boton>
          <Boton
            variante="secundario"
            cargando={guardando}
            disabled={!editable}
            onClick={() => void guardar(menu.version)}
          >
            Guardar cambios
          </Boton>
        </div>
      </div>

      <Dialogo
        abierto={dialogoDatos}
        onCerrar={() => setDialogoDatos(false)}
        titulo="Datos del menú"
        descripcion="El nombre y la descripción se guardan junto con el borrador."
        acciones={
          <>
            <Boton
              variante="secundario"
              onClick={() => setDialogoDatos(false)}
            >
              Cancelar
            </Boton>
            <Boton
              cargando={guardando}
              onClick={() => void guardarDatos()}
            >
              Guardar datos
            </Boton>
          </>
        }
      >
        <div className="formulario">
          <ResumenErrores
            id="menu-datos-resumen-errores"
            errores={erroresDatos}
          />
          <Campo
            id="menu-nombre-editor"
            etiqueta="Nombre"
            value={borradorNombre}
            onChange={(evento) => setBorradorNombre(evento.target.value)}
            maxLength={200}
            error={erroresDatos.find(
              (error) => error.id === "menu-nombre-editor",
            )?.mensaje}
            requerido
          />
          <CampoArea
            id="menu-descripcion-editor"
            etiqueta="Descripción"
            value={borradorDescripcion}
            onChange={(evento) =>
              setBorradorDescripcion(evento.target.value)
            }
            rows={3}
          />
          {menu.tipo === "ciclico" ? (
            <Campo
              id="menu-fecha-referencia-editor"
              etiqueta="Fecha de inicio del ciclo"
              type="date"
              value={borradorFechaInicio}
              onChange={(evento) =>
                setBorradorFechaInicio(evento.target.value)
              }
              ayuda="Referencia del día 1 del patrón."
              error={erroresDatos.find(
                (error) => error.id === "menu-fecha-referencia-editor",
              )?.mensaje}
              requerido
            />
          ) : null}
        </div>
      </Dialogo>

      <VentanaInformacionNutricional
        abierto={dialogoNutrientes}
        onCerrar={() => setDialogoNutrientes(false)}
        menu={menu}
        estructura={estructura}
        diaActivo={diaActivo}
        alimentos={alimentos}
      />

      <Dialogo
        abierto={dialogoAjuste}
        onCerrar={() => {
          setDialogoAjuste(false);
          setAjuste(null);
        }}
        titulo="Ajustar un total"
        descripcion="El motivo es obligatorio y queda en el historial del menú."
      >
        {ajuste ? (
          <form className="formulario" onSubmit={guardarAjuste}>
            <label className="campo">
              <span className="campo__etiqueta">Nutrimento</span>
              <select
                className="selector"
                value={ajuste.nutrimento}
                onChange={(evento) =>
                  setAjuste({
                    ...ajuste,
                    nutrimento: evento.target.value,
                  })
                }
              >
                {NUTRIMENTOS_AJUSTE.map((clave) => (
                  <option key={clave} value={clave}>
                    {ETIQUETAS[clave]} ({UNIDADES[clave]})
                  </option>
                ))}
              </select>
            </label>
            <Campo
              id="ajuste-valor"
              etiqueta="Valor nuevo"
              type="number"
              step="any"
              min="0"
              value={ajuste.valor}
              onChange={(evento) =>
                setAjuste({ ...ajuste, valor: evento.target.value })
              }
              requerido
            />
            <Campo
              id="ajuste-motivo"
              etiqueta="Motivo"
              value={ajuste.motivo}
              onChange={(evento) =>
                setAjuste({ ...ajuste, motivo: evento.target.value })
              }
              requerido
            />
            <div className="formulario__acciones">
              <Boton type="submit" cargando={ajustando}>
                Guardar ajuste
              </Boton>
              <Boton
                type="button"
                variante="terciario"
                onClick={() => {
                  setDialogoAjuste(false);
                  setAjuste(null);
                }}
              >
                Cancelar
              </Boton>
            </div>
            {menu.ajustes_manuales.length > 0 ? (
              <ul className="lista-solicitudes">
                {menu.ajustes_manuales.map((registro, indice) => {
                  const item = registro as Record<string, unknown>;
                  return (
                    <li key={indice}>
                      <span>
                        {ETIQUETAS[String(item.nutrimento)] ??
                          String(item.nutrimento)}
                        {": "}
                        {formatearValor(item.valor_nuevo)}
                        {item.vigente ? " (vigente)" : " (histórico)"}
                      </span>
                      <span className="t-pequeno">
                        {String(item.motivo ?? "")}
                      </span>
                    </li>
                  );
                })}
              </ul>
            ) : null}
          </form>
        ) : null}
      </Dialogo>

      <Dialogo
        abierto={dialogoAsignar}
        onCerrar={cerrarDialogoAsignar}
        titulo="Asignar menú"
        descripcion="Solo los menús calculados y vigentes se pueden asignar."
        acciones={
          <>
            <Boton
              variante="secundario"
              onClick={cerrarDialogoAsignar}
            >
              Cancelar
            </Boton>
            <Boton
              cargando={asignando}
              disabled={
                pacientes.length === 0 ||
                evaluandoRestricciones ||
                evaluacion?.bloqueada === true
              }
              onClick={() => void asignar()}
            >
              Confirmar asignación
            </Boton>
          </>
        }
      >
        {pacientes.length === 0 ? (
          <Aviso tono="advertencia">
            Necesitas un paciente con vínculo activo.
          </Aviso>
        ) : (
          <div className="formulario">
            <label className="campo">
              <span className="campo__etiqueta">Paciente</span>
              <select
                className="selector"
                value={pacienteId}
                onChange={(evento) => cambiarPaciente(evento.target.value)}
              >
                {pacientes.map((paciente) => (
                  <option key={paciente.id} value={paciente.id}>
                    {paciente.nombre} {paciente.apellidos}
                  </option>
                ))}
              </select>
            </label>
            <Campo
              id="menu-fecha-inicio-editor"
              etiqueta="Fecha de inicio de la asignación"
              type="date"
              value={fechaInicio}
              onChange={(evento) => setFechaInicio(evento.target.value)}
              ayuda={
                menu.tipo === "ciclico"
                  ? "El día 1 del ciclo se cuenta desde esta fecha para el paciente."
                  : undefined
              }
              requerido
            />
            <p className="t-micro">
              Fecha de referencia: {fecha(menu.fecha_inicio)}.
            </p>
            {evaluandoRestricciones ? (
              <p className="t-pequeno" role="status">
                Evaluando restricciones del paciente...
              </p>
            ) : null}
            {errorRestricciones ? (
              <Aviso tono="advertencia" titulo="No se pudieron verificar las restricciones">
                {errorRestricciones} El servidor volverá a validarlas al
                confirmar la asignación.
              </Aviso>
            ) : null}
            {evaluacion ? (
              <section aria-label="Resultado de restricciones">
                <Aviso
                  tono={
                    evaluacion.bloqueada
                      ? "peligro"
                      : evaluacion.cumple
                        ? "exito"
                        : "advertencia"
                  }
                  titulo={
                    evaluacion.bloqueada
                      ? "Asignación bloqueada por una restricción estricta"
                      : evaluacion.cumple
                        ? "El menú cumple las restricciones configuradas"
                        : "El menú tiene advertencias de restricciones"
                  }
                >
                  {evaluacion.restricciones.length === 0
                    ? "Este paciente no tiene restricciones configuradas."
                    : evaluacion.bloqueada
                      ? "Corrige el menú o ajusta la restricción antes de asignarlo."
                      : evaluacion.cumple
                        ? "Los totales efectivos están dentro de los límites definidos."
                        : "Puedes asignarlo, pero los límites no estrictos no se cumplen."}
                </Aviso>
                {evaluacion.restricciones.length > 0 ? (
                  <ul className="lista-solicitudes">
                    {evaluacion.restricciones.map((restriccion) => (
                      <li key={restriccion.restriccion_id}>
                        <span>
                          <strong>{ETIQUETAS[restriccion.nutrimento]}</strong>
                          {" · "}
                          {restriccion.mensaje}
                        </span>
                        <span className="t-pequeno">
                          {ESTADOS_RESTRICCION[restriccion.estado]} ·{" "}
                          {restriccion.estricta ? "estricta" : "advertencia"}
                        </span>
                      </li>
                    ))}
                  </ul>
                ) : null}
              </section>
            ) : null}
          </div>
        )}
      </Dialogo>

      <Dialogo
        abierto={dialogoComidaGuardada}
        onCerrar={() => setDialogoComidaGuardada(false)}
        titulo="Usar comida guardada"
        descripcion={`Se agregará una copia editable al día ${diaActivo}.`}
      >
        {cargandoComidas ? (
          <div
            className="menu-resultados__cargando"
            role="status"
            aria-label="Cargando comidas guardadas"
          >
            <Esqueleto forma="fila" />
            <Esqueleto forma="fila" />
            <Esqueleto forma="fila" />
          </div>
        ) : comidasGuardadas.length === 0 ? (
          <Aviso tono="info" titulo="Sin comidas guardadas">
            Crea comidas en{" "}
            <Link href="/nutriologo/comidas">Mis comidas</Link> o guarda una
            comida desde este editor.
          </Aviso>
        ) : (
          <div className="formulario">
            <Campo
              id="buscar-comida-guardada"
              etiqueta="Buscar comida"
              value={busquedaComida}
              onChange={(evento) => setBusquedaComida(evento.target.value)}
              placeholder="Ej. Desayuno"
            />
            {comidasFiltradas.length === 0 ? (
              <Aviso tono="info">
                No hay comidas que coincidan con la búsqueda.
              </Aviso>
            ) : (
              <ul className="lista-solicitudes">
                {comidasFiltradas.map((comida) => {
                  const alimentos = comida.platillos.reduce(
                    (total, platillo) =>
                      total + platillo.ingredientes.length,
                    0,
                  );
                  return (
                    <li key={comida.id}>
                      <span>
                        {comida.nombre}{" "}
                        <span className="t-pequeno">
                          ({comida.platillos.length}{" "}
                          {comida.platillos.length === 1
                            ? "platillo"
                            : "platillos"}{" "}
                          · {alimentos}{" "}
                          {alimentos === 1 ? "alimento" : "alimentos"})
                        </span>
                      </span>
                      <Boton
                        tamano="pequeno"
                        variante="secundario"
                        onClick={() => agregarComidaGuardada(comida)}
                      >
                        Agregar
                      </Boton>
                    </li>
                  );
                })}
              </ul>
            )}
          </div>
        )}
      </Dialogo>
    </div>
  );
}
