const ID = String.raw`[A-Za-z0-9._~-]+`;

type Regla = {
  metodo: string;
  patron: RegExp;
};

const reglas: Regla[] = [
  { metodo: "GET", patron: /^\/api\/v1\/health$/ },

  { metodo: "POST", patron: /^\/api\/v1\/auth\/registro\/nutriologo$/ },
  { metodo: "POST", patron: /^\/api\/v1\/auth\/registro\/paciente$/ },
  { metodo: "POST", patron: /^\/api\/v1\/auth\/recuperar-contrasena$/ },
  { metodo: "POST", patron: /^\/api\/v1\/auth\/restablecer-contrasena$/ },
  { metodo: "GET", patron: /^\/api\/v1\/auth\/me$/ },
  { metodo: "PUT", patron: /^\/api\/v1\/auth\/me\/contrasena$/ },

  { metodo: "GET", patron: /^\/api\/v1\/admin\/nutriologos$/ },
  { metodo: "GET", patron: new RegExp(`^/api/v1/admin/nutriologos/${ID}$`) },
  { metodo: "PATCH", patron: new RegExp(`^/api/v1/admin/nutriologos/${ID}$`) },
  { metodo: "DELETE", patron: new RegExp(`^/api/v1/admin/nutriologos/${ID}$`) },
  {
    metodo: "POST",
    patron: new RegExp(
      `^/api/v1/admin/nutriologos/${ID}/(aprobar|rechazar|suspender|reactivar)$`,
    ),
  },
  { metodo: "GET", patron: /^\/api\/v1\/admin\/solicitudes$/ },
  { metodo: "GET", patron: /^\/api\/v1\/admin\/solicitudes-cambio$/ },
  {
    metodo: "GET",
    patron: new RegExp(`^/api/v1/admin/solicitudes-cambio/${ID}$`),
  },
  {
    metodo: "POST",
    patron: new RegExp(
      `^/api/v1/admin/solicitudes-cambio/${ID}/(aprobar|rechazar)$`,
    ),
  },

  { metodo: "GET", patron: /^\/api\/v1\/invitaciones$/ },
  { metodo: "POST", patron: /^\/api\/v1\/invitaciones$/ },
  {
    metodo: "GET",
    patron: new RegExp(`^/api/v1/invitaciones/validar/${ID}$`),
  },
  { metodo: "DELETE", patron: new RegExp(`^/api/v1/invitaciones/${ID}$`) },

  { metodo: "GET", patron: /^\/api\/v1\/nutriologo\/perfil$/ },
  { metodo: "PATCH", patron: /^\/api\/v1\/nutriologo\/perfil$/ },
  { metodo: "GET", patron: /^\/api\/v1\/nutriologo\/solicitudes-cambio$/ },
  { metodo: "POST", patron: /^\/api\/v1\/nutriologo\/solicitudes-cambio$/ },
  {
    metodo: "GET",
    patron: new RegExp(`^/api/v1/nutriologo/solicitudes-cambio/${ID}$`),
  },
  {
    metodo: "DELETE",
    patron: new RegExp(`^/api/v1/nutriologo/solicitudes-cambio/${ID}$`),
  },

  { metodo: "GET", patron: /^\/api\/v1\/pacientes$/ },
  { metodo: "GET", patron: /^\/api\/v1\/pacientes\/me$/ },
  { metodo: "PATCH", patron: /^\/api\/v1\/pacientes\/me$/ },
  { metodo: "GET", patron: /^\/api\/v1\/pacientes\/me\/vinculo$/ },
  {
    metodo: "POST",
    patron: /^\/api\/v1\/pacientes\/me\/vinculo\/aceptar$/,
  },
  {
    metodo: "POST",
    patron: /^\/api\/v1\/pacientes\/me\/vinculo\/revocar$/,
  },
  {
    metodo: "GET",
    patron: /^\/api\/v1\/pacientes\/me\/consentimientos\/aviso-vigente$/,
  },
  { metodo: "GET", patron: /^\/api\/v1\/pacientes\/me\/consentimientos$/ },
  {
    metodo: "POST",
    patron: new RegExp(
      `^/api/v1/pacientes/me/consentimientos/${ID}/revocar$`,
    ),
  },
  { metodo: "GET", patron: /^\/api\/v1\/pacientes\/me\/menus$/ },
  {
    metodo: "GET",
    patron: new RegExp(`^/api/v1/pacientes/me/menus/${ID}$`),
  },
  { metodo: "GET", patron: new RegExp(`^/api/v1/pacientes/${ID}$`) },
  { metodo: "PATCH", patron: new RegExp(`^/api/v1/pacientes/${ID}$`) },
  { metodo: "DELETE", patron: new RegExp(`^/api/v1/pacientes/${ID}$`) },
  { metodo: "GET", patron: new RegExp(`^/api/v1/pacientes/${ID}/menus$`) },
  {
    metodo: "GET",
    patron: new RegExp(`^/api/v1/pacientes/${ID}/antropometria$`),
  },
  {
    metodo: "POST",
    patron: new RegExp(`^/api/v1/pacientes/${ID}/antropometria$`),
  },
  {
    metodo: "PATCH",
    patron: new RegExp(`^/api/v1/pacientes/${ID}/antropometria/${ID}$`),
  },
  {
    metodo: "DELETE",
    patron: new RegExp(`^/api/v1/pacientes/${ID}/antropometria/${ID}$`),
  },
  {
    metodo: "GET",
    patron: new RegExp(`^/api/v1/pacientes/${ID}/laboratorios$`),
  },
  {
    metodo: "POST",
    patron: new RegExp(`^/api/v1/pacientes/${ID}/laboratorios$`),
  },
  {
    metodo: "GET",
    patron: new RegExp(`^/api/v1/pacientes/${ID}/laboratorios/${ID}$`),
  },
  {
    metodo: "PATCH",
    patron: new RegExp(`^/api/v1/pacientes/${ID}/laboratorios/${ID}$`),
  },
  {
    metodo: "DELETE",
    patron: new RegExp(`^/api/v1/pacientes/${ID}/laboratorios/${ID}$`),
  },

  { metodo: "GET", patron: /^\/api\/v1\/analitos$/ },

  { metodo: "GET", patron: /^\/api\/v1\/alimentos$/ },
  { metodo: "POST", patron: /^\/api\/v1\/alimentos$/ },
  { metodo: "GET", patron: /^\/api\/v1\/alimentos\/grupos$/ },
  { metodo: "GET", patron: new RegExp(`^/api/v1/alimentos/${ID}$`) },
  { metodo: "PATCH", patron: new RegExp(`^/api/v1/alimentos/${ID}$`) },
  { metodo: "DELETE", patron: new RegExp(`^/api/v1/alimentos/${ID}$`) },

  { metodo: "GET", patron: /^\/api\/v1\/menus$/ },
  { metodo: "POST", patron: /^\/api\/v1\/menus$/ },
  { metodo: "GET", patron: new RegExp(`^/api/v1/menus/${ID}$`) },
  { metodo: "PATCH", patron: new RegExp(`^/api/v1/menus/${ID}$`) },
  { metodo: "DELETE", patron: new RegExp(`^/api/v1/menus/${ID}$`) },
  { metodo: "POST", patron: new RegExp(`^/api/v1/menus/${ID}/comidas$`) },
  {
    metodo: "PUT",
    patron: new RegExp(`^/api/v1/menus/${ID}/comidas/${ID}$`),
  },
  {
    metodo: "DELETE",
    patron: new RegExp(`^/api/v1/menus/${ID}/comidas/${ID}$`),
  },
  { metodo: "POST", patron: new RegExp(`^/api/v1/menus/${ID}/calcular$`) },
  { metodo: "PATCH", patron: new RegExp(`^/api/v1/menus/${ID}/ajustes$`) },
  { metodo: "POST", patron: new RegExp(`^/api/v1/menus/${ID}/asignar$`) },

  { metodo: "POST", patron: /^\/api\/v1\/calculos\/preview$/ },
];

export function rutaBffPermitida(metodo: string, ruta: string): boolean {
  return reglas.some(
    (regla) => regla.metodo === metodo && regla.patron.test(ruta),
  );
}
