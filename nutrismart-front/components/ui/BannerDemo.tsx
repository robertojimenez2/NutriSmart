import { connection } from "next/server";

export async function BannerDemo() {
  await connection();
  if (process.env.DEMO_BANNER !== "1") {
    return null;
  }

  return (
    <div
      className="border-b border-[var(--advertencia-borde)] bg-[var(--advertencia-fondo)] px-4 py-2 text-center text-sm text-[var(--advertencia-texto)]"
      role="note"
      aria-label="Aviso de demostración"
    >
      Demostración académica con datos ficticios. No ingreses datos reales de
      pacientes.
    </div>
  );
}
