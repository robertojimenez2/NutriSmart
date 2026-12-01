import type { Metadata } from "next";
import Link from "next/link";

import { BotonTema } from "@/components/ui";

export const metadata: Metadata = {
  title: "NutriSmart, cálculo nutrimental y menús",
  description:
    "NutriSmart ayuda a nutriólogos a construir menús, revisar el cálculo nutrimental y dar seguimiento clínico con la información a la vista.",
};

export default function Landing() {
  return (
    <main className="portada">
      <header className="portada__cabecera">
        <p className="portada__marca">NutriSmart</p>
        <nav aria-label="Acceso" className="portada__acciones">
          <BotonTema />
          <Link
            className="boton boton--secundario boton--pequeno"
            href="/login"
          >
            Iniciar sesión
          </Link>
          <Link className="boton boton--pequeno" href="/registro/nutriologo">
            Solicitar cuenta
          </Link>
        </nav>
      </header>

      <section className="portada__hero" aria-labelledby="portada-titulo">
        <div className="portada__texto">
          <p className="t-micro">Para nutriólogos y sus pacientes</p>
          <h1 className="t-display" id="portada-titulo">
            El menú se calcula mientras lo construyes.
          </h1>
          <p className="t-cuerpo">
            Arma comidas con alimentos y porciones reales, revisa el total
            nutrimental sin perder de vista lo que falta y entrega al paciente
            una copia fija de su menú.
          </p>
          <div className="portada__llamadas">
            <Link className="boton" href="/registro/nutriologo">
              Solicitar cuenta de nutriólogo
            </Link>
            <Link className="boton boton--terciario" href="/login">
              Ya tengo cuenta
            </Link>
          </div>
          <p className="t-pequeno portada__nota">
            Los cálculos y propuestas son apoyo a la decisión. La
            responsabilidad clínica es del nutriólogo.
          </p>
        </div>

        <div
          className="portada__producto"
          aria-label="Ejemplo de panel nutrimental"
        >
          <div className="etiqueta etiqueta--incompleta">
            <div className="etiqueta__cabecera">
              <div>
                <p className="etiqueta__titulo">Menú del día</p>
                <p className="etiqueta__sub">Ejemplo ilustrativo</p>
              </div>
              <span className="insignia insignia--incompleto">Incompleto</span>
            </div>

            <div className="etiqueta__grupo">
              <p className="grupo-etiqueta">Macronutrientes</p>
              <div className="nutriente">
                <span className="nutriente__nombre">Energía</span>
                <span className="num">1,842 kcal</span>
              </div>
              <div className="nutriente">
                <span className="nutriente__nombre">Proteína</span>
                <span className="num">82 g</span>
              </div>
              <div className="nutriente">
                <span className="nutriente__nombre">Carbohidratos</span>
                <span className="num">214 g</span>
              </div>
              <div className="nutriente">
                <span className="nutriente__nombre">Lípidos</span>
                <span className="num">61 g</span>
              </div>
            </div>

            <div className="etiqueta__grupo">
              <p className="grupo-etiqueta">Minerales críticos</p>
              <div className="nutriente">
                <span className="nutriente__nombre">Sodio</span>
                <span className="num">1,240 mg</span>
              </div>
              <div className="nutriente">
                <span className="nutriente__nombre">Potasio</span>
                <span className="valor valor--faltante">
                  <span className="valor__numero">Sin dato</span>
                </span>
              </div>
            </div>

            <div className="etiqueta__pie">
              <p className="etiqueta__incompleto">
                Total incompleto: falta potasio en 2 alimentos.
              </p>
              <p className="etiqueta__fuente">
                Valores de ejemplo. No representan una prescripción ni una meta
                clínica.
              </p>
            </div>
          </div>
        </div>
      </section>

      <section className="portada__secciones" aria-label="Qué resuelve">
        <article>
          <h2 className="t-h3">Menús que se entienden</h2>
          <p className="t-pequeno">
            Días, comidas, platillos e ingredientes en una sola estructura. Lo
            que falta se marca; no se convierte en cero.
          </p>
        </article>
        <article>
          <h2 className="t-h3">Datos clínicos ordenados</h2>
          <p className="t-pequeno">
            Antropometría y estudios de laboratorio con sus unidades y su
            fuente, sin categorías que la API no haya calculado.
          </p>
        </article>
        <article>
          <h2 className="t-h3">El paciente conserva lo entregado</h2>
          <p className="t-pequeno">
            Cada asignación es una copia fija. Si el nutriólogo edita el menú
            original, el paciente sigue viendo lo que recibió.
          </p>
        </article>
      </section>

      <footer className="portada__pie">
        <p className="t-micro">
          NutriSmart. Proyecto en desarrollo; no sustituye la valoración
          clínica.
        </p>
      </footer>
    </main>
  );
}
