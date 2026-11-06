import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { Archivo, Atkinson_Hyperlegible } from "next/font/google";
import "./globals.css";

const archivo = Archivo({
  subsets: ["latin"],
  variable: "--font-archivo",
  display: "swap",
});

const atkinson = Atkinson_Hyperlegible({
  subsets: ["latin"],
  weight: ["400", "700"],
  variable: "--font-atkinson",
  display: "swap",
});

export const metadata: Metadata = {
  title: {
    default: "NutriSmart",
    template: "%s, NutriSmart",
  },
  description:
    "Cálculo nutrimental y menús para nutriólogos, con seguimiento clínico y apoyo a la decisión.",
};

export const viewport: Viewport = {
  colorScheme: "light",
  themeColor: "#f2f3ef",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html
      lang="es-MX"
      className={`${archivo.variable} ${atkinson.variable}`}
    >
      <body>{children}</body>
    </html>
  );
}
