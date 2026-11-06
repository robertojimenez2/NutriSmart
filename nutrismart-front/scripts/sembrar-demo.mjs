#!/usr/bin/env node
// Datos de muestra para desarrollo. No usa datos reales.
// Crea un nutriólogo ficticio, lo aprueba con la cuenta admin y siembra
// pacientes, consentimientos, antropometría y laboratorios plausibles.
// Los pacientes requieren un aviso de privacidad configurado. En desarrollo
// debe ser el aviso FICTICIO marcado "SIN VALOR LEGAL"; nunca el de producción.

const API = (process.env.API_URL ?? "http://localhost:8000").replace(/\/+$/, "");

const adminCorreo = process.env.ADMIN_EMAIL;
const adminContrasena = process.env.ADMIN_PASSWORD;
const pacienteContrasena =
  process.env.DEMO_PACIENTE_PASSWORD ?? "DemoPaciente2026";

const demo = {
  correo: process.env.DEMO_NUTRIOLOGO_EMAIL ?? "maria.ruiz@nutrismart.mx",
  contrasena: process.env.DEMO_NUTRIOLOGO_PASSWORD ?? "DemoNutri2026",
  nombre: process.env.DEMO_NUTRIOLOGO_NOMBRE ?? "María Fernanda",
  apellidos: process.env.DEMO_NUTRIOLOGO_APELLIDOS ?? "Ruiz Salazar",
  cedula_profesional: process.env.DEMO_NUTRIOLOGO_CEDULA ?? "12345678",
  telefono: process.env.DEMO_NUTRIOLOGO_TELEFONO ?? "5512345678",
};

