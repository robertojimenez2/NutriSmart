"use client";

import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type FormEvent,
} from "react";

import { Aviso, Boton, Campo, CampoArea, InsigniaEstado } from "@/components/ui";
import { apiCliente } from "@/lib/api/cliente";
import { ErrorApi, mensajeDeError } from "@/lib/api/errores";
import type { Alimento, Menu, Paciente, Pagina } from "@/lib/api/tipos";
import type { components } from "@/types/api";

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

const ETIQUETAS: Record<string, string> = {
  energia_kcal: "Energía (kcal)",
  proteina_g: "Proteína (g)",
  lipidos_g: "Lípidos (g)",
  hidratos_carbono_g: "Carbohidratos (g)",
  sodio_mg: "Sodio (mg)",
  potasio_mg: "Potasio (mg)",
  fosforo_mg: "Fósforo (mg)",
};

const CRITICOS = ["potasio_mg", "fosforo_mg", "sodio_mg"];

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

function ingredientesDe(estructura: Estructura) {
  return estructura.dias.flatMap((dia) =>
    dia.comidas.flatMap((comida) =>
      comida.platillos.flatMap((platillo) =>
        platillo.ingredientes.map((ingrediente) => ({
          alimento_id: ingrediente.alimento_id,
          peso_g: ingrediente.peso_g,
        })),
      ),
    ),
  );
}

function fecha(valor: string | null): string {
  if (!valor) return "Sin fecha";
  return new Intl.DateTimeFormat("es-MX", { dateStyle: "medium" }).format(
    new Date(`${valor}T12:00:00`),
  );
}

function valorTotal(valor: number | null | undefined): string {
  return valor === null || valor === undefined ? "Sin dato" : String(valor);
}

function mover<T>(lista: T[], indice: number, direccion: -1 | 1): T[] {
  const destino = indice + direccion;
  if (destino < 0 || destino >= lista.length) return lista;
  const copia = [...lista];
  [copia[indice], copia[destino]] = [copia[destino], copia[indice]];
  return copia;
}

