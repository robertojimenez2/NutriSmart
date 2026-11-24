"use client";

import { useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";

import { Aviso, Boton, Campo, Dialogo } from "@/components/ui";
import { apiCliente } from "@/lib/api/cliente";
import { mensajeDeError } from "@/lib/api/errores";
import type { Alimento } from "@/lib/api/tipos";

function numeroOpcional(valor: string): number | null {
  return valor.trim() === "" ? null : Number(valor);
}

function texto(valor: number | null | undefined): string {
  return valor == null ? "" : String(valor);
}

type Props = {
  alimento: Alimento;
};

export function AccionesAlimentoGlobal({ alimento }: Props) {
  const router = useRouter();
  const [editando, setEditando] = useState(false);
  const [desactivando, setDesactivando] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function desactivar(): Promise<void> {
    if (
      !window.confirm(
        `¿Desactivar "${alimento.nombre}" del catálogo global? Dejará de aparecer en las búsquedas.`,
      )
    ) {
      return;
    }
    setDesactivando(true);
    setError(null);
    try {
      await apiCliente(`/api/v1/alimentos/${alimento.id}` as never, {
        method: "DELETE",
      });
      router.refresh();
    } catch (fallo) {
      setError(mensajeDeError(fallo));
    } finally {
      setDesactivando(false);
    }
  }

  return (
    <div className="acciones-alimento">
      <Boton variante="secundario" tamano="pequeno" onClick={() => setEditando(true)}>
        Editar
      </Boton>
      <Boton
        variante="peligro"
        tamano="pequeno"
        cargando={desactivando}
        onClick={desactivar}
      >
        Desactivar
      </Boton>
      {error ? (
        <p className="campo__error" role="alert">
          {error}
        </p>
      ) : null}
      {editando ? (
        <Dialogo
          abierto
          onCerrar={() => setEditando(false)}
          titulo={`Editar ${alimento.nombre}`}
          descripcion="Los cambios se aplican al catálogo global y a los menús que usen este alimento."
        >
          <FormularioEdicion
            alimento={alimento}
            onGuardado={() => {
              setEditando(false);
              router.refresh();
            }}
            onCancelar={() => setEditando(false)}
          />
        </Dialogo>
      ) : null}
    </div>
  );
}

type FormularioProps = {
  alimento: Alimento;
  onGuardado: () => void;
  onCancelar: () => void;
};

function FormularioEdicion({ alimento, onGuardado, onCancelar }: FormularioProps) {
  const aviso = useRef<HTMLDivElement>(null);
  const [nombre, setNombre] = useState(alimento.nombre);
  const [nombreEn, setNombreEn] = useState(alimento.nombre_en);
  const [unidad, setUnidad] = useState(alimento.porcion.unidad);
  const [cantidad, setCantidad] = useState(texto(alimento.porcion.cantidad_sugerida));
  const [pesoBruto, setPesoBruto] = useState(texto(alimento.porcion.peso_bruto_g));
  const [pesoNeto, setPesoNeto] = useState(texto(alimento.porcion.peso_neto_g));
  const [energia, setEnergia] = useState(texto(alimento.macronutrientes.energia_kcal));
  const [proteina, setProteina] = useState(texto(alimento.macronutrientes.proteina_g));
  const [lipidos, setLipidos] = useState(texto(alimento.macronutrientes.lipidos_g));
  const [hidratos, setHidratos] = useState(
    texto(alimento.macronutrientes.hidratos_carbono_g),
  );
  const [sodio, setSodio] = useState(texto(alimento.minerales.sodio_mg));
  const [potasio, setPotasio] = useState(texto(alimento.minerales.potasio_mg));
  const [fosforo, setFosforo] = useState(texto(alimento.minerales.fosforo_mg));
  const [error, setError] = useState<string | null>(null);
  const [guardando, setGuardando] = useState(false);

  async function guardar(evento: FormEvent<HTMLFormElement>): Promise<void> {
    evento.preventDefault();
    if (guardando) return;
    setGuardando(true);
    setError(null);
    try {
      await apiCliente(`/api/v1/alimentos/${alimento.id}` as never, {
        method: "PATCH",
        body: JSON.stringify({
          nombre,
          nombre_en: nombreEn.trim() === "" ? nombre : nombreEn,
          porcion: {
            ...alimento.porcion,
            cantidad_sugerida: numeroOpcional(cantidad),
            unidad,
            peso_bruto_g: numeroOpcional(pesoBruto),
            peso_neto_g: numeroOpcional(pesoNeto),
          },
          macronutrientes: {
            ...alimento.macronutrientes,
            energia_kcal: numeroOpcional(energia),
            proteina_g: numeroOpcional(proteina),
            lipidos_g: numeroOpcional(lipidos),
            hidratos_carbono_g: numeroOpcional(hidratos),
          },
          minerales: {
            ...alimento.minerales,
            sodio_mg: numeroOpcional(sodio),
            potasio_mg: numeroOpcional(potasio),
            fosforo_mg: numeroOpcional(fosforo),
          },
        }),
      });
      onGuardado();
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
    } finally {
      setGuardando(false);
    }
  }

  return (
    <form className="formulario" onSubmit={guardar}>
      <div className="pagina__rejilla">
        <Campo
          id={`editar-nombre-${alimento.id}`}
          etiqueta="Nombre"
          value={nombre}
          onChange={(e) => setNombre(e.target.value)}
          requerido
        />
        <Campo
          id={`editar-nombre-en-${alimento.id}`}
          etiqueta="Nombre en inglés"
          value={nombreEn}
          onChange={(e) => setNombreEn(e.target.value)}
          ayuda="Si se deja vacío, se usa el nombre en español."
        />
        <Campo
          id={`editar-unidad-${alimento.id}`}
          etiqueta="Unidad de la porción"
          value={unidad}
          onChange={(e) => setUnidad(e.target.value)}
          requerido
        />
        <Campo
          id={`editar-cantidad-${alimento.id}`}
          etiqueta="Cantidad sugerida"
          type="number"
          step="any"
          value={cantidad}
          onChange={(e) => setCantidad(e.target.value)}
        />
      </div>
      <fieldset className="formulario">
        <legend className="campo__etiqueta">Pesos de la porción (opcional)</legend>
        <div className="pagina__rejilla">
          <Campo
            id={`editar-peso-bruto-${alimento.id}`}
            etiqueta="Peso bruto (g)"
            type="number"
            step="any"
            value={pesoBruto}
            onChange={(e) => setPesoBruto(e.target.value)}
          />
          <Campo
            id={`editar-peso-neto-${alimento.id}`}
            etiqueta="Peso neto (g)"
            type="number"
            step="any"
            value={pesoNeto}
            onChange={(e) => setPesoNeto(e.target.value)}
          />
        </div>
      </fieldset>
      <fieldset className="formulario">
        <legend className="campo__etiqueta">Macronutrientes por porción</legend>
        <div className="pagina__rejilla">
          <Campo
            id={`editar-energia-${alimento.id}`}
            etiqueta="Energía (kcal)"
            type="number"
            step="any"
            value={energia}
            onChange={(e) => setEnergia(e.target.value)}
          />
          <Campo
            id={`editar-proteina-${alimento.id}`}
            etiqueta="Proteína (g)"
            type="number"
            step="any"
            value={proteina}
            onChange={(e) => setProteina(e.target.value)}
          />
          <Campo
            id={`editar-lipidos-${alimento.id}`}
            etiqueta="Lípidos (g)"
            type="number"
            step="any"
            value={lipidos}
            onChange={(e) => setLipidos(e.target.value)}
          />
          <Campo
            id={`editar-hidratos-${alimento.id}`}
            etiqueta="Carbohidratos (g)"
            type="number"
            step="any"
            value={hidratos}
            onChange={(e) => setHidratos(e.target.value)}
          />
        </div>
      </fieldset>
      <fieldset className="formulario">
        <legend className="campo__etiqueta">Minerales críticos (opcional)</legend>
        <div className="pagina__rejilla">
          <Campo
            id={`editar-sodio-${alimento.id}`}
            etiqueta="Sodio (mg)"
            type="number"
            step="any"
            value={sodio}
            onChange={(e) => setSodio(e.target.value)}
          />
          <Campo
            id={`editar-potasio-${alimento.id}`}
            etiqueta="Potasio (mg)"
            type="number"
            step="any"
            value={potasio}
            onChange={(e) => setPotasio(e.target.value)}
          />
          <Campo
            id={`editar-fosforo-${alimento.id}`}
            etiqueta="Fósforo (mg)"
            type="number"
            step="any"
            value={fosforo}
            onChange={(e) => setFosforo(e.target.value)}
          />
        </div>
      </fieldset>
      {error ? (
        <div ref={aviso} tabIndex={-1}>
          <Aviso tono="peligro" titulo="No pudimos guardar los cambios">
            {error}
          </Aviso>
        </div>
      ) : null}
      <div className="formulario__acciones">
        <Boton variante="secundario" onClick={onCancelar}>
          Cancelar
        </Boton>
        <Boton type="submit" cargando={guardando}>
          Guardar cambios
        </Boton>
      </div>
    </form>
  );
}
