const API = (process.env.API_URL ?? "http://localhost:8000").replace(/\/+$/, "");
const adminCorreo = process.env.ADMIN_EMAIL;
const adminContrasena = process.env.ADMIN_PASSWORD;
const totalNutriologos = Number(process.env.NUTRIOLOGOS ?? 5);
const runId = process.env.RUN_ID ?? new Date().toISOString().replace(/\D/g, "").slice(0, 14);
const dominio = process.env.DEMO_DOMINIO ?? "demo.nutrismart.mx";
const contrasenaNutriologo =
  process.env.DEMO_NUTRIOLOGO_PASSWORD ?? "DemoNutri2026";

if (!adminCorreo || !adminContrasena) {
  throw new Error("Define ADMIN_EMAIL y ADMIN_PASSWORD del administrador.");
}
if (!Number.isInteger(totalNutriologos) || totalNutriologos < 1) {
  throw new Error("NUTRIOLOGOS debe ser un entero mayor o igual a 1.");
}

const alimentosDemo = [
  {
    clave: "avena-cocida",
    nombre: "Avena cocida",
    nombre_en: "Oatmeal, cooked",
    grupo_smae: "Cereales",
    energia_kcal: 71,
    proteina_g: 2.5,
    lipidos_g: 1.5,
    hidratos_carbono_g: 12,
    fibra_g: 1.7,
    sodio_mg: 4,
    potasio_mg: 70,
    fosforo_mg: 77,
    calcio_mg: 9,
    hierro_mg: 0.9,
    zinc_mg: 0.5,
  },
  {
    clave: "leche-descremada",
    nombre: "Leche descremada",
    nombre_en: "Milk, nonfat",
    grupo_smae: "Lácteos",
    energia_kcal: 34,
    proteina_g: 3.4,
    lipidos_g: 0.1,
    hidratos_carbono_g: 5,
    fibra_g: 0,
    sodio_mg: 42,
    potasio_mg: 156,
    fosforo_mg: 101,
    calcio_mg: 122,
    hierro_mg: 0,
    zinc_mg: 0.4,
  },
  {
    clave: "platano",
    nombre: "Plátano",
    nombre_en: "Banana, raw",
    grupo_smae: "Frutas",
    energia_kcal: 89,
    proteina_g: 1.1,
    lipidos_g: 0.3,
    hidratos_carbono_g: 22.8,
    fibra_g: 2.6,
    sodio_mg: 1,
    potasio_mg: 358,
    fosforo_mg: 22,
    calcio_mg: 5,
    hierro_mg: 0.3,
    zinc_mg: 0.2,
  },
  {
    clave: "huevo-cocido",
    nombre: "Huevo cocido",
    nombre_en: "Egg, hard-boiled",
    grupo_smae: "Proteína animal",
    energia_kcal: 155,
    proteina_g: 13,
    lipidos_g: 11,
    hidratos_carbono_g: 1.1,
    fibra_g: 0,
    sodio_mg: 124,
    potasio_mg: 126,
    fosforo_mg: 172,
    calcio_mg: 50,
    hierro_mg: 1.2,
    zinc_mg: 1.1,
  },
  {
    clave: "pollo-pechuga",
    nombre: "Pechuga de pollo cocida",
    nombre_en: "Chicken breast, cooked",
    grupo_smae: "Proteína animal",
    energia_kcal: 165,
    proteina_g: 31,
    lipidos_g: 3.6,
    hidratos_carbono_g: 0,
    fibra_g: 0,
    sodio_mg: 74,
    potasio_mg: 256,
    fosforo_mg: 228,
    calcio_mg: 15,
    hierro_mg: 1,
    zinc_mg: 1,
  },
  {
    clave: "arroz-cocido",
    nombre: "Arroz blanco cocido",
    nombre_en: "Rice, white, cooked",
    grupo_smae: "Cereales",
    energia_kcal: 130,
    proteina_g: 2.7,
    lipidos_g: 0.3,
    hidratos_carbono_g: 28,
    fibra_g: 0.4,
    sodio_mg: 1,
    potasio_mg: 35,
    fosforo_mg: 43,
    calcio_mg: 10,
    hierro_mg: 0.2,
    zinc_mg: 0.5,
  },
  {
    clave: "frijol-negro",
    nombre: "Frijol negro cocido",
    nombre_en: "Beans, black, cooked",
    grupo_smae: "Leguminosas",
    energia_kcal: 132,
    proteina_g: 8.9,
    lipidos_g: 0.5,
    hidratos_carbono_g: 23.7,
    fibra_g: 8.7,
    sodio_mg: 1,
    potasio_mg: 355,
    fosforo_mg: 140,
    calcio_mg: 27,
    hierro_mg: 2.1,
    zinc_mg: 1.1,
  },
  {
    clave: "lenteja-cocida",
    nombre: "Lentejas cocidas",
    nombre_en: "Lentils, cooked",
    grupo_smae: "Leguminosas",
    energia_kcal: 116,
    proteina_g: 9,
    lipidos_g: 0.4,
    hidratos_carbono_g: 20,
    fibra_g: 7.9,
    sodio_mg: 2,
    potasio_mg: 369,
    fosforo_mg: 180,
    calcio_mg: 19,
    hierro_mg: 3.3,
    zinc_mg: 1.3,
  },
  {
    clave: "tomate",
    nombre: "Tomate",
    nombre_en: "Tomato, raw",
    grupo_smae: "Verduras",
    energia_kcal: 18,
    proteina_g: 0.9,
    lipidos_g: 0.2,
    hidratos_carbono_g: 3.9,
    fibra_g: 1.2,
    sodio_mg: 5,
    potasio_mg: 237,
    fosforo_mg: 24,
    calcio_mg: 10,
    hierro_mg: 0.3,
    zinc_mg: 0.2,
  },
  {
    clave: "zanahoria",
    nombre: "Zanahoria",
    nombre_en: "Carrot, raw",
    grupo_smae: "Verduras",
    energia_kcal: 41,
    proteina_g: 0.9,
    lipidos_g: 0.2,
    hidratos_carbono_g: 9.6,
    fibra_g: 2.8,
    sodio_mg: 69,
    potasio_mg: 320,
    fosforo_mg: 35,
    calcio_mg: 33,
    hierro_mg: 0.3,
    zinc_mg: 0.2,
  },
  {
    clave: "aceite-oliva",
    nombre: "Aceite de oliva",
    nombre_en: "Olive oil",
    grupo_smae: "Grasas",
    energia_kcal: 884,
    proteina_g: 0,
    lipidos_g: 100,
    hidratos_carbono_g: 0,
    fibra_g: 0,
    sodio_mg: 2,
    potasio_mg: 1,
    fosforo_mg: 0,
    calcio_mg: 1,
    hierro_mg: 0.6,
    zinc_mg: 0,
  },
  {
    clave: "tortilla-maiz",
    nombre: "Tortilla de maíz",
    nombre_en: "Tortilla, corn",
    grupo_smae: "Cereales",
    energia_kcal: 218,
    proteina_g: 5.7,
    lipidos_g: 2.9,
    hidratos_carbono_g: 44.6,
    fibra_g: 6.3,
    sodio_mg: 45,
    potasio_mg: 186,
    fosforo_mg: 314,
    calcio_mg: 81,
    hierro_mg: 1.2,
    zinc_mg: 1.3,
  },
  {
    clave: "queso-panela",
    nombre: "Queso panela",
    nombre_en: "Cheese, panela",
    grupo_smae: "Lácteos",
    energia_kcal: 240,
    proteina_g: 18,
    lipidos_g: 18,
    hidratos_carbono_g: 2,
    fibra_g: 0,
    sodio_mg: 500,
    potasio_mg: 100,
    fosforo_mg: 300,
    calcio_mg: 300,
    hierro_mg: 0.5,
    zinc_mg: 2,
  },
  {
    clave: "aguacate",
    nombre: "Aguacate",
    nombre_en: "Avocado, raw",
    grupo_smae: "Grasas",
    energia_kcal: 160,
    proteina_g: 2,
    lipidos_g: 14.7,
    hidratos_carbono_g: 8.5,
    fibra_g: 6.7,
    sodio_mg: 7,
    potasio_mg: 485,
    fosforo_mg: 52,
    calcio_mg: 12,
    hierro_mg: 0.6,
    zinc_mg: 0.6,
  },
  {
    clave: "manzana",
    nombre: "Manzana",
    nombre_en: "Apple, raw",
    grupo_smae: "Frutas",
    energia_kcal: 52,
    proteina_g: 0.3,
    lipidos_g: 0.2,
    hidratos_carbono_g: 13.8,
    fibra_g: 2.4,
    sodio_mg: 1,
    potasio_mg: 107,
    fosforo_mg: 11,
    calcio_mg: 6,
    hierro_mg: 0.1,
    zinc_mg: 0,
  },
  {
    clave: "yogur-natural",
    nombre: "Yogur natural",
    nombre_en: "Yogurt, plain",
    grupo_smae: "Lácteos",
    energia_kcal: 61,
    proteina_g: 3.5,
    lipidos_g: 3.3,
    hidratos_carbono_g: 4.7,
    fibra_g: 0,
    sodio_mg: 46,
    potasio_mg: 155,
    fosforo_mg: 95,
    calcio_mg: 121,
    hierro_mg: 0.1,
    zinc_mg: 0.6,
  },
  {
    clave: "pan-integral",
    nombre: "Pan integral",
    nombre_en: "Bread, whole wheat",
    grupo_smae: "Cereales",
    energia_kcal: 247,
    proteina_g: 13,
    lipidos_g: 3.4,
    hidratos_carbono_g: 41,
    fibra_g: 7,
    sodio_mg: 400,
    potasio_mg: 250,
    fosforo_mg: 200,
    calcio_mg: 100,
    hierro_mg: 2.5,
    zinc_mg: 1.5,
  },
  {
    clave: "atun",
    nombre: "Atún en agua",
    nombre_en: "Tuna, canned in water",
    grupo_smae: "Proteína animal",
    energia_kcal: 132,
    proteina_g: 28,
    lipidos_g: 1.3,
    hidratos_carbono_g: 0,
    fibra_g: 0,
    sodio_mg: 247,
    potasio_mg: 252,
    fosforo_mg: 200,
    calcio_mg: 10,
    hierro_mg: 1,
    zinc_mg: 0.7,
  },
  {
    clave: "salmon",
    nombre: "Salmón cocido",
    nombre_en: "Salmon, cooked",
    grupo_smae: "Proteína animal",
    energia_kcal: 208,
    proteina_g: 20,
    lipidos_g: 13,
    hidratos_carbono_g: 0,
    fibra_g: 0,
    sodio_mg: 59,
    potasio_mg: 363,
    fosforo_mg: 200,
    calcio_mg: 9,
    hierro_mg: 0.3,
    zinc_mg: 0.6,
  },
  {
    clave: "papa",
    nombre: "Papa cocida",
    nombre_en: "Potato, boiled",
    grupo_smae: "Cereales",
    energia_kcal: 87,
    proteina_g: 2,
    lipidos_g: 0.1,
    hidratos_carbono_g: 20,
    fibra_g: 1.8,
    sodio_mg: 4,
    potasio_mg: 379,
    fosforo_mg: 44,
    calcio_mg: 5,
    hierro_mg: 0.3,
    zinc_mg: 0.3,
  },
  {
    clave: "espinaca",
    nombre: "Espinaca",
    nombre_en: "Spinach, raw",
    grupo_smae: "Verduras",
    energia_kcal: 23,
    proteina_g: 2.9,
    lipidos_g: 0.4,
    hidratos_carbono_g: 3.6,
    fibra_g: 2.2,
    sodio_mg: 79,
    potasio_mg: 558,
    fosforo_mg: 49,
    calcio_mg: 99,
    hierro_mg: 2.7,
    zinc_mg: 0.5,
  },
  {
    clave: "naranja",
    nombre: "Naranja",
    nombre_en: "Orange, raw",
    grupo_smae: "Frutas",
    energia_kcal: 47,
    proteina_g: 0.9,
    lipidos_g: 0.1,
    hidratos_carbono_g: 11.8,
    fibra_g: 2.4,
    sodio_mg: 0,
    potasio_mg: 181,
    fosforo_mg: 14,
    calcio_mg: 40,
    hierro_mg: 0.1,
    zinc_mg: 0.1,
  },
  {
    clave: "calabacita",
    nombre: "Calabacita",
    nombre_en: "Zucchini, raw",
    grupo_smae: "Verduras",
    energia_kcal: 17,
    proteina_g: 1.2,
    lipidos_g: 0.3,
    hidratos_carbono_g: 3.1,
    fibra_g: 1,
    sodio_mg: 8,
    potasio_mg: 261,
    fosforo_mg: 38,
    calcio_mg: 16,
    hierro_mg: 0.4,
    zinc_mg: 0.3,
  },
  {
    clave: "champinon",
    nombre: "Champiñones",
    nombre_en: "Mushrooms, raw",
    grupo_smae: "Verduras",
    energia_kcal: 22,
    proteina_g: 3.1,
    lipidos_g: 0.3,
    hidratos_carbono_g: 3.3,
    fibra_g: 1,
    sodio_mg: 5,
    potasio_mg: 318,
    fosforo_mg: 86,
    calcio_mg: 3,
    hierro_mg: 0.5,
    zinc_mg: 0.5,
  },
  {
    clave: "pasta-integral",
    nombre: "Pasta integral cocida",
    nombre_en: "Pasta, whole wheat, cooked",
    grupo_smae: "Cereales",
    energia_kcal: 124,
    proteina_g: 5.3,
    lipidos_g: 0.5,
    hidratos_carbono_g: 26,
    fibra_g: 3.2,
    sodio_mg: 4,
    potasio_mg: 44,
    fosforo_mg: 90,
    calcio_mg: 15,
    hierro_mg: 1.3,
    zinc_mg: 0.8,
  },
  {
    clave: "garbanzo",
    nombre: "Garbanzos cocidos",
    nombre_en: "Chickpeas, cooked",
    grupo_smae: "Leguminosas",
    energia_kcal: 164,
    proteina_g: 8.9,
    lipidos_g: 2.6,
    hidratos_carbono_g: 27,
    fibra_g: 7.6,
    sodio_mg: 7,
    potasio_mg: 291,
    fosforo_mg: 168,
    calcio_mg: 49,
    hierro_mg: 2.9,
    zinc_mg: 1.5,
  },
  {
    clave: "pera",
    nombre: "Pera",
    nombre_en: "Pear, raw",
    grupo_smae: "Frutas",
    energia_kcal: 57,
    proteina_g: 0.4,
    lipidos_g: 0.1,
    hidratos_carbono_g: 15.2,
    fibra_g: 3.1,
    sodio_mg: 1,
    potasio_mg: 116,
    fosforo_mg: 12,
    calcio_mg: 9,
    hierro_mg: 0.2,
    zinc_mg: 0.1,
  },
  {
    clave: "nueces",
    nombre: "Nueces",
    nombre_en: "Walnuts",
    grupo_smae: "Grasas",
    energia_kcal: 654,
    proteina_g: 15,
    lipidos_g: 65,
    hidratos_carbono_g: 14,
    fibra_g: 6.7,
    sodio_mg: 2,
    potasio_mg: 441,
    fosforo_mg: 346,
    calcio_mg: 98,
    hierro_mg: 2.9,
    zinc_mg: 3.1,
  },
];

