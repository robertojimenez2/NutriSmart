export type ClaveNutrimento =
  | "energia_kcal"
  | "proteina_g"
  | "lipidos_g"
  | "hidratos_carbono_g"
  | "fibra_g"
  | "azucar_g"
  | "sodio_mg"
  | "potasio_mg"
  | "fosforo_mg"
  | "calcio_mg"
  | "hierro_mg"
  | "zinc_mg"
  | "selenio_mcg"
  | "vitamina_a_mcg_rae"
  | "vitamina_b1_mg"
  | "vitamina_b2_mg"
  | "vitamina_b3_mg"
  | "vitamina_b5_mg"
  | "vitamina_b6_mg"
  | "folato_b9_mcg"
  | "vitamina_b12_mcg"
  | "vitamina_c_mg"
  | "vitamina_d_mcg"
  | "vitamina_e_mg"
  | "vitamina_k_mcg"
  | "agua_g"
  | "colesterol_mg"
  | "ag_saturados_g"
  | "ag_monoinsaturados_g"
  | "ag_poliinsaturados_g"
  | "carga_glicemica"
  | "alcohol_g";

export const ETIQUETAS: Record<string, string> = {
  energia_kcal: "Energía",
  proteina_g: "Proteína",
  lipidos_g: "Lípidos",
  hidratos_carbono_g: "Hidratos de carbono",
  fibra_g: "Fibra",
  azucar_g: "Azúcar",
  sodio_mg: "Sodio",
  potasio_mg: "Potasio",
  fosforo_mg: "Fósforo",
  calcio_mg: "Calcio",
  hierro_mg: "Hierro",
  zinc_mg: "Zinc",
  selenio_mcg: "Selenio",
  vitamina_a_mcg_rae: "Vitamina A",
  vitamina_b1_mg: "Vitamina B1, tiamina",
  vitamina_b2_mg: "Vitamina B2, riboflavina",
  vitamina_b3_mg: "Vitamina B3, niacina",
  vitamina_b5_mg: "Vitamina B5",
  vitamina_b6_mg: "Vitamina B6",
  folato_b9_mcg: "Folato, B9",
  vitamina_b12_mcg: "Vitamina B12",
  vitamina_c_mg: "Vitamina C",
  vitamina_d_mcg: "Vitamina D",
  vitamina_e_mg: "Vitamina E",
  vitamina_k_mcg: "Vitamina K",
  agua_g: "Agua",
  colesterol_mg: "Colesterol",
  ag_saturados_g: "Ácidos grasos saturados",
  ag_monoinsaturados_g: "Ácidos grasos monoinsaturados",
  ag_poliinsaturados_g: "Ácidos grasos poliinsaturados",
  carga_glicemica: "Carga glucémica",
  alcohol_g: "Alcohol",
};

export const UNIDADES: Record<string, string> = {
  energia_kcal: "kcal",
  proteina_g: "g",
  lipidos_g: "g",
  hidratos_carbono_g: "g",
  fibra_g: "g",
  azucar_g: "g",
  sodio_mg: "mg",
  potasio_mg: "mg",
  fosforo_mg: "mg",
  calcio_mg: "mg",
  hierro_mg: "mg",
  zinc_mg: "mg",
  selenio_mcg: "mcg",
  vitamina_a_mcg_rae: "mcg RAE",
  vitamina_b1_mg: "mg",
  vitamina_b2_mg: "mg",
  vitamina_b3_mg: "mg",
  vitamina_b5_mg: "mg",
  vitamina_b6_mg: "mg",
  folato_b9_mcg: "mcg",
  vitamina_b12_mcg: "mcg",
  vitamina_c_mg: "mg",
  vitamina_d_mcg: "mcg",
  vitamina_e_mg: "mg",
  vitamina_k_mcg: "mcg",
  agua_g: "g",
  colesterol_mg: "mg",
  ag_saturados_g: "g",
  ag_monoinsaturados_g: "g",
  ag_poliinsaturados_g: "g",
  carga_glicemica: "",
  alcohol_g: "g",
};

export const CRITICOS: ClaveNutrimento[] = [
  "proteina_g",
  "potasio_mg",
  "fosforo_mg",
  "sodio_mg",
];

export type GrupoNutrimentos = {
  titulo: string;
  claves: ClaveNutrimento[];
};

export const COLUMNAS_NUTRIMENTALES: GrupoNutrimentos[][] = [
  [
    {
      titulo: "Macronutrientes",
      claves: [
        "energia_kcal",
        "proteina_g",
        "lipidos_g",
        "hidratos_carbono_g",
      ],
    },
    {
      titulo: "Lípidos",
      claves: [
        "ag_saturados_g",
        "ag_monoinsaturados_g",
        "ag_poliinsaturados_g",
        "colesterol_mg",
      ],
    },
    {
      titulo: "Agua, azúcar, fibra y alcohol",
      claves: ["agua_g", "azucar_g", "fibra_g", "alcohol_g"],
    },
  ],
  [
    {
      titulo: "Vitaminas",
      claves: [
        "vitamina_a_mcg_rae",
        "vitamina_b1_mg",
        "vitamina_b2_mg",
        "vitamina_b3_mg",
        "vitamina_b5_mg",
        "vitamina_b6_mg",
        "folato_b9_mcg",
        "vitamina_b12_mcg",
        "vitamina_c_mg",
        "vitamina_d_mcg",
        "vitamina_e_mg",
        "vitamina_k_mcg",
      ],
    },
  ],
  [
    {
      titulo: "Minerales",
      claves: [
        "calcio_mg",
        "hierro_mg",
        "potasio_mg",
        "fosforo_mg",
        "sodio_mg",
        "selenio_mcg",
        "zinc_mg",
      ],
    },
    {
      titulo: "Índices",
      claves: ["carga_glicemica"],
    },
  ],
];

export const CLAVES_NUTRIMENTOS = COLUMNAS_NUTRIMENTALES.flatMap((columna) =>
  columna.flatMap((grupo) => grupo.claves),
);
