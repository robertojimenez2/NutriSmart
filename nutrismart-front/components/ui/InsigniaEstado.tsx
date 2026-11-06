export type EstadoInsignia =
  | "activo"
  | "pendiente"
  | "rechazado"
  | "suspendido"
  | "revocado"
  | "borrador"
  | "calculado"
  | "archivado"
  | "incompleto"
  | "fuera_de_referencia";

type Tono = "exito" | "advertencia" | "peligro" | "neutro" | "incompleto";

const etiquetas: Record<EstadoInsignia, string> = {
  activo: "Activo",
  pendiente: "Pendiente",
  rechazado: "Rechazado",
  suspendido: "Suspendido",
  revocado: "Revocado",
  borrador: "Borrador",
  calculado: "Calculado",
  archivado: "Archivado",
  incompleto: "Total incompleto",
  fuera_de_referencia: "Fuera de referencia",
};

const tonos: Record<EstadoInsignia, Tono> = {
  activo: "exito",
  pendiente: "advertencia",
  rechazado: "peligro",
  suspendido: "peligro",
  revocado: "neutro",
  borrador: "advertencia",
  calculado: "exito",
  archivado: "neutro",
  incompleto: "incompleto",
  fuera_de_referencia: "advertencia",
};

export function InsigniaEstado({ estado }: { estado: EstadoInsignia }) {
  return (
    <span className={`insignia insignia--${tonos[estado]}`}>
      <span className="insignia__punto" aria-hidden="true" />
      {etiquetas[estado]}
    </span>
  );
}