function fechaHoy() {
  return new Date().toISOString().slice(0, 10);
}

function sumarDias(fecha, dias) {
  const valor = new Date(`${fecha}T00:00:00Z`);
  valor.setUTCDate(valor.getUTCDate() + dias);
  return valor.toISOString().slice(0, 10);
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
    throw new Error(`${method} ${ruta} respondió ${respuesta.status}: ${detalle}`);
  }
  return datos;
}

async function iniciarSesion(correo, contrasena) {
  return pedir("/api/v1/auth/login", {
    method: "POST",
    body: { correo, contrasena },
  });
}

function cuerpoAlimento(spec) {
  const idExterno = `demo-menu-${spec.clave}`;
  return {
    nombre: spec.nombre,
    nombre_en: spec.nombre_en,
    grupo_smae: spec.grupo_smae,
    categoria_usda: null,
    fuente: {
      tipo: "demo",
      id_externo: idExterno,
      dataset: "Semilla demo NutriSmart",
      version: "1",
    },
    porcion: {
      cantidad_sugerida: 100,
      unidad: "g",
      peso_bruto_g: 100,
      peso_neto_g: 100,
    },
    base_nutrimental: { cantidad: 100, unidad: "g" },
    macronutrientes: {
      energia_kcal: spec.energia_kcal,
      proteina_g: spec.proteina_g,
      lipidos_g: spec.lipidos_g,
      hidratos_carbono_g: spec.hidratos_carbono_g,
    },
    lipidos: {
      ag_saturados_g: 0,
      ag_monoinsaturados_g: 0,
      ag_poliinsaturados_g: 0,
      colesterol_mg: 0,
    },
    vitaminas: {},
    minerales: {
      calcio_mg: spec.calcio_mg,
      hierro_mg: spec.hierro_mg,
      potasio_mg: spec.potasio_mg,
      sodio_mg: spec.sodio_mg,
      fosforo_mg: spec.fosforo_mg,
      selenio_mcg: null,
      zinc_mg: spec.zinc_mg,
    },
    otros: {
      agua_g: null,
      azucar_g: null,
      fibra_g: spec.fibra_g,
      alcohol_g: null,
    },
    indices: { carga_glicemica: null },
    extra: {},
  };
}

