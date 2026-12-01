export type ErrorFormulario = {
  id: string;
  mensaje: string;
};

export function ResumenErrores({
  id,
  errores,
}: {
  id: string;
  errores: ErrorFormulario[];
}) {
  if (errores.length === 0) return null;

  return (
    <section
      id={id}
      className="resumen-errores"
      role="alert"
      aria-labelledby={`${id}-titulo`}
      tabIndex={-1}
    >
      <h2 id={`${id}-titulo`}>Revisa estos campos antes de continuar</h2>
      <ul>
        {errores.map((error, indice) => (
          <li key={`${error.id}-${indice}`}>
            <a href={`#${error.id}`}>{error.mensaje}</a>
          </li>
        ))}
      </ul>
    </section>
  );
}
