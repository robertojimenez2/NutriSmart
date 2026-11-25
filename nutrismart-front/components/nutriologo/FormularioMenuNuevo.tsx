"use client";

import { useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";

import { Aviso, Boton, Campo, CampoArea } from "@/components/ui";
import { apiCliente } from "@/lib/api/cliente";
import { mensajeDeError } from "@/lib/api/errores";
import { formatearDato } from "@/lib/formato";
import type { Alimento, Menu, Pagina } from "@/lib/api/tipos";

import { SelectorFuente, type FuenteAlimento } from "./SelectorFuente";

export function FormularioMenuNuevo() {
  const router = useRouter();
  const aviso = useRef<HTMLDivElement>(null);
  const [nombre, setNombre] = useState("");
  const [descripcion, setDescripcion] = useState("");
  const [tipo, setTipo] = useState<"diario" | "semanal" | "ciclico">(
    "diario",
  );
  const [fechaInicio, setFechaInicio] = useState(() =>
    new Date().toISOString().slice(0, 10),
  );
  const [busqueda, setBusqueda] = useState("");
  const [fuente, setFuente] = useState<FuenteAlimento | null>(null);
  const [resultados, setResultados] = useState<Alimento[]>([]);
  const [alimento, setAlimento] = useState<Alimento | null>(null);
  const [peso, setPeso] = useState("100");
  const [buscando, setBuscando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  async function buscar(): Promise<void> {
    if (!busqueda.trim() || buscando) return;
    setBuscando(true);
    setError(null);
    try {
      const consulta = new URLSearchParams({ q: busqueda, size: "6" });
      if (fuente) consulta.set("fuente", fuente);
      const datos = await apiCliente<Pagina<Alimento>>(
        `/api/v1/alimentos?${consulta}` as never,
      );
      setResultados(datos.items);
      if (datos.items.length === 0) {
        setError("No encontramos alimentos con ese nombre en el catálogo ni en tus alimentos propios.");
      }
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
    } finally {
      setBuscando(false);
    }
  }

  async function enviar(evento: FormEvent<HTMLFormElement>): Promise<void> {
    evento.preventDefault();
    if (enviando) return;
    if (!alimento) {
      setError("Elige un alimento para el primer platillo del menú.");
      aviso.current?.focus();
      return;
    }
    setEnviando(true);
    setError(null);
    try {
      const menu = await apiCliente<Menu>("/api/v1/menus", {
        method: "POST",
        body: JSON.stringify({
          nombre,
          descripcion: descripcion || null,
          tipo,
          fecha_inicio: tipo === "ciclico" ? fechaInicio : undefined,
          estructura: {
            dias: [
              {
                dia: 1,
                comidas: [
                  {
                    nombre: "Comida 1",
                    platillos: [
                      {
                        nombre: "Platillo 1",
                        ingredientes: [
                          {
                            alimento_id: alimento.id,
                            nombre: alimento.nombre,
                            peso_g: Number(peso),
                          },
                        ],
                      },
                    ],
                  },
                ],
              },
            ],
          },
        }),
      });
      router.push(`/nutriologo/menus/${menu.id}`);
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
      setEnviando(false);
    }
  }

  return (
    <form className="formulario" onSubmit={enviar}>
      <Campo
        id="menu-nombre"
        etiqueta="Nombre del menú"
        value={nombre}
        onChange={(evento) => setNombre(evento.target.value)}
        requerido
      />
      <CampoArea
        id="menu-descripcion"
        etiqueta="Descripción"
        value={descripcion}
        onChange={(evento) => setDescripcion(evento.target.value)}
        rows={3}
      />
      <label className="campo">
        <span className="campo__etiqueta">Tipo</span>
        <select
          className="selector"
          value={tipo}
          onChange={(evento) =>
            setTipo(
              evento.target.value as "diario" | "semanal" | "ciclico",
            )
          }
        >
          <option value="diario">Diario</option>
          <option value="semanal">Semanal</option>
          <option value="ciclico">Cíclico</option>
        </select>
      </label>
      {tipo === "ciclico" ? (
        <Campo
          id="menu-fecha-inicio-referencia"
          etiqueta="Fecha de inicio del ciclo"
          type="date"
          value={fechaInicio}
          onChange={(evento) => setFechaInicio(evento.target.value)}
          ayuda="Referencia del día 1 del patrón. Podrás cambiar la fecha después."
          requerido
        />
      ) : null}

      <fieldset className="formulario">
        <legend className="campo__etiqueta">Primer ingrediente</legend>
        <p className="t-pequeno">
          El menú necesita al menos un platillo con un ingrediente para poder
          crearse. Puedes buscar en el catálogo o en tus alimentos propios.
        </p>
        <SelectorFuente
          valor={fuente}
          etiqueta="Buscar en"
          onCambiar={(nueva) => {
            setFuente(nueva);
            setResultados([]);
            setAlimento(null);
          }}
        />
        <div className="formulario__acciones">
          <label className="campo">
            <span className="campo__etiqueta">Buscar alimento</span>
            <input
              className="entrada"
              value={busqueda}
              onChange={(evento) => setBusqueda(evento.target.value)}
              placeholder="Ej. avena"
            />
          </label>
          <Boton type="button" variante="secundario" cargando={buscando} onClick={() => void buscar()}>
            Buscar
          </Boton>
        </div>
        {resultados.length > 0 ? (
          <ul className="lista-solicitudes">
            {resultados.map((opcion) => (
              <li key={opcion.id}>
                <span>
                  {opcion.nombre}{" "}
                  <span className="t-pequeno">
                    ({formatearDato(opcion.macronutrientes.energia_kcal, "kcal/100 g")})
                  </span>
                </span>
                <Boton
                  type="button"
                  tamano="pequeno"
                  variante={alimento?.id === opcion.id ? "terciario" : "secundario"}
                  onClick={() => setAlimento(opcion)}
                >
                  {alimento?.id === opcion.id ? "Elegido" : "Elegir"}
                </Boton>
              </li>
            ))}
          </ul>
        ) : null}
        {alimento ? (
          <Campo
            id="menu-peso"
            etiqueta={`Peso de ${alimento.nombre} (g)`}
            type="number"
            min="1"
            step="1"
            value={peso}
            onChange={(evento) => setPeso(evento.target.value)}
            requerido
          />
        ) : null}
      </fieldset>

      {error ? (
        <div ref={aviso} tabIndex={-1}>
          <Aviso tono="peligro" titulo="No pudimos crear el menú">
            {error}
          </Aviso>
        </div>
      ) : null}
      <div className="formulario__acciones">
        <Boton type="submit" cargando={enviando} disabled={!alimento}>
          Crear menú
        </Boton>
      </div>
    </form>
  );
}
