import type { ComponentPropsWithoutRef } from "react";

type Variante = "primario" | "secundario" | "terciario" | "peligro";
type Tamano = "pequeno" | "mediano" | "grande";

type Props = ComponentPropsWithoutRef<"button"> & {
  variante?: Variante;
  tamano?: Tamano;
  cargando?: boolean;
  anchoCompleto?: boolean;
};

export function Boton({
  variante = "primario",
  tamano = "mediano",
  cargando = false,
  anchoCompleto = false,
  className = "",
  children,
  disabled,
  ...props
}: Props) {
  const clases = [
    "boton",
    `boton--${variante}`,
    tamano !== "mediano" ? `boton--${tamano}` : "",
    anchoCompleto ? "boton--ancho" : "",
    className,
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <button
      type="button"
      className={clases}
      disabled={disabled || cargando}
      aria-busy={cargando || undefined}
      {...props}
    >
      {cargando ? <span className="boton__spinner" aria-hidden="true" /> : null}
      {children}
    </button>
  );
}
