"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type ChangeEvent } from "react";

import { Aviso, Boton } from "@/components/ui";
import { apiCliente } from "@/lib/api/cliente";
import { mensajeDeError } from "@/lib/api/errores";
import type { Importacion, PaginaImportaciones } from "@/lib/api/tipos";

const ESTADOS_ACTIVOS = new Set(["pendiente", "procesando"]);

const ETIQUETAS_ESTADO: Record<Importacion["estado"], string> = {
  pendiente: "En cola",
  procesando: "Procesando",
  completada: "Completada",
  con_errores: "Con errores",
  fallida: "Fallida",
};

const TONOS_ESTADO: Record<Importacion["estado"], string> = {
  pendiente: "advertencia",
  procesando: "advertencia",
  completada: "exito",
  con_errores: "peligro",
  fallida: "peligro",
};

function tamano(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  return `${(bytes / 1024).toFixed(1)} KB`;
}

function fecha(valor: string | null): string {
  if (!valor) return "—";
  return new Intl.DateTimeFormat("es-MX", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(valor));
}

function InsigniaImportacion({ estado }: { estado: Importacion["estado"] }) {
  return (
    <span className={`insignia insignia--${TONOS_ESTADO[estado]}`}>
      <span className="insignia__punto" aria-hidden="true" />
      {ETIQUETAS_ESTADO[estado]}
    </span>
  );
}