async function asegurarAlimentos(admin) {
  const pagina = await pedir("/api/v1/alimentos?alcance=global&size=100", {
    token: admin.access_token,
  });
  const existentes = new Map(
    pagina.items.map((item) => [item.fuente?.id_externo, item]),
  );

  for (const spec of alimentosDemo) {
    const idExterno = `demo-menu-${spec.clave}`;
    if (existentes.has(idExterno)) continue;
    const creado = await pedir("/api/v1/alimentos", {
      method: "POST",
      token: admin.access_token,
      body: cuerpoAlimento(spec),
    });
    existentes.set(idExterno, creado);
    console.log(`Alimento creado: ${creado.nombre}`);
  }

  return new Map(
    [...existentes.entries()]
      .filter(([idExterno]) => idExterno?.startsWith("demo-menu-"))
      .map(([idExterno, alimento]) => [
        idExterno.replace("demo-menu-", ""),
        alimento,
      ]),
  );
}

function ingrediente(alimentos, clave, peso_g) {
  const alimento = alimentos.get(clave);
  if (!alimento) throw new Error(`Falta el alimento demo: ${clave}`);
  return {
    alimento_id: alimento.id,
    nombre: alimento.nombre,
    peso_g,
  };
}

function platillo(alimentos, nombre, partes) {
  return {
    nombre,
    ingredientes: partes.map(([clave, peso_g]) =>
      ingrediente(alimentos, clave, peso_g),
    ),
  };
}

