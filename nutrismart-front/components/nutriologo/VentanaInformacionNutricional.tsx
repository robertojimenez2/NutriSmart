"use client";

import { useEffect, useId, useMemo, useRef, useState } from "react";

import { Aviso, Boton } from "@/components/ui";
import { apiCliente } from "@/lib/api/cliente";
import { mensajeDeError } from "@/lib/api/errores";
import type { Alimento, Menu } from "@/lib/api/tipos";
import {
  CLAVES_NUTRIMENTOS,
  COLUMNAS_NUTRIMENTALES,
  CRITICOS,
  ETIQUETAS,
  UNIDADES,
  type ClaveNutrimento,
} from "@/lib/nutrientes";
import type { components } from "@/types/api";

type Estructura = components["schemas"]["EstructuraMenu"];
type Dia = Estructura["dias"][number];
type Ingrediente =
  Dia["comidas"][number]["platillos"][number]["ingredientes"][number];
type Preview = {
  totales: Record<string, number | null>;
  incompletos: string[];
  advertencias: string[];
};
type EstadoFila = "completo" | "incompleto" | "sin_dato";
type Fila = {
  clave: ClaveNutrimento;
  valor: number | null;
  estado: EstadoFila;
};
type Vista = "dia" | "promedio";

type GrupoClave =
  | "macronutrientes"
  | "lipidos"
  | "vitaminas"
  | "minerales"
  | "otros"
  | "indices";

const GRUPO_POR_CLAVE: Record<ClaveNutrimento, GrupoClave> = {
  energia_kcal: "macronutrientes",
  proteina_g: "macronutrientes",
  lipidos_g: "macronutrientes",
  hidratos_carbono_g: "macronutrientes",
  fibra_g: "otros",
  azucar_g: "otros",
  sodio_mg: "minerales",
  potasio_mg: "minerales",
  fosforo_mg: "minerales",
  calcio_mg: "minerales",
  hierro_mg: "minerales",
  zinc_mg: "minerales",
  selenio_mcg: "minerales",
  vitamina_a_mcg_rae: "vitaminas",
  vitamina_b1_mg: "vitaminas",
  vitamina_b2_mg: "vitaminas",
  vitamina_b3_mg: "vitaminas",
  vitamina_b5_mg: "vitaminas",
  vitamina_b6_mg: "vitaminas",
  folato_b9_mcg: "vitaminas",
  vitamina_b12_mcg: "vitaminas",
  vitamina_c_mg: "vitaminas",
  vitamina_d_mcg: "vitaminas",
  vitamina_e_mg: "vitaminas",
  vitamina_k_mcg: "vitaminas",
  agua_g: "otros",
  colesterol_mg: "lipidos",
  ag_saturados_g: "lipidos",
  ag_monoinsaturados_g: "lipidos",
  ag_poliinsaturados_g: "lipidos",
  carga_glicemica: "indices",
  alcohol_g: "otros",
};

const CRITICOS_SET = new Set<string>(CRITICOS);

function formatear(valor: number): string {
  return new Intl.NumberFormat("es-MX", {
    maximumFractionDigits: 1,
  }).format(valor);
}

function unir(items: string[], conjuncion = "y"): string {
  const limpios = [...new Set(items)];
  if (limpios.length === 0) return "";
  if (limpios.length === 1) return limpios[0];
  if (limpios.length === 2) {
    return `${limpios[0]} ${conjuncion} ${limpios[1]}`;
  }
  return `${limpios.slice(0, -1).join(", ")} ${conjuncion} ${limpios.at(-1)}`;
}

function ingredientesDeDia(dia: Dia | undefined): Ingrediente[] {
  if (!dia) return [];
  return dia.comidas
    .flatMap((comida) =>
      comida.platillos.flatMap((platillo) => platillo.ingredientes),
    )
    .filter((ingrediente) => ingrediente.peso_g > 0);
}

function paraPreview(ingredientes: Ingrediente[]) {
  return ingredientes.map((ingrediente) => ({
    alimento_id: ingrediente.alimento_id,
    peso_g: ingrediente.peso_g,
  }));
}

