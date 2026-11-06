type Props = {
  ancho?: string;
  alto?: string;
  forma?: "texto" | "titulo" | "numero" | "fila" | "panel" | "circulo";
  className?: string;
};

const alturas: Record<NonNullable<Props["forma"]>, string> = {
  texto: "1em",
  titulo: "1.75rem",
  numero: "1.25rem",
  fila: "2.5rem",
  panel: "12rem",
  circulo: "40px",
};

export function Esqueleto({
  ancho = "100%",
  alto,
  forma = "texto",
  className = "",
}: Props) {
  const clases = [
    "esqueleto",
    forma === "circulo" ? "esqueleto--circulo" : "",
    forma === "panel" ? "esqueleto--panel" : "",
    className,
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <span
      className={clases}
      style={{ display: "block", width: ancho, height: alto ?? alturas[forma] }}
      aria-hidden="true"
    />
  );
}
