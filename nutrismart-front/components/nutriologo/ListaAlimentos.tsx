import { Aviso } from "@/components/ui";
import type { Alimento, Pagina } from "@/lib/api/tipos";
import { formatearDato } from "@/lib/formato";

export function ListaAlimentos({ datos }: { datos: Pagina<Alimento> }) {
  if (datos.items.length === 0) {
    return <Aviso tono="info">No hay alimentos que coincidan con los filtros.</Aviso>;
  }

  return (
    <div className="pagina__rejilla">
      {datos.items.map((alimento) => (
        <article className="panel" key={alimento.id}>
          <div className="panel__cabecera">
            <h2 className="t-h2">{alimento.nombre}</h2>
            <p className="t-pequeno">
              {alimento.grupo_smae ?? "Sin grupo"} ·{" "}
              {alimento.fuente.dataset ?? alimento.fuente.tipo}
              {alimento.fuente.version ? ` ${alimento.fuente.version}` : ""}
            </p>
          </div>
          <div className="panel__cuerpo">
            <p className="t-pequeno">
              Porción: {formatearDato(alimento.porcion.cantidad_sugerida)}{" "}
              {alimento.porcion.unidad}
            </p>
            <dl className="datos-lista">
              <div className="dato">
                <dt>Energía</dt>
                <dd>{formatearDato(alimento.macronutrientes.energia_kcal, "kcal")}</dd>
              </div>
              <div className="dato">
                <dt>Proteína</dt>
                <dd>{formatearDato(alimento.macronutrientes.proteina_g, "g")}</dd>
              </div>
              <div className="dato">
                <dt>Sodio</dt>
                <dd>{formatearDato(alimento.minerales.sodio_mg, "mg")}</dd>
              </div>
              <div className="dato">
                <dt>Potasio</dt>
                <dd>{formatearDato(alimento.minerales.potasio_mg, "mg")}</dd>
              </div>
            </dl>
          </div>
        </article>
      ))}
    </div>
  );
}