const pacientesDemo = [
  {
    correo: "ana.lopez@nutrismart.mx",
    nombre: "Ana Sofía",
    apellidos: "López Ramírez",
    fecha_nacimiento: "1990-04-18",
    sexo: "femenino",
    telefono: "5512340001",
    antropometria: [
      { fecha: "2026-08-06", peso_kg: 68.4, talla_cm: 162, cintura_cm: 78, grasa_pct: 30.1 },
      { fecha: "2026-09-03", peso_kg: 67.8, talla_cm: 162, cintura_cm: 76.5, grasa_pct: 29.4 },
      { fecha: "2026-10-01", peso_kg: 67.1, talla_cm: 162, cintura_cm: 75.2, grasa_pct: 28.8 },
    ],
    laboratorios: [
      {
        fecha: "2026-08-06",
        notas: "Estudio de seguimiento ficticio para desarrollo.",
        resultados: {
          glucosa_serica: 92,
          colesterol_total: 178,
          colesterol_ldl: 104,
          colesterol_hdl: 52,
          trigliceridos: 135,
          hemoglobina: 14.1,
        },
      },
      {
        fecha: "2026-10-01",
        notas: "Segundo estudio ficticio para desarrollo.",
        resultados: {
          glucosa_serica: 89,
          colesterol_total: 171,
          colesterol_ldl: 99,
          colesterol_hdl: 55,
          trigliceridos: 128,
          hemoglobina: 14.3,
        },
      },
    ],
  },
  {
    correo: "carlos.hernandez@nutrismart.mx",
    nombre: "Carlos",
    apellidos: "Hernández Vega",
    fecha_nacimiento: "1984-09-02",
    sexo: "masculino",
    telefono: "5512340002",
    antropometria: [
      { fecha: "2026-08-12", peso_kg: 84.2, talla_cm: 176, cintura_cm: 94, grasa_pct: 25.7 },
      { fecha: "2026-09-09", peso_kg: 83.1, talla_cm: 176, cintura_cm: 92, grasa_pct: 24.9 },
      { fecha: "2026-10-07", peso_kg: 82.4, talla_cm: 176, cintura_cm: 90.5, grasa_pct: 24.1 },
    ],
    laboratorios: [
      {
        fecha: "2026-08-12",
        notas: "Estudio de seguimiento ficticio para desarrollo.",
        resultados: {
          glucosa_serica: 101,
          colesterol_total: 196,
          colesterol_ldl: 121,
          colesterol_hdl: 45,
          trigliceridos: 158,
          creatinina_serica: 0.95,
          sodio_serico: 139,
          potasio_serico: 4.3,
        },
      },
      {
        fecha: "2026-10-07",
        notas: "Segundo estudio ficticio para desarrollo.",
        resultados: {
          glucosa_serica: 97,
          colesterol_total: 188,
          colesterol_ldl: 115,
          colesterol_hdl: 47,
          trigliceridos: 149,
          creatinina_serica: 0.91,
          sodio_serico: 140,
          potasio_serico: 4.1,
        },
      },
    ],
  },
  {
    correo: "guadalupe.sanchez@nutrismart.mx",
    nombre: "María Guadalupe",
    apellidos: "Sánchez Ortiz",
    fecha_nacimiento: "1976-01-25",
    sexo: "femenino",
    telefono: "5512340003",
    antropometria: [
      { fecha: "2026-08-20", peso_kg: 74.8, talla_cm: 158, cintura_cm: 86, grasa_pct: 35.2 },
      { fecha: "2026-09-17", peso_kg: 73.9, talla_cm: 158, cintura_cm: 84.5, grasa_pct: 34.4 },
      { fecha: "2026-10-15", peso_kg: 73.2, talla_cm: 158, cintura_cm: 83, grasa_pct: 33.7 },
    ],
    laboratorios: [
      {
        fecha: "2026-08-20",
        notas: "Estudio de seguimiento ficticio para desarrollo.",
        resultados: {
          glucosa_serica: 106,
          hba1c: 5.9,
          colesterol_total: 204,
          colesterol_ldl: 118,
          colesterol_hdl: 58,
          trigliceridos: 142,
          creatinina_serica: 0.78,
          sodio_serico: 138,
          potasio_serico: 4,
        },
      },
      {
        fecha: "2026-10-15",
        notas: "Segundo estudio ficticio para desarrollo.",
        resultados: {
          glucosa_serica: 99,
          hba1c: 5.7,
          colesterol_total: 193,
          colesterol_ldl: 111,
          colesterol_hdl: 60,
          trigliceridos: 131,
          creatinina_serica: 0.76,
          sodio_serico: 139,
          potasio_serico: 4.2,
        },
      },
    ],
  },
];