function TarjetaImportacion({ item }: { item: Importacion }) {
  return (
    <article className="panel" aria-live="polite">
      <div className="panel__cabecera">
        <div>
          <h2 className="t-h2">Última importación</h2>
          <p className="t-pequeno">
            {item.nombre_archivo} · {tamano(item.tamano_bytes)}
            {item.filas > 0 ? ` · ${item.filas} filas` : ""}
          </p>
        </div>
        <InsigniaImportacion estado={item.estado} />
      </div>
      <div className="panel__cuerpo">
        {ESTADOS_ACTIVOS.has(item.estado) ? (
          <Aviso tono="info" titulo="Procesando en segundo plano">
            Puedes cerrar esta página: el avance se conserva y aparecerá en el
            historial al volver.
          </Aviso>
        ) : null}

        {item.estado === "completada" ? (
          <Aviso tono="exito" titulo="Menús creados y calculados">
            <p>
              Se crearon {item.menu_ids.length} menú
              {item.menu_ids.length === 1 ? "" : "s"} con sus cálculos. Ya
              puedes abrirlos, ajustarlos o asignarlos.
            </p>
            <div className="formulario__acciones">
              {item.menu_ids.map((menuId) => (
                <Link
                  className="boton boton--secundario boton--pequeno"
                  href={`/nutriologo/menus/${menuId}`}
                  key={menuId}
                >
                  Abrir menú
                </Link>
              ))}
            </div>
          </Aviso>
        ) : null}

        {item.estado === "con_errores" ? (
          <Aviso tono="peligro" titulo="No se creó ningún menú">
            Corrige las filas señaladas y vuelve a cargar el archivo. Los
            errores se muestran por fila y columna.
            {item.errores.length > 0 ? (
              <div className="tabla-marco" style={{ marginTop: "0.75rem" }}>
                <div className="tabla-scroll">
                  <table className="tabla">
                    <caption className="t-pequeno">
                      Errores de la importación
                    </caption>
                    <thead>
                      <tr>
                        <th scope="col">Fila</th>
                        <th scope="col">Columna</th>
                        <th scope="col">Detalle</th>
                      </tr>
                    </thead>
                    <tbody>
                      {item.errores.map((error, indice) => (
                        <tr key={`${error.fila}-${error.columna}-${indice}`}>
                          <td className="num">{error.fila ?? "—"}</td>
                          <td>{error.columna ?? "Archivo"}</td>
                          <td>{error.mensaje}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            ) : null}
          </Aviso>
        ) : null}

        {item.estado === "fallida" ? (
          <Aviso tono="peligro" titulo="No se pudo procesar el archivo">
            {item.error_general ??
              "Ocurrió un error inesperado. Vuelve a cargar el archivo."}
          </Aviso>
        ) : null}

        <p className="t-pequeno">
          Iniciada: {fecha(item.iniciado_en ?? item.creado_en)} · Terminada:{" "}
          {fecha(item.terminado_en)}
        </p>
      </div>
    </article>
  );
}

export function ImportadorMenus({
  iniciales,
}: {
  iniciales: PaginaImportaciones;
}) {
  const aviso = useRef<HTMLDivElement>(null);
  const [historial, setHistorial] = useState<Importacion[]>(iniciales.items);
  const [actual, setActual] = useState<Importacion | null>(
    iniciales.items[0] ?? null,
  );
  const [archivo, setArchivo] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [subiendo, setSubiendo] = useState(false);

  useEffect(() => {
    if (!actual || !ESTADOS_ACTIVOS.has(actual.estado)) return;
    let vigente = true;
    const temporizador = window.setInterval(async () => {
      try {
        const nueva = await apiCliente<Importacion>(
          `/api/v1/importaciones/${actual.id}` as never,
        );
        if (!vigente) return;
        setActual(nueva);
        setHistorial((previos) => [
          nueva,
          ...previos.filter((item) => item.id !== nueva.id),
        ]);
      } catch {
        if (vigente) {
          setError(
            "No pudimos consultar el avance. Revisa el historial en unos minutos.",
          );
        }
      }
    }, 2000);
    return () => {
      vigente = false;
      window.clearInterval(temporizador);
    };
  }, [actual]);

  function elegirArchivo(evento: ChangeEvent<HTMLInputElement>): void {
    const elegido = evento.target.files?.[0] ?? null;
    setArchivo(elegido);
    setError(null);
    if (elegido && elegido.size > 900_000) {
      setError(
        "El archivo supera 900 KB. Divide los menús en varios archivos antes de cargarlo.",
      );
    }
  }

  async function subir(): Promise<void> {
    if (!archivo || subiendo) return;
    setSubiendo(true);
    setError(null);
    try {
      const datos = new FormData();
      datos.append("archivo", archivo);
      const nueva = await apiCliente<Importacion>(
        "/api/v1/importaciones",
        { method: "POST", body: datos },
      );
      setActual(nueva);
      setHistorial((previos) => [
        nueva,
        ...previos.filter((item) => item.id !== nueva.id),
      ]);
      setArchivo(null);
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
    } finally {
      setSubiendo(false);
    }
  }

  return (
    <div className="pagina__rejilla">
      <section className="panel" aria-labelledby="cargar-archivo">
        <div className="panel__cabecera">
          <div>
            <h2 className="t-h2" id="cargar-archivo">
              Cargar plantilla
            </h2>
            <p className="t-pequeno">
              CSV o XLSX de hasta 900 KB, 10 menús y 2000 filas.
            </p>
          </div>
          <div className="formulario__acciones">
            <a
              className="boton boton--secundario boton--pequeno"
              href="/api/gateway/api/v1/importaciones/plantilla?formato=xlsx"
              download
            >
              Plantilla XLSX
            </a>
            <a
              className="boton boton--terciario boton--pequeno"
              href="/api/gateway/api/v1/importaciones/plantilla?formato=csv"
              download
            >
              Plantilla CSV
            </a>
          </div>
        </div>
        <div className="panel__cuerpo">
          <p className="t-pequeno">
            La plantilla crea menús completos y recalcula sus nutrientes. Usa
            una fila por ingrediente; el nombre del menú agrupa las filas. Si un
            alimento se repite en tu catálogo, captura su ID.
          </p>
          <div className="campo">
            <label className="campo__etiqueta" htmlFor="archivo-importacion">
              Archivo para importar
            </label>
            <input
              id="archivo-importacion"
              className="campo__control"
              type="file"
              accept=".csv,.xlsx"
              onChange={elegirArchivo}
            />
            <p className="campo__ayuda">
              Acepta .csv y .xlsx. El formato .xls antiguo no está soportado.
            </p>
          </div>
          {error ? (
            <div ref={aviso} tabIndex={-1}>
              <Aviso tono="peligro" titulo="No pudimos importar el archivo">
                {error}
              </Aviso>
            </div>
          ) : null}
          <div className="formulario__acciones">
            <Boton onClick={subir} cargando={subiendo} disabled={!archivo}>
              Importar menús
            </Boton>
          </div>
        </div>
      </section>

      {actual ? <TarjetaImportacion item={actual} /> : null}

      <section className="panel" aria-labelledby="historial-importaciones">
        <div className="panel__cabecera">
          <div>
            <h2 className="t-h2" id="historial-importaciones">
              Historial
            </h2>
            <p className="t-pequeno">
              Los archivos se procesan en segundo plano aunque cierres la
              página.
            </p>
          </div>
        </div>
        <div className="panel__cuerpo">
          {historial.length === 0 ? (
            <p className="t-pequeno">Todavía no has importado menús.</p>
          ) : (
            <div className="tabla-marco">
              <div className="tabla-scroll">
                <table className="tabla">
                  <thead>
                    <tr>
                      <th scope="col">Archivo</th>
                      <th scope="col">Estado</th>
                      <th scope="col">Filas</th>
                      <th scope="col">Menús</th>
                      <th scope="col">Creada</th>
                    </tr>
                  </thead>
                  <tbody>
                    {historial.map((item) => (
                      <tr key={item.id}>
                        <td>
                          <button
                            className="boton boton--terciario boton--pequeno"
                            type="button"
                            onClick={() => setActual(item)}
                          >
                            {item.nombre_archivo}
                          </button>
                        </td>
                        <td>
                          <InsigniaImportacion estado={item.estado} />
                        </td>
                        <td className="num">{item.filas}</td>
                        <td className="num">{item.menu_ids.length}</td>
                        <td>{fecha(item.creado_en)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
