import { Esqueleto } from "@/components/ui";

export function CargandoZona() {
  return (
    <div className="cargando-zona" role="status" aria-live="polite">
      <span className="visualmente-oculto">Cargando contenido…</span>
      <Esqueleto forma="titulo" ancho="42%" />
      <Esqueleto forma="texto" ancho="68%" />
      <div className="cargando-zona__rejilla">
        <Esqueleto forma="panel" />
        <Esqueleto forma="panel" />
      </div>
    </div>
  );
}
