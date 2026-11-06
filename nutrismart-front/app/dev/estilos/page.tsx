import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { ProveedorToasts } from "@/components/ui";
import { GaleriaEstilos } from "./GaleriaEstilos";

export const metadata: Metadata = {
  title: "Sistema de estilos",
  robots: {
    index: false,
    follow: false,
  },
};

export default function PaginaEstilos() {
  if (process.env.NODE_ENV === "production") {
    notFound();
  }

  return (
    <ProveedorToasts>
      <GaleriaEstilos />
    </ProveedorToasts>
  );
}
