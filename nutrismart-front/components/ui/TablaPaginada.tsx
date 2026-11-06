"use client";

import type { ReactNode } from "react";
import { Boton } from "./Boton";
import { Esqueleto } from "./Esqueleto";
import { EstadoVacio } from "./EstadoVacio";

export type Columna<T> = {
  clave: string;
  titulo: string;
  alinear?: "izquierda" | "derecha";
  render: (fila: T) => ReactNode;
};

type Props<T> = {
  etiqueta: string;
  columnas: Columna<T>[];
  filas: T[];
  total: number;
  pagina: number;
  tamano: number;
  obtenerClave: (fila: T) => string;
  onCambiarPagina: (pagina: number) => void;
  cargando?: boolean;
  vacio?: ReactNode;
};

export function TablaPaginada<T>({
  etiqueta,
  columnas,
  filas,
  total,
  pagina,
  tamano,
  obtenerClave,
  onCambiarPagina,
  cargando = false,
  vacio,
}: Props<T>) {
  const totalPaginas = Math.max(1, Math.ceil(total / tamano));
  const desde = total === 0 ? 0 : (pagina - 1) * tamano + 1;
  const hasta = Math.min(pagina * tamano, total);

  if (!cargando && filas.length === 0) {
    return (
      <>
        {vacio ?? (
          <EstadoVacio
            titulo="Aún no hay registros"
            descripcion="Cuando agregues el primero, aparecerá aquí con su fecha y estado."
          />
        )}
      </>
    );
  }

  return (
    <div className="tabla-marco">
      <div className="tabla-scroll">
        <table className="tabla">
          <caption className="visualmente-oculto">{etiqueta}</caption>
          <thead>
            <tr>
              {columnas.map((columna) => (
                <th
                  key={columna.clave}
                  scope="col"
                  className={
                    columna.alinear === "derecha" ? "der" : undefined
                  }
                >
                  {columna.titulo}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {cargando
              ? Array.from({ length: 3 }).map((_, indice) => (
                  <tr key={`esqueleto-${indice}`}>
                    <td colSpan={columnas.length}>
                      <Esqueleto forma="fila" ancho="100%" />
                    </td>
                  </tr>
                ))
              : filas.map((fila) => (
                  <tr key={obtenerClave(fila)}>
                    {columnas.map((columna) => (
                      <td
                        key={columna.clave}
                        className={
                          columna.alinear === "derecha" ? "der" : undefined
                        }
                      >
                        {columna.render(fila)}
                      </td>
                    ))}
                  </tr>
                ))}
          </tbody>
        </table>
      </div>
      <div className="paginacion">
        <p className="paginacion__datos">
          {cargando
            ? "Cargando registros"
            : total === 0
              ? "Sin registros"
              : `Mostrando ${desde} a ${hasta} de ${total}`}
        </p>
        <div className="paginacion__acciones">
          <span className="paginacion__datos">
            {cargando
              ? "Página 1"
              : `Página ${pagina} de ${totalPaginas}`}
          </span>
          <Boton
            variante="secundario"
            tamano="pequeno"
            onClick={() => onCambiarPagina(pagina - 1)}
            disabled={pagina <= 1 || cargando}
          >
            Anterior
          </Boton>
          <Boton
            variante="secundario"
            tamano="pequeno"
            onClick={() => onCambiarPagina(pagina + 1)}
            disabled={pagina >= totalPaginas || cargando}
          >
            Siguiente
          </Boton>
        </div>
      </div>
    </div>
  );
}