function menuDia(numero, desayuno, comida, cena) {
  return {
    dia: numero,
    comidas: [
      { nombre: "Desayuno", platillos: desayuno },
      { nombre: "Comida", platillos: comida },
      { nombre: "Cena", platillos: cena },
    ],
  };
}

function estructura(alimentos, variante) {
  const semanaA = [
    menuDia(
      1,
      [
        platillo(alimentos, "Avena con leche y plátano", [
          ["avena-cocida", 45],
          ["leche-descremada", 200],
          ["platano", 100],
        ]),
        platillo(alimentos, "Huevo cocido", [["huevo-cocido", 100]]),
      ],
      [
        platillo(alimentos, "Pollo con arroz y frijol", [
          ["pollo-pechuga", 150],
          ["arroz-cocido", 150],
          ["frijol-negro", 100],
        ]),
        platillo(alimentos, "Ensalada de tomate y zanahoria", [
          ["tomate", 80],
          ["zanahoria", 50],
          ["aceite-oliva", 5],
        ]),
      ],
      [
        platillo(alimentos, "Tacos de queso y aguacate", [
          ["tortilla-maiz", 60],
          ["queso-panela", 80],
          ["aguacate", 50],
        ]),
        platillo(alimentos, "Manzana", [["manzana", 150]]),
      ],
    ),
    menuDia(
      2,
      [
        platillo(alimentos, "Yogur con avena, plátano y nueces", [
          ["yogur-natural", 200],
          ["avena-cocida", 40],
          ["platano", 100],
          ["nueces", 15],
        ]),
        platillo(alimentos, "Huevo cocido", [["huevo-cocido", 100]]),
      ],
      [
        platillo(alimentos, "Lentejas guisadas con tomate", [
          ["lenteja-cocida", 180],
          ["tomate", 60],
          ["zanahoria", 40],
          ["aceite-oliva", 5],
        ]),
        platillo(alimentos, "Tortillas de maíz", [["tortilla-maiz", 60]]),
      ],
      [
        platillo(alimentos, "Sándwich integral de atún", [
          ["pan-integral", 60],
          ["atun", 100],
          ["tomate", 50],
          ["aguacate", 30],
        ]),
        platillo(alimentos, "Naranja", [["naranja", 150]]),
      ],
    ),
    menuDia(
      3,
      [
        platillo(alimentos, "Huevos con tortilla y tomate", [
          ["huevo-cocido", 100],
          ["tortilla-maiz", 60],
          ["tomate", 50],
        ]),
        platillo(alimentos, "Pera", [["pera", 150]]),
      ],
      [
        platillo(alimentos, "Salmón con papa y calabacita", [
          ["salmon", 150],
          ["papa", 200],
          ["calabacita", 100],
          ["aceite-oliva", 5],
        ]),
        platillo(alimentos, "Ensalada de espinaca", [
          ["espinaca", 80],
          ["tomate", 50],
        ]),
      ],
      [
        platillo(alimentos, "Quesadillas de queso y champiñones", [
          ["tortilla-maiz", 60],
          ["queso-panela", 80],
          ["champinon", 50],
        ]),
        platillo(alimentos, "Manzana", [["manzana", 150]]),
      ],
    ),
    menuDia(
      4,
      [
        platillo(alimentos, "Avena con leche, pera y nueces", [
          ["avena-cocida", 45],
          ["leche-descremada", 200],
          ["pera", 150],
          ["nueces", 15],
        ]),
        platillo(alimentos, "Yogur natural", [["yogur-natural", 150]]),
      ],
      [
        platillo(alimentos, "Pollo con pasta integral y verduras", [
          ["pollo-pechuga", 150],
          ["pasta-integral", 180],
          ["calabacita", 80],
          ["champinon", 50],
        ]),
        platillo(alimentos, "Ensalada de espinaca y tomate", [
          ["espinaca", 80],
          ["tomate", 50],
          ["aceite-oliva", 5],
        ]),
      ],
      [
        platillo(alimentos, "Sopa de lentejas con verduras", [
          ["lenteja-cocida", 150],
          ["zanahoria", 50],
          ["tomate", 50],
        ]),
        platillo(alimentos, "Tortilla y naranja", [
          ["tortilla-maiz", 60],
          ["naranja", 150],
        ]),
      ],
    ),
    menuDia(
      5,
      [
        platillo(alimentos, "Yogur con pera y nueces", [
          ["yogur-natural", 200],
          ["pera", 150],
          ["nueces", 15],
        ]),
        platillo(alimentos, "Pan integral con aguacate", [
          ["pan-integral", 60],
          ["aguacate", 50],
        ]),
      ],
      [
        platillo(alimentos, "Tacos de pollo", [
          ["tortilla-maiz", 90],
          ["pollo-pechuga", 150],
          ["tomate", 60],
          ["aguacate", 40],
        ]),
        platillo(alimentos, "Frijol negro", [["frijol-negro", 100]]),
      ],
      [
        platillo(alimentos, "Omelet de espinaca y champiñones", [
          ["huevo-cocido", 150],
          ["espinaca", 80],
          ["champinon", 50],
          ["aceite-oliva", 5],
        ]),
        platillo(alimentos, "Manzana", [["manzana", 150]]),
      ],
    ),
    menuDia(
      6,
      [
        platillo(alimentos, "Avena con leche y plátano", [
          ["avena-cocida", 45],
          ["leche-descremada", 200],
          ["platano", 100],
        ]),
        platillo(alimentos, "Huevo cocido", [["huevo-cocido", 100]]),
      ],
      [
        platillo(alimentos, "Garbanzos guisados con arroz", [
          ["garbanzo", 180],
          ["arroz-cocido", 150],
          ["tomate", 60],
          ["aceite-oliva", 5],
        ]),
        platillo(alimentos, "Ensalada de espinaca y zanahoria", [
          ["espinaca", 80],
          ["zanahoria", 50],
        ]),
      ],
      [
        platillo(alimentos, "Atún con pasta integral", [
          ["atun", 120],
          ["pasta-integral", 180],
          ["tomate", 60],
        ]),
        platillo(alimentos, "Pera", [["pera", 150]]),
      ],
    ),
    menuDia(
      7,
      [
        platillo(alimentos, "Huevos con pan integral y aguacate", [
          ["huevo-cocido", 100],
          ["pan-integral", 60],
          ["aguacate", 50],
        ]),
        platillo(alimentos, "Naranja", [["naranja", 150]]),
      ],
      [
        platillo(alimentos, "Salmón con arroz y espinaca", [
          ["salmon", 150],
          ["arroz-cocido", 150],
          ["espinaca", 80],
          ["aceite-oliva", 5],
        ]),
        platillo(alimentos, "Ensalada de tomate", [["tomate", 80]]),
      ],
      [
        platillo(alimentos, "Sopa de verduras con lentejas", [
          ["lenteja-cocida", 150],
          ["calabacita", 80],
          ["zanahoria", 50],
          ["tomate", 50],
        ]),
        platillo(alimentos, "Tortilla y manzana", [
          ["tortilla-maiz", 60],
          ["manzana", 150],
        ]),
      ],
    ),
  ];

  const semanaB = [
    menuDia(
      1,
      [
        platillo(alimentos, "Yogur con avena, manzana y nueces", [
          ["yogur-natural", 200],
          ["avena-cocida", 40],
          ["manzana", 150],
          ["nueces", 15],
        ]),
        platillo(alimentos, "Huevo cocido", [["huevo-cocido", 100]]),
      ],
      [
        platillo(alimentos, "Salmón con papa", [
          ["salmon", 150],
          ["papa", 200],
          ["aceite-oliva", 5],
        ]),
        platillo(alimentos, "Ensalada de espinaca y tomate", [
          ["espinaca", 80],
          ["tomate", 60],
        ]),
      ],
      [
        platillo(alimentos, "Tacos de pollo y aguacate", [
          ["tortilla-maiz", 60],
          ["pollo-pechuga", 150],
          ["aguacate", 50],
        ]),
        platillo(alimentos, "Pera", [["pera", 150]]),
      ],
    ),
    menuDia(
      2,
      [
        platillo(alimentos, "Huevos con pan integral y aguacate", [
          ["huevo-cocido", 100],
          ["pan-integral", 60],
          ["aguacate", 50],
        ]),
        platillo(alimentos, "Naranja", [["naranja", 150]]),
      ],
      [
        platillo(alimentos, "Pollo con arroz y espinaca", [
          ["pollo-pechuga", 150],
          ["arroz-cocido", 150],
          ["espinaca", 80],
          ["aceite-oliva", 5],
        ]),
        platillo(alimentos, "Ensalada de tomate y zanahoria", [
          ["tomate", 80],
          ["zanahoria", 50],
        ]),
      ],
      [
        platillo(alimentos, "Lentejas con tortilla", [
          ["lenteja-cocida", 180],
          ["tortilla-maiz", 60],
          ["tomate", 50],
        ]),
        platillo(alimentos, "Manzana", [["manzana", 150]]),
      ],
    ),
    menuDia(
      3,
      [
        platillo(alimentos, "Avena con leche, pera y nueces", [
          ["avena-cocida", 45],
          ["leche-descremada", 200],
          ["pera", 150],
          ["nueces", 15],
        ]),
        platillo(alimentos, "Yogur natural", [["yogur-natural", 150]]),
      ],
      [
        platillo(alimentos, "Atún con pasta integral", [
          ["atun", 120],
          ["pasta-integral", 180],
          ["tomate", 60],
        ]),
        platillo(alimentos, "Ensalada de espinaca", [
          ["espinaca", 80],
          ["aceite-oliva", 5],
        ]),
      ],
      [
        platillo(alimentos, "Quesadillas de queso y champiñones", [
          ["tortilla-maiz", 60],
          ["queso-panela", 80],
          ["champinon", 50],
        ]),
        platillo(alimentos, "Naranja", [["naranja", 150]]),
      ],
    ),
    menuDia(
      4,
      [
        platillo(alimentos, "Yogur con plátano y nueces", [
          ["yogur-natural", 200],
          ["platano", 100],
          ["nueces", 15],
        ]),
        platillo(alimentos, "Pan integral", [["pan-integral", 60]]),
      ],
      [
        platillo(alimentos, "Garbanzos guisados con arroz", [
          ["garbanzo", 180],
          ["arroz-cocido", 150],
          ["tomate", 60],
          ["aceite-oliva", 5],
        ]),
        platillo(alimentos, "Ensalada de zanahoria y espinaca", [
          ["zanahoria", 50],
          ["espinaca", 80],
        ]),
      ],
      [
        platillo(alimentos, "Salmón con calabacita", [
          ["salmon", 150],
          ["calabacita", 100],
          ["aceite-oliva", 5],
        ]),
        platillo(alimentos, "Pera", [["pera", 150]]),
      ],
    ),
    menuDia(
      5,
      [
        platillo(alimentos, "Huevos con tortilla y espinaca", [
          ["huevo-cocido", 100],
          ["tortilla-maiz", 60],
          ["espinaca", 60],
        ]),
        platillo(alimentos, "Manzana", [["manzana", 150]]),
      ],
      [
        platillo(alimentos, "Pollo con tortillas y frijol", [
          ["pollo-pechuga", 150],
          ["tortilla-maiz", 90],
          ["frijol-negro", 100],
          ["tomate", 60],
        ]),
        platillo(alimentos, "Ensalada de espinaca", [["espinaca", 80]]),
      ],
      [
        platillo(alimentos, "Sopa de lentejas", [
          ["lenteja-cocida", 150],
          ["zanahoria", 50],
          ["tomate", 50],
        ]),
        platillo(alimentos, "Naranja", [["naranja", 150]]),
      ],
    ),
    menuDia(
      6,
      [
        platillo(alimentos, "Avena con leche y manzana", [
          ["avena-cocida", 45],
          ["leche-descremada", 200],
          ["manzana", 150],
        ]),
        platillo(alimentos, "Huevo cocido", [["huevo-cocido", 100]]),
      ],
      [
        platillo(alimentos, "Salmón con arroz y verduras", [
          ["salmon", 150],
          ["arroz-cocido", 150],
          ["calabacita", 80],
          ["champinon", 50],
        ]),
        platillo(alimentos, "Ensalada de tomate", [["tomate", 80]]),
      ],
      [
        platillo(alimentos, "Sándwich integral de atún", [
          ["pan-integral", 60],
          ["atun", 100],
          ["tomate", 50],
          ["aguacate", 30],
        ]),
        platillo(alimentos, "Pera", [["pera", 150]]),
      ],
    ),
    menuDia(
      7,
      [
        platillo(alimentos, "Yogur con pera y nueces", [
          ["yogur-natural", 200],
          ["pera", 150],
          ["nueces", 15],
        ]),
        platillo(alimentos, "Pan integral con aguacate", [
          ["pan-integral", 60],
          ["aguacate", 50],
        ]),
      ],
      [
        platillo(alimentos, "Pollo con pasta y champiñones", [
          ["pollo-pechuga", 150],
          ["pasta-integral", 180],
          ["champinon", 50],
          ["aceite-oliva", 5],
        ]),
        platillo(alimentos, "Ensalada de espinaca y tomate", [
          ["espinaca", 80],
          ["tomate", 50],
        ]),
      ],
      [
        platillo(alimentos, "Quesadillas de queso y espinaca", [
          ["tortilla-maiz", 60],
          ["queso-panela", 80],
          ["espinaca", 60],
        ]),
        platillo(alimentos, "Manzana", [["manzana", 150]]),
      ],
    ),
  ];

  return { dias: variante === 2 ? semanaB : semanaA };
}

