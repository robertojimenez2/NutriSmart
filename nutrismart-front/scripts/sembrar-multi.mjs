#!/usr/bin/env node

const API = (process.env.API_URL ?? "http://localhost:8000").replace(/\/+$/, "");
const adminCorreo = process.env.ADMIN_EMAIL;
const adminContrasena = process.env.ADMIN_PASSWORD;
const totalNutriologos = Number.parseInt(process.env.NUTRIOLOGOS ?? "3", 10);
const pacientesPorNutriologo = Number.parseInt(
  process.env.PACIENTES_POR_NUTRIOLOGO ?? "5",
  10,
);
const runId = (process.env.RUN_ID ?? String(Date.now()))
  .replace(/[^a-zA-Z0-9]/g, "")
  .slice(0, 12);
const dominio = process.env.DEMO_DOMINIO ?? "demo.nutrismart.mx";
const contrasenaNutriologo =
  process.env.DEMO_NUTRIOLOGO_PASSWORD ?? "DemoNutri2026";
const contrasenaPaciente =
  process.env.DEMO_PACIENTE_PASSWORD ?? "DemoPaciente2026";

const nombres = [
  "María Fernanda",
  "Luis Alberto",
  "Ana Sofía",
  "Carlos",
  "María Guadalupe",
  "Jorge",
  "Daniela",
  "Ricardo",
  "Paola",
  "Andrés",
];
const apellidos = [
  "Ruiz Salazar",
  "Hernández Vega",
  "López Ramírez",
  "Sánchez Ortiz",
  "García Mendoza",
  "Torres Aguilar",
  "Ramírez Castro",
  "Flores Navarro",
  "Vázquez Ríos",
  "Mendoza Silva",
];
const nombresPacientes = [
  "Ana",
  "Carlos",
  "María Guadalupe",
  "Luis",
  "Sofía",
  "Diego",
  "Valeria",
  "Javier",
  "Paola",
  "Emilio",
];
const apellidosPacientes = [
  "López Ramírez",
  "Hernández Vega",
  "Sánchez Ortiz",
  "Martínez Ruiz",
  "García Flores",
  "Pérez Castro",
  "Ramírez Silva",
  "Torres Mendoza",
  "Flores Navarro",
  "Vázquez Ríos",
];

function dosDigitos(valor) {
  return String(valor).padStart(2, "0");
}

function correoNutriologo(indice) {
  return `nutriologo.${dosDigitos(indice)}.${runId}@${dominio}`;
}

function correoPaciente(indiceNutriologo, indicePaciente) {
  return `paciente.${dosDigitos(indiceNutriologo)}.${dosDigitos(indicePaciente)}.${runId}@${dominio}`;
}

function fechaHace(dias) {
  return new Date(Date.now() - dias * 24 * 60 * 60 * 1000)
    .toISOString()
    .slice(0, 10);
}

function datosPaciente(indiceNutriologo, indicePaciente) {
  const base = indiceNutriologo * 17 + indicePaciente;
  const sexo = base % 2 === 0 ? "femenino" : "masculino";
  const anio = 1975 + (base % 25);
  const mes = String((base % 12) + 1).padStart(2, "0");
  const dia = String((base % 27) + 1).padStart(2, "0");
  return {
    correo: correoPaciente(indiceNutriologo, indicePaciente),
    nombre: nombresPacientes[base % nombresPacientes.length],
    apellidos: apellidosPacientes[base % apellidosPacientes.length],
    fecha_nacimiento: `${anio}-${mes}-${dia}`,
    sexo,
    telefono: `55${String(10000000 + base * 7919).slice(-8)}`,
  };
}

function antropometriaDemo(indiceNutriologo, indicePaciente) {
  const base = indiceNutriologo * 17 + indicePaciente;
  const peso = 60 + (base % 25);
  const talla = 155 + (base % 20);
  const cintura = 72 + (base % 24);
  const grasa = 22 + (base % 16);
  return [
    {
      fecha: fechaHace(90),
      peso_kg: peso + 1.4,
      talla_cm: talla,
      cintura_cm: cintura + 2,
      grasa_pct: grasa + 1.1,
    },
    {
      fecha: fechaHace(45),
      peso_kg: peso + 0.6,
      talla_cm: talla,
      cintura_cm: cintura + 1,
      grasa_pct: grasa + 0.5,
    },
    {
      fecha: fechaHace(7),
      peso_kg: peso,
      talla_cm: talla,
      cintura_cm: cintura,
      grasa_pct: grasa,
    },
  ];
}

