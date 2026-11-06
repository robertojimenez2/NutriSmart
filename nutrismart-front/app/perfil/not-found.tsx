import Link from "next/link";

import { EstadoPagina } from "@/components/estados/EstadoPagina";

export default function NotFound() {
  return (
    <EstadoPagina
      icono="advertencia"
      titulo="No encontramos esta página"
      acciones={
        <Link className="boton boton--primario" href="/perfil/datos">
          Volver a mis datos
        </Link>
      }
    >
      <p>La sección de perfil que buscas no existe.</p>
    </EstadoPagina>
  );
}
