import Link from "next/link";
import type { ReactNode } from "react";

type Props = {
  titulo: string;
  descripcion: string;
  children: ReactNode;
};

export function MarcoAcceso({ titulo, descripcion, children }: Props) {
  return (
    <main className="acceso-simple">
      <header className="acceso-simple__cabecera">
        <Link className="acceso-simple__marca" href="/">
          NutriSmart
        </Link>
        <Link className="t-pequeno" href="/login">
          Volver a iniciar sesión
        </Link>
      </header>
      <section className="acceso-simple__panel" aria-labelledby="titulo-acceso">
        <div className="acceso-simple__texto">
          <p className="t-micro">Cuenta y acceso</p>
          <h1 className="t-h1" id="titulo-acceso">
            {titulo}
          </h1>
          <p className="t-cuerpo">{descripcion}</p>
        </div>
        {children}
      </section>
    </main>
  );
}