function laboratoriosDemo(indiceNutriologo, indicePaciente) {
  const base = indiceNutriologo * 17 + indicePaciente;
  return [
    {
      fecha: fechaHace(60),
      notas: "Estudio de demostración con datos ficticios.",
      resultados: {
        glucosa_serica: 88 + (base % 18),
        colesterol_total: 165 + (base % 35),
        colesterol_ldl: 95 + (base % 28),
        colesterol_hdl: 45 + (base % 18),
        trigliceridos: 120 + (base % 45),
        hemoglobina: 13.2 + (base % 2),
        creatinina_serica: 0.75 + (base % 3) / 10,
        sodio_serico: 137 + (base % 5),
        potasio_serico: 3.9 + (base % 5) / 10,
      },
    },
    {
      fecha: fechaHace(7),
      notas: "Segundo estudio de demostración con datos ficticios.",
      resultados: {
        glucosa_serica: 86 + (base % 16),
        colesterol_total: 160 + (base % 32),
        colesterol_ldl: 92 + (base % 25),
        colesterol_hdl: 47 + (base % 17),
        trigliceridos: 115 + (base % 40),
        hemoglobina: 13.4 + (base % 2),
        creatinina_serica: 0.73 + (base % 3) / 10,
        sodio_serico: 138 + (base % 5),
        potasio_serico: 4 + (base % 5) / 10,
      },
    },
  ];
}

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
        ? JSON.stringify(datos.detail)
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
  try {
    return await pedir("/api/v1/auth/login", {
      method: "POST",
      body: { correo, contrasena },
    });
  } catch (error) {
    if (error.status === 429) {
      throw new Error(
        "Límite de login por IP alcanzado. Sube AUTH_LOGIN_IP_MAX_ATTEMPTS en el backend, redeploy, ejecuta el seed y restaura el valor.",
      );
    }
    throw error;
  }
}

async function buscarNutriologo(tokenAdmin, correo) {
  const pagina = await pedir(
    `/api/v1/admin/nutriologos?page=1&size=100&busqueda=${encodeURIComponent(correo)}`,
    { token: tokenAdmin },
  );
  const encontrado = pagina.items.find(
    (item) => item.correo.toLowerCase() === correo.toLowerCase(),
  );
  if (encontrado) return encontrado;

  const pendientes = await pedir("/api/v1/admin/solicitudes?page=1&size=100", {
    token: tokenAdmin,
  });
  return (
    pendientes.items.find(
      (item) => item.correo.toLowerCase() === correo.toLowerCase(),
    ) ?? null
  );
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
    const pagina = await pedir("/api/v1/invitaciones?page=1&size=100", {
      token,
    });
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
    return pedir("/api/v1/invitaciones", {
      method: "POST",
      token,
      body: { correo },
    });
  }
}

async function buscarPaciente(token, correo) {
  const pagina = await pedir("/api/v1/pacientes?page=1&size=100", { token });
  return (
    pagina.items.find(
      (item) => item.correo.toLowerCase() === correo.toLowerCase(),
    ) ?? null
  );
}

