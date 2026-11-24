"use client";

import { useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";

import { Aviso, Boton, Campo } from "@/components/ui";
import { apiCliente } from "@/lib/api/cliente";
import { mensajeDeError } from "@/lib/api/errores";

function numeroOpcional(valor: string): number | null {
  return valor.trim() === "" ? null : Number(valor);
}

type Props = {
  global?: boolean;
};

export function FormularioAlimentoPropio({ global = false }: Props) {
  const router = useRouter();
  const aviso = useRef<HTMLDivElement>(null);
  const [nombre, setNombre] = useState("");
  const [unidad, setUnidad] = useState("100 g");
  const [energia, setEnergia] = useState("");
  const [proteina, setProteina] = useState("");
  const [lipidos, setLipidos] = useState("");
  const [hidratos, setHidratos] = useState("");
  const [sodio, setSodio] = useState("");
  const [potasio, setPotasio] = useState("");
  const [fosforo, setFosforo] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [exito, setExito] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  async function enviar(evento: FormEvent<HTMLFormElement>): Promise<void> {
    evento.preventDefault();
    if (enviando) return;
    setEnviando(true);
    setError(null);
    setExito(null);
    try {
      await apiCliente("/api/v1/alimentos", {
        method: "POST",
        body: JSON.stringify({
          nombre,
          nombre_en: nombre,
          fuente: { tipo: "manual" },
          porcion: {
            cantidad_sugerida: null,
            unidad,
            peso_bruto_g: null,
            peso_neto_g: null,
          },
          macronutrientes: {
            energia_kcal: numeroOpcional(energia),
            proteina_g: numeroOpcional(proteina),
            lipidos_g: numeroOpcional(lipidos),
            hidratos_carbono_g: numeroOpcional(hidratos),
          },
          minerales: {
            sodio_mg: numeroOpcional(sodio),
            potasio_mg: numeroOpcional(potasio),
            fosforo_mg: numeroOpcional(fosforo),
          },
        }),
      });
      setExito(
        global
          ? "Alimento global creado. Ya está disponible en el catálogo."
          : "Alimento propio creado. Ya se puede usar en tus menús.",
      );
      setNombre("");
      setEnergia("");
      setProteina("");
      setLipidos("");
      setHidratos("");
      setSodio("");
      setPotasio("");
      setFosforo("");
      router.refresh();
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
    } finally {
      setEnviando(false);
    }
  }

  return (
    <form className="formulario" onSubmit={enviar}>
      <div className="pagina__rejilla">
        <Campo id="alimento-nombre" etiqueta="Nombre" value={nombre} onChange={(e) => setNombre(e.target.value)} requerido />
        <Campo id="alimento-unidad" etiqueta="Unidad de la porción" value={unidad} onChange={(e) => setUnidad(e.target.value)} ayuda="Por ejemplo: 100 g, 1 pieza." requerido />
      </div>
      <fieldset className="formulario">
        <legend className="campo__etiqueta">Macronutrientes por porción</legend>
        <div className="pagina__rejilla">
          <Campo id="alimento-energia" etiqueta="Energía (kcal)" type="number" step="any" value={energia} onChange={(e) => setEnergia(e.target.value)} />
          <Campo id="alimento-proteina" etiqueta="Proteína (g)" type="number" step="any" value={proteina} onChange={(e) => setProteina(e.target.value)} />
          <Campo id="alimento-lipidos" etiqueta="Lípidos (g)" type="number" step="any" value={lipidos} onChange={(e) => setLipidos(e.target.value)} />
          <Campo id="alimento-hidratos" etiqueta="Carbohidratos (g)" type="number" step="any" value={hidratos} onChange={(e) => setHidratos(e.target.value)} />
        </div>
      </fieldset>
      <fieldset className="formulario">
        <legend className="campo__etiqueta">Minerales críticos (opcional)</legend>
        <div className="pagina__rejilla">
          <Campo id="alimento-sodio" etiqueta="Sodio (mg)" type="number" step="any" value={sodio} onChange={(e) => setSodio(e.target.value)} />
          <Campo id="alimento-potasio" etiqueta="Potasio (mg)" type="number" step="any" value={potasio} onChange={(e) => setPotasio(e.target.value)} />
          <Campo id="alimento-fosforo" etiqueta="Fósforo (mg)" type="number" step="any" value={fosforo} onChange={(e) => setFosforo(e.target.value)} />
        </div>
      </fieldset>
      <p className="t-pequeno">
        Deja vacío lo que no sepas: se guardará como “Sin dato”, no como cero.
      </p>
      {error ? <div ref={aviso} tabIndex={-1}><Aviso tono="peligro" titulo="No pudimos crear el alimento">{error}</Aviso></div> : null}
      {exito ? <Aviso tono="exito" titulo="Alimento creado">{exito}</Aviso> : null}
      <div className="formulario__acciones">
        <Boton type="submit" cargando={enviando}>
          {global ? "Crear alimento global" : "Crear alimento propio"}
        </Boton>
      </div>
    </form>
  );
}
