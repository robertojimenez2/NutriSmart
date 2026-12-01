import Link from "next/link";

import { IconoNav, type NombreIconoNav } from "@/components/navegacion/iconos";
import { formatearNumero } from "@/lib/formato";

type Props = {
  icono: NombreIconoNav;
  etiqueta: string;
  valor: number;
  detalle: string;
  href: string;
  atencion?: boolean;
};

export function TarjetaResumen({
  icono,
  etiqueta,
  valor,
  detalle,
  href,
  atencion = false,
}: Props) {
  return (
    <Link className="tarjeta-resumen" href={href}>
      <span className="tarjeta-resumen__cabecera">
        <span
          className={`tarjeta-resumen__icono${
            atencion ? " tarjeta-resumen__icono--atencion" : ""
          }`}
        >
          <IconoNav nombre={icono} tamano={20} />
        </span>
        <span className="tarjeta-resumen__etiqueta">{etiqueta}</span>
      </span>
      <span className="tarjeta-resumen__valor">{formatearNumero(valor)}</span>
      <span className="tarjeta-resumen__detalle">{detalle}</span>
    </Link>
  );
}
