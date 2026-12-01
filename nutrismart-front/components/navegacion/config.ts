import type { NombreIconoNav } from "./iconos";

export type ZonaNav = "nutriologo" | "admin" | "paciente" | "perfil";

export type ItemNav = {
  href: string;
  etiqueta: string;
  icono: NombreIconoNav;
};

export type GrupoNav = {
  titulo: string;
  items: ItemNav[];
};

export const ETIQUETA_ZONA: Record<ZonaNav, string> = {
  nutriologo: "Menú del nutriólogo",
  admin: "Menú del administrador",
  paciente: "Menú del paciente",
  perfil: "Menú de perfil",
};

export const GRUPOS_NAV: Record<ZonaNav, GrupoNav[]> = {
  nutriologo: [
    {
      titulo: "Consulta",
      items: [
        { href: "/nutriologo/inicio", etiqueta: "Inicio", icono: "inicio" },
        { href: "/nutriologo/pacientes", etiqueta: "Pacientes", icono: "pacientes" },
        { href: "/nutriologo/menus", etiqueta: "Menús", icono: "menus" },
        { href: "/nutriologo/comidas", etiqueta: "Comidas", icono: "comidas" },
      ],
    },
    {
      titulo: "Alimentos",
      items: [
        { href: "/nutriologo/alimentos/catalogo", etiqueta: "Catálogo", icono: "catalogo" },
        { href: "/nutriologo/alimentos/mis-alimentos", etiqueta: "Mis alimentos", icono: "alimentos" },
      ],
    },
    {
      titulo: "Asistente",
      items: [
        { href: "/nutriologo/asistente/chat", etiqueta: "Chat", icono: "chat" },
        { href: "/nutriologo/asistente/propuestas", etiqueta: "Propuestas", icono: "propuestas" },
        { href: "/nutriologo/asistente/memoria", etiqueta: "Memoria", icono: "memoria" },
      ],
    },
    {
      titulo: "Archivos",
      items: [
        { href: "/nutriologo/archivos/exportar", etiqueta: "Exportar", icono: "exportar" },
        { href: "/nutriologo/archivos/importar", etiqueta: "Importar", icono: "importar" },
      ],
    },
    {
      titulo: "Cuenta",
      items: [
        { href: "/nutriologo/configuracion", etiqueta: "Configuración", icono: "configuracion" },
        { href: "/perfil/datos", etiqueta: "Perfil", icono: "perfil" },
      ],
    },
  ],
  admin: [
    {
      titulo: "Revisión",
      items: [
        { href: "/admin/solicitudes", etiqueta: "Solicitudes", icono: "solicitudes" },
        { href: "/admin/solicitudes-cambio", etiqueta: "Cambios de datos", icono: "cambios" },
      ],
    },
    {
      titulo: "Directorio",
      items: [
        { href: "/admin/nutriologos", etiqueta: "Nutriólogos", icono: "pacientes" },
        { href: "/admin/catalogo-global", etiqueta: "Catálogo global", icono: "catalogo" },
      ],
    },
    {
      titulo: "Cuenta",
      items: [{ href: "/perfil/datos", etiqueta: "Perfil", icono: "perfil" }],
    },
  ],
  paciente: [
    {
      titulo: "Mi seguimiento",
      items: [
        { href: "/paciente/inicio", etiqueta: "Inicio", icono: "inicio" },
        { href: "/paciente/mis-menus", etiqueta: "Mis menús", icono: "menus" },
        { href: "/paciente/mi-nutriologo", etiqueta: "Mi nutriólogo", icono: "nutriologo" },
      ],
    },
    {
      titulo: "Mi cuenta",
      items: [
        { href: "/paciente/mis-datos", etiqueta: "Mis datos", icono: "datos" },
      ],
    },
  ],
  perfil: [
    {
      titulo: "Perfil",
      items: [
        { href: "/perfil/datos", etiqueta: "Datos", icono: "datos" },
        { href: "/perfil/seguridad", etiqueta: "Seguridad", icono: "seguridad" },
        { href: "/perfil/privacidad", etiqueta: "Privacidad", icono: "privacidad" },
      ],
    },
  ],
};
