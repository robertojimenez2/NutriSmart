import Link from "next/link";

import { EstadoPagina } from "@/components/estados/EstadoPagina";

export default function NotFound() {
  return (
    <EstadoPagina
      icono="advertencia"
      titulo="No encontramos este paciente"
      acciones={
        <Link
          className="boton boton--primario"
          href="/nutriologo/pacientes"
        >
          Volver a pacientes
        </Link>
      }
    >
      <p>
        El paciente no existe, no está vinculado a tu cuenta o el enlace dejó
        de ser válido.
      </p>
    </EstadoPagina>
  );
}