async function registrarYConsentir(tokenNutriologo, paciente) {
  const invitacion = await crearInvitacion(tokenNutriologo, paciente.correo);
  try {
    await pedir("/api/v1/auth/registro/paciente", {
      method: "POST",
      body: {
        token: invitacion.token,
        contrasena: contrasenaPaciente,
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
        `Ya existe la cuenta ${paciente.correo} pero no tiene vínculo activo. Usa otro RUN_ID.`,
      );
    }
    throw error;
  }

  const sesion = await iniciarSesion(paciente.correo, contrasenaPaciente);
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

async function sembrarAntropometria(token, pacienteId, registros) {
  const pagina = await pedir(
    `/api/v1/pacientes/${pacienteId}/antropometria?page=1&size=100`,
    { token },
  );
  if (pagina.total > 0) return 0;

  for (const registro of registros) {
    await pedir(`/api/v1/pacientes/${pacienteId}/antropometria`, {
      method: "POST",
      token,
      body: registro,
    });
  }
  return registros.length;
}

async function sembrarLaboratorios(token, pacienteId, estudios, analitos) {
  const pagina = await pedir(
    `/api/v1/pacientes/${pacienteId}/laboratorios?page=1&size=100`,
    { token },
  );
  if (pagina.total > 0) return 0;

  let creados = 0;
  for (const estudio of estudios) {
    const resultados = Object.entries(estudio.resultados)
      .map(([clave, valor]) => {
        const analito = analitos.get(clave);
        return analito
          ? { analito_id: analito.id, valor, unidad: analito.unidad }
          : null;
      })
      .filter(Boolean);

    if (resultados.length === 0) continue;
    await pedir(`/api/v1/pacientes/${pacienteId}/laboratorios`, {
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

function validarCantidades() {
  if (!Number.isInteger(totalNutriologos) || totalNutriologos < 1 || totalNutriologos > 20) {
    throw new Error("NUTRIOLOGOS debe ser un entero entre 1 y 20");
  }
  if (
    !Number.isInteger(pacientesPorNutriologo) ||
    pacientesPorNutriologo < 1 ||
    pacientesPorNutriologo > 50
  ) {
    throw new Error("PACIENTES_POR_NUTRIOLOGO debe ser un entero entre 1 y 50");
  }
}

async function main() {
  validarCantidades();
  if (!adminCorreo || !adminContrasena) {
    throw new Error("Define ADMIN_EMAIL y ADMIN_PASSWORD del administrador.");
  }

  const totalPacientes = totalNutriologos * pacientesPorNutriologo;
  const loginsEsperados = 1 + totalNutriologos + totalPacientes;
  console.log(`API: ${API}`);
  console.log(
    `Generando ${totalNutriologos} nutriólogos y ${totalPacientes} pacientes (${loginsEsperados} inicios de sesión).`,
  );

  const admin = await iniciarSesion(adminCorreo, adminContrasena);
  const catalogo = await pedir("/api/v1/analitos?page=1&size=100", {
    token: admin.access_token,
  });
  if (catalogo.items.length === 0) {
    throw new Error(
      "El catálogo de analitos está vacío. Ejecuta `uv run python -m nutrismart_back.scripts.seed_analitos` antes de sembrar.",
    );
  }
  const analitos = new Map(catalogo.items.map((item) => [item.clave, item]));
  const creados = [];

  for (let i = 1; i <= totalNutriologos; i += 1) {
    const correo = correoNutriologo(i);
    const datos = {
      correo,
      contrasena: contrasenaNutriologo,
      nombre: nombres[(i - 1) % nombres.length],
      apellidos: apellidos[(i - 1) % apellidos.length],
      cedula_profesional: `9${runId.slice(-6)}${dosDigitos(i)}`,
      telefono: `55${String(20000000 + i * 7919).slice(-8)}`,
    };

    try {
      await pedir("/api/v1/auth/registro/nutriologo", {
        method: "POST",
        body: datos,
      });
    } catch (error) {
      if (error.status !== 409) throw error;
    }

    let cuenta = await buscarNutriologo(admin.access_token, correo);
    if (!cuenta) {
      throw new Error(
        `No se encontró la cuenta ${correo} después del registro. Revisa la base o el correo.`,
      );
    }

    if (cuenta.estado === "pendiente") {
      await pedir(`/api/v1/admin/nutriologos/${cuenta.id}/aprobar`, {
        method: "POST",
        token: admin.access_token,
      });
      cuenta = await buscarNutriologo(admin.access_token, correo);
    }
    if (cuenta?.estado !== "activo") {
      throw new Error(
        `La cuenta ${correo} está en estado "${cuenta?.estado}"; reactívala antes de sembrar.`,
      );
    }

    const sesion = await iniciarSesion(correo, contrasenaNutriologo);
    let pacientesCreados = 0;
    for (let j = 1; j <= pacientesPorNutriologo; j += 1) {
      const paciente = datosPaciente(i, j);
      let existente = await buscarPaciente(sesion.access_token, paciente.correo);

      if (!existente) {
        await registrarYConsentir(sesion.access_token, paciente);
        existente = await buscarPaciente(sesion.access_token, paciente.correo);
        if (!existente) {
          throw new Error(
            `El paciente ${paciente.correo} se registró pero no aparece vinculado.`,
          );
        }
      }

      await sembrarAntropometria(
        sesion.access_token,
        existente.id,
        antropometriaDemo(i, j),
      );
      await sembrarLaboratorios(
        sesion.access_token,
        existente.id,
        laboratoriosDemo(i, j),
        analitos,
      );
      pacientesCreados += 1;
      creados.push({ tipo: "paciente", correo: paciente.correo });
    }

    creados.push({ tipo: "nutriologo", correo });
    console.log(`Nutriólogo ${i}/${totalNutriologos}: ${correo} (${pacientesCreados} pacientes)`);
  }

  console.log("\nDatos de acceso de demostración:");
  console.log(`  Administrador: ${adminCorreo} (la contraseña no se imprime)`);
  console.log(`  Nutriólogos: ${contrasenaNutriologo}`);
  console.log(`  Pacientes: ${contrasenaPaciente}`);
  console.log("\nCuentas creadas:");
  for (const cuenta of creados) {
    console.log(`  ${cuenta.tipo.padEnd(10)} ${cuenta.correo}`);
  }
}

main().catch((error) => {
  console.error(`\n${error.message}\n`);
  process.exitCode = 1;
});