function ingredientesDeVista(
  estructura: Estructura,
  vista: Vista,
  diaActivo: number,
) {
  const dias =
    vista === "dia"
      ? estructura.dias.filter((dia) => dia.dia === diaActivo)
      : estructura.dias;
  return dias.flatMap((dia) => ingredientesDeDia(dia));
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

function valorBase(
  alimento: Alimento,
  clave: ClaveNutrimento,
): number | null | undefined {
  const grupo = alimento[GRUPO_POR_CLAVE[clave]] as
    | Record<string, number | null>
    | undefined;
  return grupo?.[clave];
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

function filaDeDia(preview: Preview | undefined, clave: ClaveNutrimento): Fila {
  const valor = preview?.totales[clave] ?? null;
  if (valor === null) return { clave, valor: null, estado: "sin_dato" };
  return {
    clave,
    valor,
    estado:
      preview?.incompletos.includes(clave) === true
        ? "incompleto"
        : "completo",
  };
}

function filaPromedio(
  dias: Dia[],
  previews: Record<number, Preview>,
  clave: ClaveNutrimento,
): Fila {
  if (dias.length === 0) return { clave, valor: null, estado: "sin_dato" };
  let suma = 0;
  let conocidos = 0;
  let incompleto = false;
  for (const dia of dias) {
    const preview = previews[dia.dia];
    const valor = preview?.totales[clave] ?? null;
    if (typeof valor === "number") {
      suma += valor;
      conocidos += 1;
    } else {
      incompleto = true;
    }
    if (preview?.incompletos.includes(clave)) incompleto = true;
  }
  if (conocidos === 0) return { clave, valor: null, estado: "sin_dato" };
  return {
    clave,
    valor: suma / dias.length,
    estado: incompleto ? "incompleto" : "completo",
  };
}

function notaDeFaltantes(
  filas: Fila[],
  ingredientes: ReturnType<typeof ingredientesDeVista>,
  alimentos: Record<string, Alimento>,
): string | null {
  const incompletas = filas
    .filter((fila) => fila.estado === "incompleto")
    .map((fila) => fila.clave);
  if (incompletas.length === 0) return null;
  const porAlimento = new Map<string, string[]>();
  for (const ingrediente of ingredientes) {
    const faltantes = incompletas.filter(
      (clave) => valorNutrimento(ingrediente, clave, alimentos) === null,
    );
    if (faltantes.length === 0) continue;
    const nombre = ingrediente.nombre ?? ingrediente.alimento_id;
    const actuales = porAlimento.get(nombre) ?? [];
    porAlimento.set(
      nombre,
      [...new Set([...actuales, ...faltantes.map((clave) => ETIQUETAS[clave])])],
    );
  }
  if (porAlimento.size === 0) {
    return "Los totales con “o más” son incompletos porque hay alimentos sin dato en algunos nutrimentos.";
  }
  const partes = [...porAlimento.entries()].map(([nombre, claves]) => {
    const nutrientes = unir(
      claves.map((clave) => clave.charAt(0).toLowerCase() + clave.slice(1)),
      claves.length === 2 ? "ni" : "y",
    );
    return `${nombre} no ${claves.length === 1 ? "tiene" : "tienen"} dato de ${nutrientes}`;
  });
  return `Los totales con “o más” son incompletos: ${partes.join("; ")}.`;
}

export function VentanaInformacionNutricional({
  abierto,
  onCerrar,
  menu,
  estructura,
  diaActivo,
  alimentos,
}: {
  abierto: boolean;
  onCerrar: () => void;
  menu: Menu;
  estructura: Estructura;
  diaActivo: number;
  alimentos: Record<string, Alimento>;
}) {
  const referencia = useRef<HTMLDialogElement>(null);
  const tituloId = useId();
  const [vista, setVista] = useState<Vista>("dia");
  const [soloFaltantes, setSoloFaltantes] = useState(false);
  const [previews, setPreviews] = useState<Record<number, Preview>>({});
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [intento, setIntento] = useState(0);

  const claveEstructura = useMemo(
    () => JSON.stringify(estructura.dias),
    [estructura.dias],
  );
  const diaActual =
    estructura.dias.find((dia) => dia.dia === diaActivo) ??
    estructura.dias[0];
  const diasConAlimentos = useMemo(
    () => estructura.dias.filter((dia) => ingredientesDeDia(dia).length > 0),
    [estructura.dias],
  );

  useEffect(() => {
    const dialogo = referencia.current;
    if (!dialogo) return;
    if (abierto && !dialogo.open) {
      dialogo.showModal();
    } else if (!abierto && dialogo.open) {
      dialogo.close();
    }
  }, [abierto]);

  useEffect(() => {
    if (!abierto) return;
    const controlador = new AbortController();
    const temporizador = window.setTimeout(() => {
      void (async () => {
        setCargando(true);
        setError(null);
        setPreviews({});
        try {
          const pares = await Promise.all(
            diasConAlimentos.map(async (dia) => {
              const datos = await apiCliente<Preview>(
                "/api/v1/calculos/preview" as never,
                {
                  method: "POST",
                  body: JSON.stringify({
                    ingredientes: paraPreview(ingredientesDeDia(dia)),
                  }),
                  signal: controlador.signal,
                },
              );
              return [dia.dia, datos] as const;
            }),
          );
          if (controlador.signal.aborted) return;
          setPreviews(Object.fromEntries(pares) as Record<number, Preview>);
        } catch (fallo) {
          if (controlador.signal.aborted) return;
          setError(mensajeDeError(fallo));
        } finally {
          if (!controlador.signal.aborted) setCargando(false);
        }
      })();
    }, 0);
    return () => {
      window.clearTimeout(temporizador);
      controlador.abort();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [abierto, claveEstructura, intento]);

  const filas = useMemo(
    () =>
      CLAVES_NUTRIMENTOS.map((clave) =>
        vista === "dia"
          ? filaDeDia(
              diaActual ? previews[diaActual.dia] : undefined,
              clave,
            )
          : filaPromedio(diasConAlimentos, previews, clave),
      ),
    [diasConAlimentos, diaActual, previews, vista],
  );
  const porClave = useMemo(
    () => new Map(filas.map((fila) => [fila.clave, fila])),
    [filas],
  );
  const resumen = useMemo(() => {
    const completos = filas.filter(
      (fila) => fila.estado === "completo",
    ).length;
    const incompletos = filas.filter(
      (fila) => fila.estado === "incompleto",
    ).length;
    const sinDato = filas.filter(
      (fila) => fila.estado === "sin_dato",
    ).length;
    return {
      total: filas.length,
      completos,
      incompletos,
      sinDato,
    };
  }, [filas]);
  const totalVisibles = useMemo(
    () =>
      filas.filter((fila) => !soloFaltantes || fila.estado !== "completo")
        .length,
    [filas, soloFaltantes],
  );
  const nota = useMemo(
    () =>
      notaDeFaltantes(
        filas,
        ingredientesDeVista(estructura, vista, diaActual?.dia ?? diaActivo),
        alimentos,
      ),
    [alimentos, diaActual?.dia, diaActivo, estructura, filas, vista],
  );

  const subtitulo =
    vista === "dia"
      ? `Todos los nutrientes del catálogo para el Día ${
          diaActual?.dia ?? diaActivo
        }, con unidades y fuente. Un dato faltante nunca se suma como cero.`
      : `Promedio diario de los ${diasConAlimentos.length} ${
          diasConAlimentos.length === 1 ? "día" : "días"
        } con alimentos registrados. Un dato faltante nunca se suma como cero.`;

  function cerrar(): void {
    setVista("dia");
    setSoloFaltantes(false);
    onCerrar();
  }

  function renderFila(fila: Fila) {
    const critico = CRITICOS_SET.has(fila.clave);
    const unidad = UNIDADES[fila.clave] ?? "";
    return (
      <div className="nutrientes-completo__fila" key={fila.clave}>
        <dt>
          <span>{ETIQUETAS[fila.clave] ?? fila.clave}</span>
          {critico ? (
            <span className="nutrientes-completo__badge">crítico</span>
          ) : null}
          {fila.estado === "incompleto" ? (
            <span className="nutrientes-completo__badge nutrientes-completo__badge--incompleto">
              incompleto
            </span>
          ) : null}
        </dt>
        <dd
          className={`nutrientes-completo__valor${
            fila.estado === "incompleto"
              ? " nutrientes-completo__valor--incompleto"
              : ""
          }`}
        >
          {fila.estado === "sin_dato" ? (
            <span className="nutrientes-completo__sin-dato">Sin dato</span>
          ) : (
            <>
              {formatear(fila.valor ?? 0)}
              {unidad ? ` ${unidad}` : ""}
              {fila.estado === "incompleto" ? " o más" : ""}
            </>
          )}
        </dd>
      </div>
    );
  }

  return (
    <dialog
      ref={referencia}
      className="nutrientes-completo"
      aria-labelledby={tituloId}
      onCancel={(evento) => {
        evento.preventDefault();
        cerrar();
      }}
    >
      <div className="nutrientes-completo__hoja">
        <header className="nutrientes-completo__cabecera">
          <nav className="nutrientes-completo__migas" aria-label="Ruta">
            <span>Menús</span>
            <span aria-hidden="true">/</span>
            <span>{menu.nombre}</span>
            <span aria-hidden="true">/</span>
            <span>Información nutricional</span>
          </nav>
          <div className="nutrientes-completo__titulo-fila">
            <h2 className="nutrientes-completo__titulo" id={tituloId}>
              Información nutricional completa
            </h2>
            <Boton variante="secundario" onClick={cerrar}>
              Volver al constructor
            </Boton>
          </div>
          <p className="nutrientes-completo__subtitulo">{subtitulo}</p>
        </header>

        <div className="nutrientes-completo__barra">
          <div className="nutrientes-completo__vistas">
            <div role="tablist" aria-label="Vista de nutrientes">
              <button
                type="button"
                role="tab"
                aria-selected={vista === "dia"}
                className="nutrientes-completo__tab"
                onClick={() => setVista("dia")}
              >
                Día {diaActual?.dia ?? diaActivo}
              </button>
              {diasConAlimentos.length > 1 ? (
                <button
                  type="button"
                  role="tab"
                  aria-selected={vista === "promedio"}
                  className="nutrientes-completo__tab"
                  onClick={() => setVista("promedio")}
                >
                  Promedio diario de la semana
                </button>
              ) : null}
            </div>
            <button
              type="button"
              className="nutrientes-completo__filtro"
              aria-pressed={soloFaltantes}
              onClick={() => setSoloFaltantes((actual) => !actual)}
            >
              Mostrar solo incompletos y sin dato
            </button>
          </div>
          <p className="nutrientes-completo__resumen" aria-live="polite">
            {resumen.total} nutrientes · {resumen.completos}{" "}
            {resumen.completos === 1 ? "completo" : "completos"} ·{" "}
            {resumen.incompletos}{" "}
            {resumen.incompletos === 1 ? "incompleto" : "incompletos"} ·{" "}
            {resumen.sinDato} sin dato
          </p>
        </div>

        {cargando ? (
          <p className="nutrientes-completo__estado" role="status">
            Calculando información nutrimental…
          </p>
        ) : error ? (
          <div className="nutrientes-completo__estado">
            <Aviso tono="peligro" titulo="No se pudo calcular la vista">
              {error}
            </Aviso>
            <Boton
              variante="secundario"
              onClick={() => setIntento((actual) => actual + 1)}
            >
              Reintentar
            </Boton>
          </div>
        ) : totalVisibles === 0 ? (
          <p className="nutrientes-completo__estado">
            No hay nutrientes incompletos ni sin dato para esta vista.
          </p>
        ) : (
          <div className="nutrientes-completo__rejilla">
            {COLUMNAS_NUTRIMENTALES.map((columna, indice) => {
              const grupos = columna
                .map((grupo) => ({
                  ...grupo,
                  filas: grupo.claves
                    .map((clave) => porClave.get(clave))
                    .filter((fila): fila is Fila => Boolean(fila))
                    .filter(
                      (fila) =>
                        !soloFaltantes || fila.estado !== "completo",
                    ),
                }))
                .filter((grupo) => grupo.filas.length > 0);
              if (grupos.length === 0) return null;
              return (
                <div
                  className="nutrientes-completo__columna"
                  key={`columna-${indice}`}
                >
                  {grupos.map((grupo) => (
                    <section
                      className="nutrientes-completo__grupo"
                      key={grupo.titulo}
                    >
                      <h3 className="nutrientes-completo__grupo-titulo">
                        {grupo.titulo}
                      </h3>
                      <dl className="nutrientes-completo__lista">
                        {grupo.filas.map(renderFila)}
                      </dl>
                    </section>
                  ))}
                </div>
              );
            })}
          </div>
        )}

        <footer className="nutrientes-completo__pie">
          <p>
            Fuente: USDA FoodData Central, SR Legacy, y alimentos propios.
            {nota ? ` ${nota}` : ""}
          </p>
          <p>
            Apoyo a la decisión: la responsabilidad clínica es del nutriólogo.
          </p>
        </footer>
      </div>
    </dialog>
  );
}
