import type { Metadata, Viewport } from "next";
import { Suspense, type ReactNode } from "react";
import { Archivo, Atkinson_Hyperlegible } from "next/font/google";
import { BannerDemo, ProveedorToasts } from "@/components/ui";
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

export function generateMetadata(): Metadata {
  const demo = process.env.DEMO_BANNER === "1";
  return {
    title: {
      default: "NutriSmart",
      template: "%s, NutriSmart",
    },
    description:
      "Cálculo nutrimental y menús para nutriólogos, con seguimiento clínico y apoyo a la decisión.",
    robots: demo ? { index: false, follow: false, nocache: true } : undefined,
  };
}

export const viewport: Viewport = {
  colorScheme: "light dark",
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#e7ebf1" },
    { media: "(prefers-color-scheme: dark)", color: "#12161d" },
  ],
};

const scriptTema = `(function(){try{var t=localStorage.getItem("ns-tema");if(t!=="claro"&&t!=="oscuro"){t=window.matchMedia("(prefers-color-scheme: dark)").matches?"oscuro":"claro";}document.documentElement.dataset.tema=t;}catch(e){}})();`;

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html
      lang="es-MX"
      className={`${archivo.variable} ${atkinson.variable}`}
      suppressHydrationWarning
    >
      <head>
        <script dangerouslySetInnerHTML={{ __html: scriptTema }} />
      </head>
      <body>
        <Suspense fallback={null}>
          <BannerDemo />
        </Suspense>
        <ProveedorToasts>{children}</ProveedorToasts>
      </body>
    </html>
  );
}
