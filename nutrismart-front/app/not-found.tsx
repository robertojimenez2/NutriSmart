import Link from "next/link";

import { EstadoPagina } from "@/components/estados/EstadoPagina";

export default function NotFound() {
  return (
    <EstadoPagina
      icono="advertencia"
      titulo="No encontramos esta página"
      acciones={
        <Link className="boton boton--primario" href="/">
          Ir al inicio
        </Link>
      }
    >
      <p>El enlace puede haber cambiado o la página ya no existe.</p>
    </EstadoPagina>
  );
}
