import Link from "next/link";

import { EstadoPagina } from "@/components/estados/EstadoPagina";

export default function NotFound() {
  return (
    <EstadoPagina
      icono="advertencia"
      titulo="No encontramos esta solicitud"
      acciones={
        <Link className="boton boton--primario" href="/admin/solicitudes">
          Volver a solicitudes
        </Link>
      }
    >
      <p>La solicitud no existe o ya fue resuelta por otra persona.</p>
    </EstadoPagina>
  );
}
