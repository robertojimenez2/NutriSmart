import Link from "next/link";

import { EstadoPagina } from "@/components/estados/EstadoPagina";

export default function NotFound() {
  return (
    <EstadoPagina
      icono="advertencia"
      titulo="No encontramos esta página"
      acciones={
        <Link className="boton boton--primario" href="/paciente/inicio">
          Volver al inicio
        </Link>
      }
    >
      <p>El menú o la sección que buscas ya no está disponible.</p>
    </EstadoPagina>
  );
}
