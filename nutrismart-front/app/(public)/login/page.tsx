import type { Metadata } from "next";
import { Suspense } from "react";

import { Esqueleto } from "@/components/ui";
import { FormularioLogin } from "./FormularioLogin";

export const metadata: Metadata = {
  title: "Iniciar sesión",
};

export default function LoginPage() {
  return (
    <main className="acceso acceso--sobrio">
      <section className="acceso__panel">
        <div className="acceso__caja">
          <p className="t-micro">NutriSmart</p>
          <h1 className="t-h1">Iniciar sesión</h1>
          <p className="t-cuerpo">
            Entra con la cuenta que registraste. Si tu alta como nutriólogo está
            pendiente, podrás acceder cuando sea aprobada.
          </p>
          <Suspense
            fallback={
              <div
                className="acceso__formulario"
                aria-busy="true"
                aria-label="Cargando formulario"
              >
                <Esqueleto forma="fila" />
                <Esqueleto forma="fila" />
                <Esqueleto forma="fila" alto="44px" />
              </div>
            }
          >
            <FormularioLogin />
          </Suspense>
        </div>
      </section>
    </main>
  );
}
