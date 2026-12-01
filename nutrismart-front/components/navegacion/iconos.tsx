import type { ReactNode } from "react";

export type NombreIconoNav =
  | "inicio"
  | "pacientes"
  | "menus"
  | "comidas"
  | "catalogo"
  | "alimentos"
  | "chat"
  | "propuestas"
  | "memoria"
  | "exportar"
  | "importar"
  | "configuracion"
  | "perfil"
  | "solicitudes"
  | "cambios"
  | "nutriologo"
  | "datos"
  | "seguridad"
  | "privacidad"
  | "menu"
  | "cerrar"
  | "contraer"
  | "expandir";

const TRAZOS: Record<NombreIconoNav, ReactNode> = {
  inicio: (
    <>
      <path d="M4 11.5 12 4l8 7.5" />
      <path d="M6 10v9.5h12V10" />
      <path d="M10 19.5v-5h4v5" />
    </>
  ),
  pacientes: (
    <>
      <circle cx="9" cy="8" r="3.2" />
      <path d="M3.5 19.5a5.5 5.5 0 0 1 11 0" />
      <path d="M15.5 5.4a3.2 3.2 0 0 1 0 5.2" />
      <path d="M17 14.4a5.5 5.5 0 0 1 3.5 5.1" />
    </>
  ),
  menus: (
    <>
      <rect x="5" y="5" width="14" height="16" rx="2" />
      <path d="M9 3.5h6v3H9z" />
      <path d="M8.5 11h7" />
      <path d="M8.5 15h7" />
      <path d="M8.5 18.5h4" />
    </>
  ),
  comidas: (
    <>
      <path d="M4 11.5h16a8 8 0 0 1-16 0Z" />
      <path d="M9 7c0-1.2 1-1.6 1-2.8" />
      <path d="M12 7c0-1.2 1-1.6 1-2.8" />
      <path d="M15 7c0-1.2 1-1.6 1-2.8" />
    </>
  ),
  catalogo: (
    <>
      <path d="M5 4.5A1.5 1.5 0 0 1 6.5 3H19v18H6.5A1.5 1.5 0 0 1 5 19.5Z" />
      <path d="M5 17.5A1.5 1.5 0 0 1 6.5 16H19" />
    </>
  ),
  alimentos: (
    <>
      <path d="M5 19c0-8 5-13 14-14 0 9-5 14-13 14" />
      <path d="M5 19c2.8-3.8 5.7-5.9 9-7" />
    </>
  ),
  chat: (
    <>
      <path d="M4 5.5A1.5 1.5 0 0 1 5.5 4h13A1.5 1.5 0 0 1 20 5.5v9A1.5 1.5 0 0 1 18.5 16H9l-5 4Z" />
      <path d="M8 9h8" />
      <path d="M8 12h5" />
    </>
  ),
  propuestas: (
    <>
      <path d="M9 18h6" />
      <path d="M10 21h4" />
      <path d="M12 3a6 6 0 0 0-3.5 10.8c.6.5 1 1.2 1 2V16h5v-.2c0-.8.4-1.5 1-2A6 6 0 0 0 12 3Z" />
    </>
  ),
  memoria: (
    <>
      <rect x="3.5" y="4" width="17" height="4" rx="1" />
      <path d="M5.5 8v11a1 1 0 0 0 1 1h11a1 1 0 0 0 1-1V8" />
      <path d="M10 12h4" />
    </>
  ),
  exportar: (
    <>
      <path d="M12 3.5v10" />
      <path d="m8.5 10 3.5 3.5 3.5-3.5" />
      <path d="M5 17v2.5h14V17" />
    </>
  ),
  importar: (
    <>
      <path d="M12 14V4" />
      <path d="m8.5 7.5 3.5-3.5 3.5 3.5" />
      <path d="M5 17v2.5h14V17" />
    </>
  ),
  configuracion: (
    <>
      <circle cx="12" cy="12" r="3" />
      <path d="M12 3v2.2M12 18.8V21M3 12h2.2M18.8 12H21" />
      <path d="m5.6 5.6 1.6 1.6M16.8 16.8l1.6 1.6M18.4 5.6l-1.6 1.6M7.2 16.8l-1.6 1.6" />
    </>
  ),
  perfil: (
    <>
      <circle cx="12" cy="8" r="3.5" />
      <path d="M5 20a7 7 0 0 1 14 0" />
    </>
  ),
  solicitudes: (
    <>
      <path d="M4 13 6 5h12l2 8v6H4Z" />
      <path d="M4 13h4l1 3h6l1-3h4" />
    </>
  ),
  cambios: (
    <>
      <path d="M4 8h13" />
      <path d="m14 5 3 3-3 3" />
      <path d="M20 16H7" />
      <path d="m10 13-3 3 3 3" />
    </>
  ),
  nutriologo: (
    <>
      <path d="M12 20s-7-4.3-7-9a4 4 0 0 1 7-2.6A4 4 0 0 1 19 11c0 4.7-7 9-7 9Z" />
      <path d="M8 11h2l1 2 1.5-3 1 2H16" />
    </>
  ),
  datos: (
    <>
      <rect x="3" y="5" width="18" height="14" rx="2" />
      <circle cx="8.5" cy="11" r="2" />
      <path d="M5.5 16a3 3 0 0 1 6 0" />
      <path d="M14 10h4" />
      <path d="M14 13.5h4" />
    </>
  ),
  seguridad: (
    <>
      <rect x="5" y="10" width="14" height="10" rx="2" />
      <path d="M8 10V7a4 4 0 0 1 8 0v3" />
    </>
  ),
  privacidad: (
    <>
      <path d="M12 3 5 6v5c0 4.5 3 7.5 7 9 4-1.5 7-4.5 7-9V6Z" />
      <path d="m9 12 2 2 4-4" />
    </>
  ),
  menu: (
    <>
      <path d="M4 7h16" />
      <path d="M4 12h16" />
      <path d="M4 17h16" />
    </>
  ),
  cerrar: (
    <>
      <path d="m6 6 12 12" />
      <path d="m18 6-12 12" />
    </>
  ),
  contraer: <path d="m14 6-6 6 6 6" />,
  expandir: <path d="m10 6 6 6-6 6" />,
};

type Props = {
  nombre: NombreIconoNav;
  tamano?: number;
  className?: string;
};

export function IconoNav({ nombre, tamano = 20, className }: Props) {
  return (
    <svg
      width={tamano}
      height={tamano}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.7}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
      className={className}
    >
      {TRAZOS[nombre]}
    </svg>
  );
}