async function asegurarComidaGuardada(token, existentes, nombre, platillos) {
  const comida = existentes.get(nombre);
  if (comida) return { comida, creada: false };
  const creada = await pedir("/api/v1/comidas", {
    method: "POST",
    token,
    body: { nombre, platillos },
  });
  existentes.set(nombre, creada);
  return { comida: creada, creada: true };
}

async function main() {
  console.log(`API: ${API}`);
  console.log(`Generando comidas y menús para ${totalNutriologos} nutriólogos.`);

  const admin = await iniciarSesion(adminCorreo, adminContrasena);
  const alimentos = await asegurarAlimentos(admin);

  for (let i = 1; i <= totalNutriologos; i += 1) {
    const correo = `nutriologo.${String(i).padStart(2, "0")}.${runId}@${dominio}`;
    const sesion = await iniciarSesion(correo, contrasenaNutriologo);
    const token = sesion.access_token;
    const pacientes = await pedir("/api/v1/pacientes?page=1&size=100", { token });
    if (pacientes.items.length < 2) {
      throw new Error(`El nutriólogo ${correo} no tiene al menos 2 pacientes.`);
    }

    const comidasGuardadas = await pedir("/api/v1/comidas?page=1&size=100", {
      token,
    });
    const porNombre = new Map(
      comidasGuardadas.items.map((comida) => [comida.nombre, comida]),
    );

    const plan = estructura(alimentos, 1);
    const desayuno = plan.dias[0].comidas[0].platillos;
    const comida = plan.dias[0].comidas[1].platillos;
    const cena = plan.dias[0].comidas[2].platillos;

    const guardadaDesayuno = await asegurarComidaGuardada(
      token,
      porNombre,
      "Desayuno completo de avena y huevo",
      desayuno,
    );
    const guardadaComida = await asegurarComidaGuardada(
      token,
      porNombre,
      "Comida completa de pollo, arroz y frijol",
      comida,
    );
    const guardadaCena = await asegurarComidaGuardada(
      token,
      porNombre,
      "Cena completa de tacos de queso y aguacate",
      cena,
    );

    const menus = await pedir("/api/v1/menus?page=1&size=100", { token });
    const menusPorNombre = new Map(menus.items.map((menu) => [menu.nombre, menu]));

    for (let j = 1; j <= 2; j += 1) {
      const paciente = pacientes.items[j - 1];
      const variante = j;
      const nombreMenu = `Plan semanal ${runId} - ${paciente.nombre} ${paciente.apellidos}`;

      let menu = menusPorNombre.get(nombreMenu) ?? null;
      if (menu) {
        console.log(`Menú ya existente: ${nombreMenu} (${menu.id})`);
      } else {
        menu = await pedir("/api/v1/menus", {
          method: "POST",
          token,
          body: {
            nombre: nombreMenu,
            descripcion:
              "Plan semanal completo de demostración: 7 días con desayuno, comida y cena.",
            tipo: "ciclico",
            fecha_inicio: fechaHoy(),
            estructura: estructura(alimentos, variante),
          },
        });
        menusPorNombre.set(nombreMenu, menu);
        console.log(`Menú creado: ${nombreMenu} (${menu.id})`);
      }

      const calculado = await pedir(`/api/v1/menus/${menu.id}/calcular`, {
        method: "POST",
        token,
      });
      const kcal =
        calculado.totales?.nutrimentos?.energia_kcal ??
        calculado.totales_efectivos?.energia_kcal ??
        "sin dato";
      console.log(`  kcal=${kcal}`);

      const asignaciones = await pedir(
        `/api/v1/pacientes/${paciente.id}/menus?page=1&size=100`,
        { token },
      );
      const yaAsignado = asignaciones.items.some(
        (asignacion) => asignacion.menu_id === menu.id,
      );
      if (yaAsignado) {
        console.log(`  ya asignado a ${paciente.nombre} ${paciente.apellidos}`);
      } else {
        const inicio = fechaHoy();
        await pedir(`/api/v1/menus/${menu.id}/asignar`, {
          method: "POST",
          token,
          body: {
            paciente_id: paciente.id,
            fecha_inicio: inicio,
            fecha_fin: sumarDias(inicio, 6),
          },
        });
        console.log(
          `  asignado a ${paciente.nombre} ${paciente.apellidos} (${correo})`,
        );
      }
    }

    console.log(
      `Nutriólogo ${i}/${totalNutriologos}: ${correo} ` +
        `(desayuno=${guardadaDesayuno.creada ? "creado" : "existente"}, ` +
        `comida=${guardadaComida.creada ? "creada" : "existente"}, ` +
        `cena=${guardadaCena.creada ? "creada" : "existente"})`,
    );
  }

  console.log("Comidas guardadas, planes semanales y asignaciones completados.");
}

main().catch((error) => {
  console.error(error instanceof Error ? error.message : error);
  process.exitCode = 1;
});
