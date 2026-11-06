export type NombreIcono = "info" | "exito" | "advertencia" | "peligro";

type Props = {
  nombre: NombreIcono;
  tamano?: number;
  className?: string;
};

export function Icono({ nombre, tamano = 18, className }: Props) {
  const comun = {
    width: tamano,
    height: tamano,
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 1.7,
    strokeLinecap: "round" as const,
    strokeLinejoin: "round" as const,
    "aria-hidden": true,
    focusable: "false" as const,
    className,
  };

  if (nombre === "exito") {
    return (
      <svg {...comun}>
        <circle cx="12" cy="12" r="9" />
        <path d="m8 12 2.5 2.5L16 9" />
      </svg>
    );
  }

  if (nombre === "advertencia") {
    return (
      <svg {...comun}>
        <path d="M12 3.5 21 20H3L12 3.5Z" />
        <path d="M12 9v4.5" />
        <path d="M12 17h.01" />
      </svg>
    );
  }

  if (nombre === "peligro") {
    return (
      <svg {...comun}>
        <circle cx="12" cy="12" r="9" />
        <path d="m9 9 6 6" />
        <path d="m15 9-6 6" />
      </svg>
    );
  }

  return (
    <svg {...comun}>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 11v5" />
      <path d="M12 8h.01" />
    </svg>
  );
}
