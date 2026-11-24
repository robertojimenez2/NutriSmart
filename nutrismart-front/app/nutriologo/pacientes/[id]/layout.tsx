import Link from "next/link";
import type { ReactNode } from "react";

export const instant = false;

export default async function PacienteLayout({
  children,
  params,
}: {
  children: ReactNode;
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const base = `/nutriologo/pacientes/${id}`;
  return (
    <div>
      <nav aria-label="Secciones del paciente">
        <Link href={base}>Resumen</Link> · <Link href={`${base}/datos`}>Datos</Link> ·{" "}
        <Link href={`${base}/laboratorios`}>Laboratorios</Link> ·{" "}
        <Link href={`${base}/menus`}>Menús</Link> · <Link href={`${base}/evolucion`}>Evolución</Link> ·{" "}
        <Link href={`${base}/restricciones`}>Restricciones</Link>
      </nav>
      {children}
    </div>
  );
}
