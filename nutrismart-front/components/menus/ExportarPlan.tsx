export function ExportarPlan({
  urlBase,
  nombre,
}: {
  urlBase: string;
  nombre: string;
}) {
  return (
    <div
      className="formulario__acciones"
      role="group"
      aria-label={`Exportar ${nombre}`}
    >
      <span className="t-pequeno">Exportar:</span>
      <a
        className="boton boton--secundario boton--pequeno"
        href={`${urlBase}?formato=pdf`}
        target="_blank"
        rel="noopener noreferrer"
        title="Abrir el plan en PDF para imprimir"
      >
        PDF
      </a>
      <a
        className="boton boton--secundario boton--pequeno"
        href={`${urlBase}?formato=xlsx`}
        download
        title="Descargar el plan y sus cálculos en Excel"
      >
        XLSX
      </a>
      <a
        className="boton boton--secundario boton--pequeno"
        href={`${urlBase}?formato=csv`}
        download
        title="Descargar el plan y sus cálculos en CSV"
      >
        CSV
      </a>
    </div>
  );
}
