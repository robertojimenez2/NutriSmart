"use client";

import { useRouter } from "next/navigation";

import { Boton } from "@/components/ui/Boton";

type Props = {
  fallbackHref: string;
};

export function BotonRegresar({ fallbackHref }: Props) {
  const router = useRouter();

  function regresar() {
    if (window.history.length > 1) {
      router.back();
      return;
    }

    router.push(fallbackHref);
  }

  return (
    <Boton
      className="perfil__regresar"
      variante="secundario"
      aria-label="Regresar a la página anterior"
      onClick={regresar}
    >
      Regresar
    </Boton>
  );
}
