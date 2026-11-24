#!/usr/bin/env node
// Crea menús de prueba con alimentos de USDA, BAM y SMAE y los calcula.
// Requiere un nutriólogo activo; por defecto usa las credenciales del demo.
// Ejecuta antes: npm run sembrar:demo
//
// Variables opcionales:
//   API_URL, DEMO_NUTRIOLOGO_EMAIL, DEMO_NUTRIOLOGO_PASSWORD

const API = (process.env.API_URL ?? "http://localhost:8000").replace(/\/+$/, "");
const correo =
  process.env.DEMO_NUTRIOLOGO_EMAIL ?? "maria.ruiz@nutrismart.mx";
const contrasena =
  process.env.DEMO_NUTRIOLOGO_PASSWORD ?? "DemoNutri2026";

const menus = [
  {
    nombre: "Menú de prueba USDA",
    fuente: "usda",
    descripcion:
      "Menú generado para verificar el catálogo USDA y el cálculo de menús.",
    ingredientes: [
      {
        q: "Bananas, ripe",
        incluye: "Bananas, ripe and slightly ripe",
        peso_g: 118,
      },
      {
        q: "Beans, black, mature seeds, cooked",
        incluye: "Beans, black, mature seeds, cooked",
        peso_g: 130,
      },
      {
        q: "Apples, raw, with skin",
        incluye: "Apples, raw, with skin",
        peso_g: 100,
      },
    ],
  },
  {
    nombre: "Menú de prueba BAM",
    fuente: "bam",
    descripcion:
      "Menú generado para verificar el catálogo BAM y el cálculo de menús.",
    ingredientes: [
      { q: "ARROZ PROMEDIO", incluye: "ARROZ PROMEDIO", peso_g: 150 },
      { q: "FRIJOL NEGRO", incluye: "FRIJOL NEGRO", peso_g: 120 },
      { q: "PLATANO TABASCO", incluye: "PLATANO TABASCO", peso_g: 100 },
    ],
  },
  {
    nombre: "Menú de prueba SMAE",
    fuente: "smae",
    descripcion:
      "Menú generado con la muestra curada del SMAE para verificar el catálogo y el cálculo.",
    ingredientes: [
      {
        q: "Papa cocida sin cáscara",
        incluye: "Papa cocida sin cáscara",
        peso_g: 68,
      },
      {
        q: "Activia natural sólido",
        incluye: "Activia natural sólido",
        peso_g: 250,
      },
      { q: "Agua de coco", incluye: "Agua de coco", peso_g: 360 },
    ],
  },
  {
    nombre: "Menú de prueba SMAE snack",
    fuente: "smae",
    descripcion:
      "Merienda de prueba con alimentos SMAE para verificar porciones y nutrientes.",
    ingredientes: [
      {
        q: "Galletas Danesas",
        incluye: "Galletas Danesas",
        peso_g: 30,
      },
      { q: "Kibis", incluye: "Kibis", peso_g: 49 },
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
        ? JSON.stringify(datos.detail)
        : texto;
    throw new Error(`${method} ${ruta} respondió ${respuesta.status}: ${detalle}`);
  }
  return datos;
}

async function iniciarSesion() {
  return pedir("/api/v1/auth/login", {
    method: "POST",
    body: { correo, contrasena },
  });
}

async function buscarAlimento(token, fuente, busqueda) {
  const parametros = new URLSearchParams({
    q: busqueda.q,
    fuente,
    size: "10",
    alcance: "global",
  });
  const pagina = await pedir(`/api/v1/alimentos?${parametros}`, { token });
  const alimento =
    pagina.items.find((item) =>
      item.nombre.toLowerCase().includes(busqueda.incluye.toLowerCase()),
    ) ?? null;
  if (!alimento) {
    const nombres = pagina.items.map((item) => item.nombre).join(" | ");
    throw new Error(
      `No se encontró "${busqueda.incluye}" en ${fuente}. Resultados: ${nombres || "(vacíos)"}`,
    );
  }
  return alimento;
}

function estructuraDe(ingredientes) {
  return {
    dias: [
      {
        dia: 1,
        comidas: [
          {
            nombre: "Comida 1",
            platillos: [
              {
                nombre: "Platillo de prueba",
                ingredientes: ingredientes.map(({ alimento, peso_g }) => ({
                  alimento_id: alimento.id,
                  nombre: alimento.nombre,
                  peso_g,
                })),
              },
            ],
          },
        ],
      },
    ],
  };
}

async function main() {
  const sesion = await iniciarSesion();
  const token = sesion.access_token;
  const existentes = await pedir("/api/v1/menus?page=1&size=100", { token });
  const porNombre = new Map(existentes.items.map((menu) => [menu.nombre, menu]));

  for (const spec of menus) {
    const ingredientes = [];
    for (const busqueda of spec.ingredientes) {
      const alimento = await buscarAlimento(token, spec.fuente, busqueda);
      ingredientes.push({ alimento, peso_g: busqueda.peso_g });
    }

    let menu = porNombre.get(spec.nombre) ?? null;
    if (menu) {
      console.log(`Menú ya existente: ${spec.nombre} (${menu.id})`);
    } else {
      menu = await pedir("/api/v1/menus", {
        method: "POST",
        token,
        body: {
          nombre: spec.nombre,
          descripcion: spec.descripcion,
          tipo: "diario",
          estructura: estructuraDe(ingredientes),
        },
      });
      console.log(`Menú creado: ${spec.nombre} (${menu.id})`);
    }

    const calculado = await pedir(`/api/v1/menus/${menu.id}/calcular`, {
      method: "POST",
      token,
    });
    const totales = calculado.totales ?? {};
    const nutrimentos = totales.nutrimentos ?? {};
    console.log(
      `  kcal=${nutrimentos.energia_kcal ?? "sin dato"} proteína=${
        nutrimentos.proteina_g ?? "sin dato"
      } g`,
    );
    if (totales.incompletos?.length) {
      console.log(`  nutrientes incompletos: ${totales.incompletos.join(", ")}`);
    }
    for (const advertencia of totales.advertencias ?? []) {
      console.log(`  advertencia: ${advertencia}`);
    }
  }
}

main().catch((error) => {
  console.error(error instanceof Error ? error.message : error);
  process.exitCode = 1;
});