export function ConstructorMenu({
  menuInicial,
  pacientes,
}: {
  menuInicial: Menu;
  pacientes: Paciente[];
}) {
  const [menu, setMenu] = useState(menuInicial);
  const [estructura, setEstructura] = useState<Estructura>(() =>
    clonar(menuInicial),
  );
  const [nombre, setNombre] = useState(menuInicial.nombre);
  const [descripcion, setDescripcion] = useState(menuInicial.descripcion ?? "");
  const [preview, setPreview] = useState<Preview | null>(null);
  const [estadoPreview, setEstadoPreview] = useState<
    "inactivo" | "calculando" | "listo" | "error"
  >("inactivo");
  const [guardando, setGuardando] = useState(false);
  const [calculando, setCalculando] = useState(false);
  const [conflicto, setConflicto] = useState(false);
  const [mensaje, setMensaje] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busqueda, setBusqueda] = useState("");
  const [resultados, setResultados] = useState<Alimento[]>([]);
  const [buscando, setBuscando] = useState(false);
  const [destino, setDestino] = useState<{
    dia: number;
    comida: number;
    platillo: number;
  } | null>(null);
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
  const aviso = useRef<HTMLDivElement>(null);

  const ingredientes = useMemo(() => ingredientesDe(estructura), [estructura]);
  const claveIngredientes = useMemo(
    () => JSON.stringify(ingredientes),
    [ingredientes],
  );
  const vigente =
    menu.estado === "calculado" && menu.calculado_version === menu.version;
  const editable = menu.estado !== "archivado";
  const dirty =
    nombre !== menu.nombre ||
    (descripcion || null) !== menu.descripcion ||
    JSON.stringify(estructura) !== JSON.stringify(menu.estructura);
  const previewVisible = ingredientes.length > 0 ? preview : null;
  const estructuraValida = estructura.dias.every(
    (dia) =>
      dia.comidas.length > 0 &&
      dia.comidas.every(
        (comida) =>
          comida.platillos.length > 0 &&
          comida.platillos.every((platillo) => platillo.ingredientes.length > 0),
      ),
  );

  useEffect(() => {
    if (ingredientes.length === 0) return;
    const controlador = new AbortController();
    const temporizador = window.setTimeout(async () => {
      setEstadoPreview("calculando");
      try {
        const datos = await apiCliente<Preview>("/api/v1/calculos/preview", {
          method: "POST",
          body: JSON.stringify({ ingredientes }),
          signal: controlador.signal,
        });
        if (controlador.signal.aborted) return;
        setPreview(datos);
        setEstadoPreview("listo");
      } catch (fallo) {
        if (controlador.signal.aborted) return;
        setEstadoPreview("error");
        setError(mensajeDeError(fallo));
      }
    }, 350);
    return () => {
      window.clearTimeout(temporizador);
      controlador.abort();
    };
    // La clave resume ingredientes y pesos; evita recalcular por cambios de nombre.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [claveIngredientes]);

  const guardar = useCallback(
    async (version: number) => {
      if (!estructuraValida) {
        setError(
          "Cada día necesita al menos una comida, cada comida un platillo y cada platillo un ingrediente.",
        );
        aviso.current?.focus();
        return;
      }
      setGuardando(true);
      setError(null);
      setMensaje(null);
      setConflicto(false);
      try {
        const actualizado = await apiCliente<Menu>(
          `/api/v1/menus/${menu.id}` as never,
          {
            method: "PATCH",
            body: JSON.stringify({
              version,
              nombre,
              descripcion: descripcion || null,
              estructura,
            }),
          },
        );
        setMenu(actualizado);
        setEstructura(clonar(actualizado));
        setMensaje(
          "Borrador guardado. Vuelve a calcular para asignarlo.",
        );
      } catch (fallo) {
        if (fallo instanceof ErrorApi && fallo.estado === 409) {
          setConflicto(true);
        }
        setError(mensajeDeError(fallo));
        aviso.current?.focus();
      } finally {
        setGuardando(false);
      }
    },
    [descripcion, estructura, estructuraValida, menu.id, nombre],
  );

  async function reintentarConVersionReciente(): Promise<void> {
    setGuardando(true);
    setError(null);
    try {
      const reciente = await apiCliente<Menu>(`/api/v1/menus/${menu.id}` as never);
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

  async function buscar(): Promise<void> {
    if (!busqueda.trim() || buscando) return;
    setBuscando(true);
    setError(null);
    try {
      const datos = await apiCliente<Pagina<Alimento>>(
        `/api/v1/alimentos?q=${encodeURIComponent(busqueda)}&size=8` as never,
      );
      setResultados(datos.items);
      if (datos.items.length === 0) {
        setError("No encontramos alimentos con ese nombre.");
      }
    } catch (fallo) {
      setError(mensajeDeError(fallo));
    } finally {
      setBuscando(false);
    }
  }

  function abrirBuscador(dia: number, comida: number, platillo: number): void {
    setDestino({ dia, comida, platillo });
    setResultados([]);
    setBusqueda("");
    setError(null);
  }

  function agregarIngrediente(alimento: Alimento): void {
    if (!destino) return;
    const nuevo: Ingrediente = {
      alimento_id: alimento.id,
      nombre: alimento.nombre,
      peso_g: 100,
    };
    setEstructura((actual) => {
      const copia = structuredClone(actual);
      const dia = copia.dias.find((item) => item.dia === destino.dia);
      const comida = dia?.comidas[destino.comida];
      const platillo = comida?.platillos[destino.platillo];
      if (!platillo) return actual;
      platillo.ingredientes.push(nuevo);
      return copia;
    });
    setDestino(null);
    setResultados([]);
    setBusqueda("");
  }

  function cambiarPeso(
    dia: number,
    comida: number,
    platillo: number,
    indice: number,
    peso: number,
  ): void {
    setEstructura((actual) => {
      const copia = structuredClone(actual);
      const objetivo = copia.dias
        .find((item) => item.dia === dia)
        ?.comidas[comida]?.platillos[platillo]?.ingredientes[indice];
      if (objetivo) objetivo.peso_g = peso;
      return copia;
    });
  }

  function quitarIngrediente(
    dia: number,
    comida: number,
    platillo: number,
    indice: number,
  ): void {
    setEstructura((actual) => {
      const copia = structuredClone(actual);
      const objetivo = copia.dias
        .find((item) => item.dia === dia)
        ?.comidas[comida]?.platillos[platillo]?.ingredientes;
      if (objetivo) objetivo.splice(indice, 1);
      return copia;
    });
  }

  function moverIngrediente(
    dia: number,
    comida: number,
    platillo: number,
    indice: number,
    direccion: -1 | 1,
  ): void {
    setEstructura((actual) => {
      const copia = structuredClone(actual);
      const objetivo = copia.dias
        .find((item) => item.dia === dia)
        ?.comidas[comida]?.platillos[platillo]?.ingredientes;
      if (objetivo) {
        const movidos = mover(objetivo, indice, direccion);
        objetivo.splice(0, objetivo.length, ...movidos);
      }
      return copia;
    });
  }

  function agregarComida(diaNumero: number): void {
    setEstructura((actual) => {
      const copia = structuredClone(actual);
      const dia = copia.dias.find((item) => item.dia === diaNumero);
      if (!dia) return actual;
      dia.comidas.push({
        id: crypto.randomUUID(),
        nombre: "Comida nueva",
        platillos: [
          { id: crypto.randomUUID(), nombre: "Platillo nuevo", ingredientes: [] },
        ],
      });
      return copia;
    });
  }

  function quitarComida(diaNumero: number, indice: number): void {
    setEstructura((actual) => {
      const copia = structuredClone(actual);
      const dia = copia.dias.find((item) => item.dia === diaNumero);
      if (!dia || dia.comidas.length <= 1) return actual;
      dia.comidas.splice(indice, 1);
      return copia;
    });
  }

  function moverComida(diaNumero: number, indice: number, direccion: -1 | 1): void {
    setEstructura((actual) => {
      const copia = structuredClone(actual);
      const dia = copia.dias.find((item) => item.dia === diaNumero);
      if (dia) dia.comidas = mover(dia.comidas, indice, direccion);
      return copia;
    });
  }

  function agregarPlatillo(diaNumero: number, indiceComida: number): void {
    setEstructura((actual) => {
      const copia = structuredClone(actual);
      const comida = copia.dias
        .find((item) => item.dia === diaNumero)
        ?.comidas[indiceComida];
      if (comida) {
        comida.platillos.push({
          id: crypto.randomUUID(),
          nombre: "Platillo nuevo",
          ingredientes: [],
        });
      }
      return copia;
    });
  }

  function agregarDia(): void {
    if (menu.tipo === "diario") return;
    setEstructura((actual) => {
      if (actual.dias.length >= 7) return actual;
      const numero = actual.dias.length + 1;
      return {
        dias: [
          ...actual.dias,
          {
            dia: numero,
            comidas: [
              {
                id: crypto.randomUUID(),
                nombre: "Comida nueva",
                platillos: [
                  {
                    id: crypto.randomUUID(),
                    nombre: "Platillo nuevo",
                    ingredientes: [],
                  },
                ],
              },
            ],
          },
        ],
      };
    });
  }

  function quitarDia(diaNumero: number): void {
    if (menu.tipo === "diario") return;
    setEstructura((actual) => {
      if (actual.dias.length <= 1) return actual;
      return { dias: actual.dias.filter((dia) => dia.dia !== diaNumero) };
    });
  }

  function cambiarComidaNombre(
    diaNumero: number,
    indice: number,
    nuevo: string,
  ): void {
    setEstructura((actual) => {
      const copia = structuredClone(actual);
      const comida = copia.dias.find((dia) => dia.dia === diaNumero)?.comidas[indice];
      if (comida) comida.nombre = nuevo;
      return copia;
    });
  }

  async function guardarAjuste(evento: FormEvent<HTMLFormElement>): Promise<void> {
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
      setMensaje("Ajuste manual registrado con su motivo.");
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
    } finally {
      setAjustando(false);
    }
  }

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
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
    } finally {
      setAsignando(false);
    }
  }

  return (
    <div className="constructor">
      <header className="pagina__cabecera">
        <div>
          <p className="t-micro">Constructor de menú</p>
          <h1 className="t-h1">{menu.nombre}</h1>
          <p className="t-pequeno">
            Versión {menu.version} ·{" "}
            {vigente ? "Cálculo vigente" : "Cálculo desactualizado"}
          </p>
        </div>
        <InsigniaEstado estado={menu.estado} />
      </header>

      <div className="formulario__acciones">
        <Boton
          variante="secundario"
          cargando={guardando}
          disabled={!editable}
          onClick={() => void guardar(menu.version)}
        >
          Guardar borrador
        </Boton>
        <Boton
          cargando={calculando}
          disabled={!editable || !estructuraValida || dirty}
          onClick={() => void calcular()}
        >
          Calcular menú
        </Boton>
      </div>

      {!estructuraValida ? (
        <Aviso tono="advertencia" titulo="Estructura incompleta">
          Cada día necesita una comida con un platillo y al menos un
          ingrediente antes de guardar o calcular.
        </Aviso>
      ) : null}
      {dirty && estructuraValida ? (
        <Aviso tono="info" titulo="Cambios sin guardar">
          Guarda el borrador antes de calcular. Al guardar, el cálculo anterior
          queda desactualizado.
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
            <Boton variante="terciario" onClick={() => window.location.reload()}>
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
      {mensaje ? <Aviso tono="exito" titulo="Listo">{mensaje}</Aviso> : null}

      <div className="constructor__rejilla">
        <div className="constructor__arbol">
          <section className="panel">
            <div className="panel__cabecera">
              <h2 className="t-h2">Datos del menú</h2>
            </div>
            <div className="panel__cuerpo">
              <Campo
                id="menu-nombre-editor"
                etiqueta="Nombre"
                value={nombre}
                onChange={(evento) => setNombre(evento.target.value)}
                requerido
              />
              <CampoArea
                id="menu-descripcion-editor"
                etiqueta="Descripción"
                value={descripcion}
                onChange={(evento) => setDescripcion(evento.target.value)}
                rows={2}
              />
            </div>
          </section>

          {estructura.dias.map((dia) => (
            <section className="panel" key={dia.dia}>
              <div className="panel__cabecera">
                <div className="pagina__cabecera">
                  <h2 className="t-h2">Día {dia.dia}</h2>
                  <div className="formulario__acciones">
                    <Boton
                      tamano="pequeno"
                      variante="secundario"
                      onClick={() => agregarComida(dia.dia)}
                    >
                      Agregar comida
                    </Boton>
                    {menu.tipo !== "diario" && estructura.dias.length > 1 ? (
                      <Boton
                        tamano="pequeno"
                        variante="terciario"
                        onClick={() => quitarDia(dia.dia)}
                      >
                        Quitar día
                      </Boton>
                    ) : null}
                  </div>
                </div>
              </div>
              <div className="panel__cuerpo">
                {dia.comidas.map((comida, indiceComida) => (
                  <article className="constructor__comida" key={comida.id ?? indiceComida}>
                    <div className="constructor__comida-cabecera">
                      <label className="campo">
                        <span className="campo__etiqueta">Comida {indiceComida + 1}</span>
                        <input
                          className="entrada"
                          value={comida.nombre}
                          onChange={(evento) =>
                            cambiarComidaNombre(dia.dia, indiceComida, evento.target.value)
                          }
                          required
                        />
                      </label>
                      <div className="formulario__acciones">
                        <Boton
                          tamano="pequeno"
                          variante="terciario"
                          onClick={() => moverComida(dia.dia, indiceComida, -1)}
                          disabled={indiceComida === 0}
                          aria-label={`Subir ${comida.nombre}`}
                        >
                          Subir
                        </Boton>
                        <Boton
                          tamano="pequeno"
                          variante="terciario"
                          onClick={() => moverComida(dia.dia, indiceComida, 1)}
                          disabled={indiceComida === dia.comidas.length - 1}
                          aria-label={`Bajar ${comida.nombre}`}
                        >
                          Bajar
                        </Boton>
                        <Boton
                          tamano="pequeno"
                          variante="peligro"
                          onClick={() => quitarComida(dia.dia, indiceComida)}
                          disabled={dia.comidas.length <= 1}
                        >
                          Quitar comida
                        </Boton>
                      </div>
                    </div>

                    {comida.platillos.map((platillo, indicePlatillo) => (
                      <div className="constructor__platillo" key={platillo.id ?? indicePlatillo}>
                        <p className="t-pequeno">{platillo.nombre}</p>
                        <ul className="constructor__ingredientes">
                          {platillo.ingredientes.map((ingrediente, indice) => (
                            <li key={`${ingrediente.alimento_id}-${indice}`}>
                              <span>{ingrediente.nombre}</span>
                              <label className="constructor__peso">
                                <span className="t-micro">Peso (g)</span>
                                <input
                                  className="entrada"
                                  type="number"
                                  min="1"
                                  step="1"
                                  value={ingrediente.peso_g}
                                  onChange={(evento) =>
                                    cambiarPeso(
                                      dia.dia,
                                      indiceComida,
                                      indicePlatillo,
                                      indice,
                                      Number(evento.target.value),
                                    )
                                  }
                                />
                              </label>
                              <span className="formulario__acciones">
                                <Boton
                                  tamano="pequeno"
                                  variante="terciario"
                                  onClick={() =>
                                    moverIngrediente(
                                      dia.dia,
                                      indiceComida,
                                      indicePlatillo,
                                      indice,
                                      -1,
                                    )
                                  }
                                  disabled={indice === 0}
                                  aria-label={`↑ Subir ${ingrediente.nombre}`}
                                >
                                  ↑
                                </Boton>
                                <Boton
                                  tamano="pequeno"
                                  variante="terciario"
                                  onClick={() =>
                                    moverIngrediente(
                                      dia.dia,
                                      indiceComida,
                                      indicePlatillo,
                                      indice,
                                      1,
                                    )
                                  }
                                  disabled={indice === platillo.ingredientes.length - 1}
                                  aria-label={`↓ Bajar ${ingrediente.nombre}`}
                                >
                                  ↓
                                </Boton>
                                <Boton
                                  tamano="pequeno"
                                  variante="terciario"
                                  onClick={() =>
                                    quitarIngrediente(
                                      dia.dia,
                                      indiceComida,
                                      indicePlatillo,
                                      indice,
                                    )
                                  }
                                  aria-label={`Quitar ${ingrediente.nombre}`}
                                >
                                  Quitar
                                </Boton>
                              </span>
                            </li>
                          ))}
                        </ul>
                        <div className="formulario__acciones">
                          <Boton
                            tamano="pequeno"
                            variante="secundario"
                            onClick={() =>
                              abrirBuscador(dia.dia, indiceComida, indicePlatillo)
                            }
                          >
                            Agregar ingrediente
                          </Boton>
                          <Boton
                            tamano="pequeno"
                            variante="terciario"
                            onClick={() => agregarPlatillo(dia.dia, indiceComida)}
                          >
                            Agregar platillo
                          </Boton>
                        </div>

                        {destino &&
                        destino.dia === dia.dia &&
                        destino.comida === indiceComida &&
                        destino.platillo === indicePlatillo ? (
                          <div className="constructor__buscador">
                            <div className="formulario__acciones">
                              <label className="campo">
                                <span className="campo__etiqueta">Buscar alimento</span>
                                <input
                                  className="entrada"
                                  value={busqueda}
                                  onChange={(evento) => setBusqueda(evento.target.value)}
                                  onKeyDown={(evento) => {
                                    if (evento.key === "Enter") {
                                      evento.preventDefault();
                                      void buscar();
                                    }
                                    if (evento.key === "Escape") setDestino(null);
                                  }}
                                  autoFocus
                                />
                              </label>
                              <Boton
                                tamano="pequeno"
                                variante="secundario"
                                cargando={buscando}
                                onClick={() => void buscar()}
                              >
                                Buscar
                              </Boton>
                              <Boton
                                tamano="pequeno"
                                variante="terciario"
                                onClick={() => setDestino(null)}
                              >
                                Cancelar
                              </Boton>
                            </div>
                            {resultados.length > 0 ? (
                              <ul className="lista-solicitudes">
                                {resultados.map((alimento) => (
                                  <li key={alimento.id}>
                                    <span>
                                      {alimento.nombre}{" "}
                                      <span className="t-pequeno">
                                        ({alimento.macronutrientes.energia_kcal ?? "Sin dato"} kcal/100 g)
                                      </span>
                                    </span>
                                    <Boton
                                      tamano="pequeno"
                                      variante="secundario"
                                      onClick={() => agregarIngrediente(alimento)}
                                    >
                                      Agregar
                                    </Boton>
                                  </li>
                                ))}
                              </ul>
                            ) : null}
                          </div>
                        ) : null}
                      </div>
                    ))}
                  </article>
                ))}
              </div>
            </section>
          ))}

          {menu.tipo !== "diario" ? (
            <Boton variante="secundario" onClick={agregarDia} disabled={estructura.dias.length >= 7}>
              Agregar día
            </Boton>
          ) : null}
        </div>

        <aside className="constructor__panel" aria-label="Panel nutrimental en vivo">
          <div className="panel">
            <div className="panel__cabecera">
              <div className="pagina__cabecera">
                <h2 className="t-h2">Etiqueta en vivo</h2>
                <span className="t-micro" role="status" aria-live="polite">
                  {estadoPreview === "calculando"
                    ? "Calculando…"
                    : estadoPreview === "error"
                      ? "Sin cálculo"
                      : estadoPreview === "listo"
                        ? "Cálculo actualizado"
                        : "Agrega ingredientes"}
                </span>
              </div>
            </div>
            <div className="panel__cuerpo" aria-live="polite">
              {!previewVisible ? (
                <p className="t-pequeno">
                  El cálculo aparecerá al agregar ingredientes.
                </p>
              ) : (
                <>
                  <dl className="datos-lista">
                    {Object.entries(previewVisible.totales)
                      .filter(([clave]) => ETIQUETAS[clave])
                      .map(([clave, valor]) => (
                        <div className="dato" key={clave}>
                          <dt>{ETIQUETAS[clave]}</dt>
                          <dd>
                            <span
                              className={
                                valor === null ? "valor valor--faltante" : undefined
                              }
                            >
                              {valorTotal(valor)}
                            </span>
                          </dd>
                        </div>
                      ))}
                  </dl>
                  {previewVisible.incompletos.length > 0 ? (
                    <Aviso tono="advertencia" titulo="Total incompleto">
                      Faltan datos en {previewVisible.incompletos.length} nutrimentos.
                      Se muestran como “Sin dato”, no como cero.
                    </Aviso>
                  ) : null}
                  {CRITICOS.some((clave) =>
                    previewVisible.incompletos.includes(clave),
                  ) ? (
                    <p className="t-pequeno">
                      Críticos con dato faltante:{" "}
                      {CRITICOS.filter((clave) =>
                        previewVisible.incompletos.includes(clave),
                      ).join(", ")}
                      .
                    </p>
                  ) : null}
                  {previewVisible.advertencias.length > 0 ? (
                    <div>
                      <p className="t-micro">
                        {previewVisible.advertencias.length} Insight
                        {previewVisible.advertencias.length === 1 ? "" : "s"}
                      </p>
                      <ul className="lista-solicitudes">
                        {previewVisible.advertencias.map((texto) => (
                          <li key={texto}>{texto}</li>
                        ))}
                      </ul>
                    </div>
                  ) : null}
                </>
              )}
              <p className="t-micro">
                Apoyo a la decisión. La responsabilidad clínica es de quien
                prescribe.
              </p>
            </div>
          </div>

          {vigente && previewVisible ? (
            <div className="panel">
              <div className="panel__cabecera">
                <h2 className="t-h2">Ajuste manual</h2>
                <p className="t-pequeno">
                  El motivo es obligatorio y queda en el historial.
                </p>
              </div>
              <div className="panel__cuerpo">
                {ajuste ? (
                  <form className="formulario" onSubmit={guardarAjuste}>
                    <label className="campo">
                      <span className="campo__etiqueta">Nutrimento</span>
                      <select
                        className="selector"
                        value={ajuste.nutrimento}
                        onChange={(evento) =>
                          setAjuste({ ...ajuste, nutrimento: evento.target.value })
                        }
                      >
                        {NUTRIMENTOS_AJUSTE.map((clave) => (
                          <option key={clave} value={clave}>
                            {ETIQUETAS[clave]}
                          </option>
                        ))}
                      </select>
                    </label>
                    <Campo
                      id="ajuste-valor"
                      etiqueta="Valor nuevo"
                      type="number"
                      step="any"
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
                        onClick={() => setAjuste(null)}
                      >
                        Cancelar
                      </Boton>
                    </div>
                  </form>
                ) : (
                  <Boton
                    variante="secundario"
                    onClick={() =>
                      setAjuste({
                        nutrimento: "energia_kcal",
                        valor: String(
                          menu.totales_efectivos?.energia_kcal ??
                            previewVisible.totales.energia_kcal ??
                            "",
                        ),
                        motivo: "",
                      })
                    }
                  >
                    Ajustar un total
                  </Boton>
                )}
                {menu.ajustes_manuales.length > 0 ? (
                  <ul className="lista-solicitudes">
                    {menu.ajustes_manuales.map((registro, indice) => {
                      const item = registro as Record<string, unknown>;
                      return (
                        <li key={indice}>
                          <span>
                            {ETIQUETAS[String(item.nutrimento)] ?? String(item.nutrimento)}
                            {": "}
                            {String(item.valor_nuevo)}
                            {item.vigente ? " (vigente)" : " (histórico)"}
                          </span>
                          <span className="t-pequeno">{String(item.motivo ?? "")}</span>
                        </li>
                      );
                    })}
                  </ul>
                ) : null}
              </div>
            </div>
          ) : null}

          <div className="panel">
            <div className="panel__cabecera">
              <h2 className="t-h2">Asignar</h2>
              {!vigente ? (
                <p className="t-pequeno">
                  Solo los menús calculados y vigentes se pueden asignar.
                </p>
              ) : null}
            </div>
            <div className="panel__cuerpo">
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
                      onChange={(evento) => setPacienteId(evento.target.value)}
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
                    etiqueta="Fecha de inicio"
                    type="date"
                    value={fechaInicio}
                    onChange={(evento) => setFechaInicio(evento.target.value)}
                    requerido
                  />
                  <Boton
                    variante="secundario"
                    cargando={asignando}
                    disabled={!vigente}
                    onClick={() => void asignar()}
                  >
                    Asignar menú
                  </Boton>
                </div>
              )}
              <p className="t-micro">
                Fecha de referencia: {fecha(menu.fecha_inicio)}.
              </p>
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
}
