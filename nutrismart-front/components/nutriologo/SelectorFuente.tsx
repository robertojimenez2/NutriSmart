"use client";

import { usePathname, useRouter, useSearchParams } from "next/navigation";

export type FuenteAlimento = "usda" | "smae" | "bam";

const OPCIONES: { valor: FuenteAlimento | null; etiqueta: string }[] = [
  { valor: null, etiqueta: "Todas" },
  { valor: "usda", etiqueta: "USDA" },
  { valor: "smae", etiqueta: "SMAE" },
  { valor: "bam", etiqueta: "BAM" },
];

export function SelectorFuente({
  valor,
  onCambiar,
  etiqueta = "Fuente",
}: {
  valor: FuenteAlimento | null;
  onCambiar?: (fuente: FuenteAlimento | null) => void;
  etiqueta?: string;
}) {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();

  function cambiar(fuente: FuenteAlimento | null): void {
    if (onCambiar) {
      onCambiar(fuente);
      return;
    }
    const parametros = new URLSearchParams(searchParams.toString());
    if (fuente) parametros.set("fuente", fuente);
    else parametros.delete("fuente");
    parametros.delete("page");
    const consulta = parametros.toString();
    router.push(consulta ? `${pathname}?${consulta}` : pathname);
  }

  return (
    <div className="selector-fuente">
      <span className="selector-fuente__etiqueta">{etiqueta}</span>
      <div
        className="selector-fuente__opciones"
        role="group"
        aria-label="Filtrar por fuente de alimentos"
      >
        {OPCIONES.map((opcion) => (
          <button
            key={opcion.etiqueta}
            type="button"
            className="selector-fuente__boton"
            aria-pressed={valor === opcion.valor}
            onClick={() => cambiar(opcion.valor)}
          >
            {opcion.etiqueta}
          </button>
        ))}
      </div>
    </div>
  );
}