async function pedir(ruta, { method = "GET", token, body } = {}) {
  const headers = { Accept: "application/json" };
  if (body) headers["Content-Type"] = "application/json";
  if (token) headers.Authorization = `Bearer ${token}`;

  const respuesta = await fetch(`${API}${ruta}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });

  const texto = await respuesta.text();
  let datos = null;
  if (texto) {
    try {
      datos = JSON.parse(texto);
    } catch {
      datos = texto;
    }
  }

  if (!respuesta.ok) {
    const detalle =
      datos && typeof datos === "object" && "detail" in datos
        ? datos.detail
        : texto;
    const error = new Error(
      `${method} ${ruta} respondió ${respuesta.status}: ${detalle}`,
    );
    error.status = respuesta.status;
    throw error;
  }
  return datos;
}

async function iniciarSesion(correo, contrasena) {
  return pedir("/api/v1/auth/login", {
    method: "POST",
    body: { correo, contrasena },
  });
}

async function buscarPaciente(token, correo) {
  const pagina = await pedir("/api/v1/pacientes?page=1&size=100", {
    token,
  });
  return (
    pagina.items.find(
      (item) => item.correo.toLowerCase() === correo.toLowerCase(),
    ) ?? null
  );
}

async function cancelarInvitacionesPendientes(token, correo) {
  const pagina = await pedir("/api/v1/invitaciones?page=1&size=100", { token });
  for (const invitacion of pagina.items) {
    if (
      invitacion.correo.toLowerCase() === correo.toLowerCase() &&
      invitacion.estado === "pendiente"
    ) {
      await pedir(`/api/v1/invitaciones/${invitacion.id}`, {
        method: "DELETE",
        token,
      });
    }
  }
}

async function crearInvitacion(token, correo) {
  try {
    return await pedir("/api/v1/invitaciones", {
      method: "POST",
      token,
      body: { correo },
    });
  } catch (error) {
    if (error.status !== 409) throw error;
    await cancelarInvitacionesPendientes(token, correo);
    return pedir("/api/v1/invitaciones", {
      method: "POST",
      token,
      body: { correo },
    });
  }
}

async function registrarYConsentir(tokenNutriologo, paciente) {
  const invitacion = await crearInvitacion(tokenNutriologo, paciente.correo);
  try {
    await pedir("/api/v1/auth/registro/paciente", {
      method: "POST",
      body: {
        token: invitacion.token,
        contrasena: pacienteContrasena,
        nombre: paciente.nombre,
        apellidos: paciente.apellidos,
        fecha_nacimiento: paciente.fecha_nacimiento,
        sexo: paciente.sexo,
        telefono: paciente.telefono,
      },
    });
  } catch (error) {
    if (error.status === 409) {
      throw new Error(
        `Ya existe la cuenta ${paciente.correo} pero no tiene vínculo activo. ` +
          "Borra esa cuenta de desarrollo o usa otro correo demo.",
      );
    }
    throw error;
  }

  const sesion = await iniciarSesion(paciente.correo, pacienteContrasena);
  const aviso = await pedir(
    "/api/v1/pacientes/me/consentimientos/aviso-vigente",
    { token: sesion.access_token },
  );
  await pedir("/api/v1/pacientes/me/vinculo/aceptar", {
    method: "POST",
    token: sesion.access_token,
    body: {
      aviso_version: aviso.version,
      acepto_aviso_privacidad: true,
      consiento_datos_sensibles: true,
    },
  });
}

async function sembrarAntropometria(token, paciente) {
  const pagina = await pedir(
    `/api/v1/pacientes/${paciente.id}/antropometria?page=1&size=100`,
    { token },
  );
  if (pagina.total > 0) return 0;

  for (const registro of paciente.antropometria) {
    await pedir(`/api/v1/pacientes/${paciente.id}/antropometria`, {
      method: "POST",
      token,
      body: registro,
    });
  }
  return paciente.antropometria.length;
}

async function sembrarLaboratorios(token, paciente, analitos) {
  const pagina = await pedir(
    `/api/v1/pacientes/${paciente.id}/laboratorios?page=1&size=100`,
    { token },
  );
  if (pagina.total > 0) return 0;

  let creados = 0;
  for (const estudio of paciente.laboratorios) {
    const resultados = Object.entries(estudio.resultados)
      .map(([clave, valor]) => {
        const analito = analitos.get(clave);
        return analito
          ? { analito_id: analito.id, valor, unidad: analito.unidad }
          : null;
      })
      .filter(Boolean);

    if (resultados.length === 0) continue;
    await pedir(`/api/v1/pacientes/${paciente.id}/laboratorios`, {
      method: "POST",
      token,
      body: {
        fecha: estudio.fecha,
        notas: estudio.notas,
        resultados,
      },
    });
    creados += 1;
  }
  return creados;
}

async function main() {
  if (!adminCorreo || !adminContrasena) {
    throw new Error(
      "Define ADMIN_EMAIL y ADMIN_PASSWORD. Si aún no existe el admin, ejecuta el bootstrap del backend.",
    );
  }

  console.log(`API: ${API}`);
  let admin;
  try {
    admin = await iniciarSesion(adminCorreo, adminContrasena);
  } catch (error) {
    if (error.status === 401) {
      throw new Error(
        [
          "No se pudo iniciar sesión como admin.",
          "Crea el primer administrador desde nutrismart-back:",
          "  BOOTSTRAP_ADMIN_EMAIL=... BOOTSTRAP_ADMIN_PASSWORD=... uv run python -m nutrismart_back.scripts.crear_admin_inicial",
          "Después vuelve a ejecutar npm run sembrar:demo.",
        ].join("\n"),
      );
    }
    throw error;
  }

  try {
    await pedir("/api/v1/auth/registro/nutriologo", {
      method: "POST",
      body: demo,
    });
    console.log(`Solicitud registrada para ${demo.correo}`);
  } catch (error) {
    if (error.status !== 202) {
      console.log(`El registro no se pudo crear: ${error.message}`);
    }
  }

  const existentes = await pedir(
    `/api/v1/admin/nutriologos?page=1&size=100&busqueda=${encodeURIComponent(
      demo.correo,
    )}`,
    { token: admin.access_token },
  );
  let cuenta = existentes.items.find(
    (item) => item.correo.toLowerCase() === demo.correo.toLowerCase(),
  );

  if (!cuenta) {
    const pendientes = await pedir(
      "/api/v1/admin/solicitudes?page=1&size=100",
      { token: admin.access_token },
    );
    cuenta = pendientes.items.find(
      (item) => item.correo.toLowerCase() === demo.correo.toLowerCase(),
    );
  }

  if (!cuenta) {
    throw new Error(
      `No se encontró la cuenta ${demo.correo} después del registro. Revisa la base o el correo.`,
    );
  }

  if (cuenta.estado === "pendiente") {
    await pedir(`/api/v1/admin/nutriologos/${cuenta.id}/aprobar`, {
      method: "POST",
      token: admin.access_token,
    });
    console.log(`Cuenta aprobada: ${cuenta.id}`);
  } else if (cuenta.estado !== "activo") {
    throw new Error(
      `La cuenta ${demo.correo} está en estado "${cuenta.estado}"; reactívala antes de sembrar.`,
    );
  }

  const sesion = await iniciarSesion(demo.correo, demo.contrasena);
  const usuario = await pedir("/api/v1/auth/me", {
    token: sesion.access_token,
  });

  const catalogo = await pedir("/api/v1/analitos?page=1&size=100", {
    token: sesion.access_token,
  });
  const analitos = new Map(catalogo.items.map((item) => [item.clave, item]));

  for (const demoPaciente of pacientesDemo) {
    let paciente = await buscarPaciente(
      sesion.access_token,
      demoPaciente.correo,
    );

    if (!paciente) {
      await registrarYConsentir(sesion.access_token, demoPaciente);
      paciente = await buscarPaciente(sesion.access_token, demoPaciente.correo);
      if (!paciente) {
        throw new Error(
          `El paciente ${demoPaciente.correo} se registró pero no aparece vinculado.`,
        );
      }
      console.log(`Paciente vinculado: ${demoPaciente.correo}`);
    } else {
      console.log(`Paciente ya vinculado: ${demoPaciente.correo}`);
    }

    const antropometrias = await sembrarAntropometria(
      sesion.access_token,
      { ...demoPaciente, id: paciente.id },
    );
    const laboratorios = await sembrarLaboratorios(
      sesion.access_token,
      { ...demoPaciente, id: paciente.id },
      analitos,
    );
    if (antropometrias || laboratorios) {
      console.log(
        `  Datos clínicos: ${antropometrias} antropometrías, ${laboratorios} estudios.`,
      );
    }
  }

  console.log(
    `Listo. Inicia sesión con ${demo.correo} / ${demo.contrasena} (rol ${usuario.rol}, estado ${usuario.estado}).`,
  );
  console.log(
    `Pacientes demo: ${pacientesDemo.map((p) => p.correo).join(", ")} / ${pacienteContrasena}`,
  );
}

main().catch((error) => {
  console.error(`\n${error.message}\n`);
  process.exitCode = 1;
});
