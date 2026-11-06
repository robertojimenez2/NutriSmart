# Diseño de NutriSmart, Fase 0

> Documento de dirección de diseño. Acompaña a `AGENTS.md` (raíz), a
> `agents/frontend-agent.md` y a `agents/agent-fase1.md`. El contrato de datos
> es `nutrismart-back/openapi.json`; si algo aquí lo contradice, manda el
> OpenAPI.
>
> **Estado:** dirección A aprobada. Fase 0b implementada y lista para revisión.

---

## 1. Brief

### Quién usa esto

**Nutriólogo.** Profesional con consulta, agenda llena y muchos números por
revisar. Trabaja sentado, con laptop, entre expedientes y reportes de
laboratorio. Repite la misma secuencia decenas de veces al día: buscar un
alimento, pesar una porción, comprobar un total, corregir, asignar. Necesita
densidad, teclado y que el sistema no lo haga confirmar lo obvio. La interfaz
le debe ahorrar clics, no decorarle la pantalla.

**Paciente.** Persona que recibe un plan, a menudo mayor y con enfermedad renal
crónica. Abre la app desde el celular, con una mano, quizá con poca vista o
poca familiaridad técnica. No quiere calcular nada: quiere saber qué le toca
comer, cuándo, y quién es su nutriólogo. Necesita letra grande, contraste alto,
una tarea por pantalla y lenguaje llano.

**Administrador.** Personal operativo. Revisa altas y solicitudes de cambio,
suspende y reactiva cuentas. Trabaja en escritorio, en ráfagas, y debe resolver
una solicitud sin salir de la lista. No necesita ver datos clínicos y la
interfaz no debe insinuar que puede.

### Qué trabajo hace cada uno y en qué contexto

| Rol | Trabajo principal | Contexto | Sensación buscada |
| --- | --- | --- | --- |
| Nutriólogo | Construir y calcular menús, capturar laboratorios, dar seguimiento | Consultorio, escritorio, jornada larga | Precisión, velocidad, control |
| Paciente | Consultar su plan y sus datos, gestionar el vínculo | Celular, casa, lectura pausada | Claridad, calma, confianza |
| Administrador | Resolver altas, bajas y cambios de datos | Escritorio, tarea acotada | Orden, consecuencia clara |

La plataforma maneja datos de salud sensibles. La sensación general debe ser la
de un **instrumento de consultorio**: sobrio, legible, verificable. No la de una
app de bienestar.

### Vocabulario del que parte el diseño

Etiquetas nutrimentales, básculas de cocina, porciones, reportes de
laboratorio, expedientes, la mesa. La referencia visual no es "salud digital":
es la **etiqueta impresa** que se lee de un vistazo y el **reporte** que se
compara contra el anterior.

---

## 2. Dos direcciones

### Dirección A, recomendada: "Etiqueta y báscula"

**Concepto.** La interfaz se comporta como una etiqueta nutrimental impresa:
reglas gruesas que separan grupos, cifras tabulares alineadas a la derecha,
nada de adornos dentro del dato. El constructor de menús conserva una etiqueta
viva a la derecha, siempre visible, que se actualiza con lo que se agrega. La
báscula aporta lo demás: pesos explícitos, unidades junto al número, porciones
que se pueden leer como en una receta.

La etiqueta no es un tema decorativo: es el **panel de cálculo**. Su forma
codifica la jerarquía del contenido (macronutrientes, críticos, resto) y su
tipografía codifica la lectura (cifras tabulares, unidades pequeñas).

**Paleta**

| Nombre | Hex | Uso |
| --- | --- | --- |
| Papel de etiqueta | `#F2F3EF` | Superficie base |
| Tinta | `#1C1C19` | Texto y reglas fuertes |
| Grafito | `#5C5F57` | Texto secundario, bordes, dato faltante |
| Sello | `#B3261E` | Acento, dato crítico, acción destructiva |
| Yema | `#8F6400` | Advertencia, total incompleto |
| Verde dato | `#2C6A4C` | Confirmación y estado vigente |

**Tipografía.** Archivo (Omnibus-Type) para toda la interfaz del nutriólogo y
del administrador; Atkinson Hyperlegible (Braille Institute) para la zona del
paciente. Dos familias con motivos concretos: Archivo es una grotesca de
señalización latinoamericana con cifras compactas; Atkinson está dibujada para
baja visión.

**Boceto del constructor de menús**

```
┌ Etiqueta y báscula ─────────────────────────────────────────────────────┐
│ Menú semanal de Ana Gómez      [borrador · v4]              Guardar    │
├────────────────────────────────────┬───────────────────────────────────┤
│ Día 1   Día 2   Día 3   Día 4 ...  │  ETIQUETA NUTRIMENTAL             │
│                                    │  cálculo en vivo                  │
│ Desayuno                     3 plat│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │
│  Avena con leche             1 plat│  Energía            1,842 kcal    │
│    Avena, hojuelas            40 g │  Proteína               62.4 g    │
│    Leche entera              240 ml│  Lípidos                54.1 g    │
│  Plátano                      1 pza│  Hidratos              248.7 g    │
│                                    │  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │
│ Comida                       2 plat│  CRÍTICOS                         │
│  Sopa de verduras            1 plat│  Potasio        Sin dato  [!] 2   │
│  Pollo asado                 120 g │  Fósforo                820 mg    │
│                                    │  Sodio                1,410 mg    │
│ [+ Agregar alimento]  Ctrl K       │  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │
│                                    │  Total incompleto, faltan 2       │
│                                    │  Fuente: USDA FoodData Central    │
└────────────────────────────────────┴───────────────────────────────────┘
```

**Por qué la recomiendo.** El panel nutrimental es el elemento memorable que
pide el agente, y aquí no es una tarjeta con gráficas: es la etiqueta que el
nutriólogo ya sabe leer. Resuelve el requisito de `null ≠ 0` y "total
incompleto" con forma, no solo con color. Funciona igual de bien densa en
escritorio y resumida en móvil. No cae en el cliché de menta y blanco ni en el
de crema con serif: el papel es neutro, la tipografía es de señalización y el
rojo tiene un origen (el sello de la etiqueta), no es un acento de moda.

### Dirección B, alternativa: "Hoja de laboratorio"

**Concepto.** La app se ve como un reporte clínico anotado: retícula de papel
milimétrico muy tenue, filas regladas, rangos de referencia en monoespaciada y
anotaciones en azul de bolígrafo. El constructor es una hoja de cálculo con
barras finas al margen. Transmite rigor, pero acerca el producto al mundo del
laboratorio más que al de la comida.

**Paleta.** Papel milimétrico `#EEF1F0`, grafito `#262B2E`, azul anotación
`#1F5FBF`, rojo fuera de rango `#A62B22`, ámbar pendiente `#8A5A00`.

**Tipografía.** IBM Plex Sans para la interfaz e IBM Plex Mono solo para rangos
y unidades.

**Boceto del constructor de menús**

```
┌ Hoja de laboratorio ────────────────────────────────────────────────────┐
│ MENÚ SEMANAL / ANA GÓMEZ            borrador        v4        guardar   │
├──────────────────────────────────────┬─────────────────────────────────┤
│ DÍA 1                                │  RESUMEN DEL DÍA                │
│                                      │  ┌───────────────────────────┐  │
│ 08:00  Desayuno                      │  │ kcal    1842  ████████░░  │  │
│   Avena, hojuelas          40 g      │  │ prot.     62  ███░░░░░░░  │  │
│   Leche entera            240 ml     │  │ pot.     null  ─────────  │  │
│   Plátano                  1 pza     │  └───────────────────────────┘  │
│                                      │  potasio      sin dato   [2]    │
│ 14:00  Comida                        │  fósforo      820 mg            │
│   Sopa de verduras          1 plat   │  sodio       1410 mg            │
│   Pollo asado              120 g     │  ─────────────────────────────  │
│                                      │  incompleto: faltan 2 alimentos │
│ + agregar alimento          ⌘K       │  fuente USDA / dataset / versión│
└──────────────────────────────────────┴─────────────────────────────────┘
```

**Por qué no la recomiendo.** Es coherente y distinguible, pero el papel
milimétrico y la monoespaciada empujan la percepción hacia "sistema de
laboratorio", justo el azul clínico frío que el agente pide evitar. Además, la
retícula fina se acerca a la maquetación de periódico con líneas finas que
también está en la lista de señales. La guardo como referencia para las tablas
de laboratorio, donde su lenguaje sí aporta.

---

## 3. Dirección recomendada, "Etiqueta y báscula"

### 3.1 Paleta y tokens

**Paleta base (6).**

| Nombre | Hex | Papel |
| --- | --- | --- |
| Papel de etiqueta | `#F2F3EF` | Superficie base |
| Tinta | `#1C1C19` | Texto principal, reglas fuertes, botón primario |
| Grafito | `#5C5F57` | Texto secundario, bordes, dato faltante |
| Sello | `#B3261E` | Acento vivo, dato fuera de rango, acción destructiva |
| Yema | `#8F6400` | Advertencia, total incompleto, cálculo desactualizado |
| Verde dato | `#2C6A4C` | Confirmación, vínculo activo, dato completo |

**Tokens semánticos.** Se implementan como variables CSS en `globals.css` y se
consumen desde el sistema de estilos. Los valores de contraste se verifican en
la puerta 0b; el objetivo es AA en toda la app y AAA en la zona del paciente.

| Token | Valor base | Notas |
| --- | --- | --- |
| `--superficie` | Papel `#F2F3EF` | Fondo principal |
| `--superficie-alta` | `#FAFAF7` | Formularios y filas alternas, sin sombra |
| `--superficie-inversa` | Tinta `#1C1C19` | Barra superior, botón primario |
| `--texto` | Tinta `#1C1C19` | Nunca gris para texto que importa |
| `--texto-suave` | Grafito `#5C5F57` | Metadatos y ayudas |
| `--borde` | `#C9CCC3` | Separadores de 1 px |
| `--borde-fuerte` | Tinta `#1C1C19` | Regla de sección de 2 px |
| `--acento` | Sello `#B3261E` | Foco, indicador de cálculo vivo, pestaña activa |
| `--exito` | Verde dato `#2C6A4C` | Siempre con icono y texto |
| `--advertencia` | Yema `#8F6400` | Siempre con icono y texto |
| `--peligro` | `#8C1D17` | Acciones irreversibles; distinto de `--acento` |
| `--info` | `#2B5D87` | Aviso de apoyo a la decisión, enlaces de ayuda |
| `--dato-faltante` | Grafito + trama diagonal | "Sin dato" no usa color solo |
| `--total-incompleto` | Yema + borde discontinuo | "Total incompleto", con conteo |

Reglas de color:

- El rojo no decora. Marca foco, el indicador de cálculo vivo, datos fuera de
  rango y acciones destructivas. Nunca titulares ni fondos grandes.
- El verde solo confirma un estado que el texto ya dice.
- El ámbar solo advierte algo que el texto explica.
- El grafito nunca sustituye a la tinta en texto que hay que leer.
- Sin degradados, sin vidrio esmerilado, sin sombras de tarjeta. La única
  sombra es la de las capas emergentes (diálogo, menú, panel móvil), con borde
  de 1 px y desplazamiento duro de 4 px, como una etiqueta pegada.
- Sin modo oscuro en la Fase 1. Se deja la arquitectura de tokens lista, pero
  no se promete una variante que no se va a probar.

### 3.2 Tipografía

**Familias.**

- **Archivo** (variable, 400/500/600/700): interfaz del nutriólogo y del
  administrador, titulares, tablas y cifras. Grotesca de señalización, con
  acentos y `ñ` completos, y cifras tabulares.
- **Atkinson Hyperlegible** (400/700): zona del paciente y textos largos de
  lectura. Diseñada para baja visión; se justifica por el público, no por
  gusto.

Carga con `next/font/google` (autoalojadas en el build), `display: swap`,
`preload` solo de la familia que usa el layout correspondiente, y `size-adjust`
para evitar salto de maquetación.

**Escala.**

| Token | Tamaño/interlineado | Peso | Uso |
| --- | --- | --- | --- |
| `--t-display` | 40/44 (48/52 en escritorio) | 600 | Landing y estados de cuenta |
| `--t-h1` | 30/36 | 600 | Título de página |
| `--t-h2` | 22/28 | 600 | Sección |
| `--t-h3` | 17/24 | 600 | Subsección, nombre de comida |
| `--t-body` | 16/26 | 400 | Texto del nutriólogo |
| `--t-body-paciente` | 18/30 | 400 | Texto del paciente, mínimo |
| `--t-small` | 14/20 | 400 | Ayuda, metadatos |
| `--t-micro` | 12/16 | 500 | Unidades y fuente, en minúscula |
| `--t-num` | 15/20 | 500 | Tablas y panel; `tabular-nums` |
| `--t-num-lg` | 24/28 | 600 | Totales del panel; `tabular-nums` |

Reglas:

- Cifras tabulares (`font-variant-numeric: tabular-nums`) en todo dato
  numérico: panel, tablas, laboratorios, antropometría y totales.
- Unidades en `--t-micro`, pegadas al número, sin separar el valor de su
  unidad.
- Línea de 60 a 72 caracteres en prosa; 48 a 56 en la zona del paciente.
- Sin etiquetas en mayúsculas con tracking sobre cada título. Los nombres de
  grupo del panel pueden ir en mayúscula de etiqueta impresa, sin tracking y
  con regla gruesa; se usan una sola vez por panel.
- Sin monoespaciada decorativa. Si se necesita una cifra de laboratorio
  alineada, se usa `tabular-nums` de Archivo.

### 3.3 Forma, densidad y espaciado

- Base de 4 px. Escala: 4, 8, 12, 16, 24, 32, 48, 64.
- Contenedores planos con **una regla superior de 4 px** en el panel de
  cálculo y reglas de 2 px entre secciones. Nada de muros de tarjetas.
- Radios: 0 en tablas y en el panel; 4 px en campos, botones e insignias; 8 px
  solo en diálogos. El contraste de radios evita el kit SaaS uniforme.
- Altura de fila de tabla en escritorio: 40 px; fila de lista del paciente:
  56 px. Área táctil mínima: 44 × 44 px.
- Ancho de contenido del nutriólogo: 1,280 px máximo, con panel lateral de
  360 px; el constructor usa todo el ancho disponible.
- Sin texturas de fondo en el contenido. La retícula solo aparece en el panel
  del constructor, como las líneas de una etiqueta.
- Iconos: trazo de 1.5 px, solo para estados (advertencia, información,
  confirmación), siempre acompañados de texto. No hay iconos decorativos en
  cada título ni emojis.

### 3.4 Armazón del nutriólogo (escritorio)

```
┌──────────────────────────────────────────────────────────────────────────┐
│ NutriSmart    Pacientes / Ana Gómez                       [cuenta]       │
├────────────────────┬─────────────────────────────────────────────────────┤
│ inicio             │  Ana Gómez                              [activo]    │
│ pacientes      ●   │  34 años, vínculo desde 12 mar 2026                 │
│ menús              │  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │
│ alimentos          │  Datos   Antropometría   Laboratorios   Menús       │
│ invitaciones       │  ─────────────────────────────────────────────────  │
│ configuración      │                                                     │
│                    │  Último registro           Último laboratorio       │
│                    │  12 oct 2026               03 oct 2026              │
│                    │  68.4 kg                   7 resultados             │
│                    │  IMC 24.1                  Sin marcas de referencia │
│                    │                                                     │
│                    │  [Registrar antropometría]  [Registrar laboratorio] │
└────────────────────┴─────────────────────────────────────────────────────┘
```

- Menú lateral de 232 px, fijo, con la sección activa marcada por una regla de
  4 px y texto en tinta; no por una píldora de color.
- Encabezado de página con ruta, título, estado y acciones primarias a la
  derecha. Una sola acción primaria por vista.
- Las tablas ocupan el ancho, con encabezado fijo, búsqueda, orden y paginación
  visibles. Sin tarjetas por fila.
- Teclado: `/` enfoca la búsqueda, flechas mueven la selección, `Enter` abre,
  `Esc` cierra. Los atajos se documentan en una hoja de ayuda accesible con
  `?`.

### 3.5 Constructor de menús (el elemento memorable)

Tres zonas en escritorio:

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ Menú semanal de Ana Gómez      borrador · v4            Guardar   Calcular  │
├───────────────────┬──────────────────────────────────────┬───────────────────┤
│ DÍAS              │ DÍA 1                                │ ETIQUETA          │
│ 1 2 3 4 5 6 7     │                                      │ en vivo           │
│                   │ Desayuno                   3 platillos│ ━━━━━━━━━━━━━━━━━ │
│                   │  Avena con leche          1 platillo │ Energía  1,842 kcal│
│                   │    Avena, hojuelas            40 g   │ Proteína     62.4 g│
│                   │    Leche entera              240 ml  │ Lípidos      54.1 g│
│                   │  Plátano                      1 pieza│ Hidratos    248.7 g│
│                   │                                      │ ━━━━━━━━━━━━━━━━━ │
│                   │ Comida                     2 platillos│ CRÍTICOS          │
│                   │  Sopa de verduras          1 platillo │ Potasio  Sin dato │
│                   │  Pollo asado                 120 g   │ Fósforo      820 mg│
│                   │                                      │ Sodio      1,410 mg│
│                   │ [+ Agregar alimento]        Ctrl K   │ ━━━━━━━━━━━━━━━━━ │
│                   │                                      │ Total incompleto  │
│                   │                                      │ faltan 2 alimentos│
│                   │                                      │ Fuente: USDA ...  │
└───────────────────┴──────────────────────────────────────┴───────────────────┘
```

- **Estructura:** días (1 a 7), comidas y platillos. Jerarquía visible por
  sangría y reglas, no por tarjetas anidadas.
- **Búsqueda de alimentos:** campo persistente; al teclear filtra con
  `debounce`, `Enter` agrega y deja el cursor en el peso; `Esc` cancela.
  Atajos para duplicar (`Ctrl D`), mover (`Alt ↑/↓`), quitar (`Supr`) y
  deshacer local (`Ctrl Z`). Se muestran en la hoja de ayuda, no como ruido
  permanente.
- **Panel:** 360 px, `position: sticky`, independiente del scroll de la
  estructura. En móvil se convierte en una barra inferior con los cinco datos
  críticos y se expande a hoja completa.
- **Cálculo:** `POST /calculos/preview` con `debounce` de 350 ms, cancelación
  de la petición anterior y `aria-live="polite"` en el resumen de totales. El
  panel muestra un estado "calculando" discreto, sin bloquear la edición.
- **Datos faltantes:** cada fila con `null` dice "Sin dato" con icono y trama.
  Si un total crítico depende de un alimento sin dato, la regla superior del
  panel se vuelve discontinua, aparece "Total incompleto, faltan N alimentos" y
  el enlace lleva a las filas concretas.
- **Jerarquía del panel:** energía y macronutrientes; después potasio, fósforo
  y sodio; después lípidos, vitaminas, minerales y otros, colapsados. Nunca se
  muestran metas, semáforos ni categorías clínicas que no entregue la API.
- **Ciclo de vida:** `borrador`, `calculado`, `archivado`. Cualquier edición
  vuelve a borrador y muestra "Cálculo desactualizado"; "Asignar menú" se
  desactiva hasta recalcular. El `409` por versión explica qué cambió y ofrece
  recargar sin perder el borrador local.
- **Ajustes manuales:** se edita el total en su propia celda, el valor original
  queda visible tachado o como referencia, y el motivo es obligatorio. El
  historial se abre en una lista, no en un modal que tape el contexto.
- **Aviso de apoyo a la decisión:** una línea al pie del panel y una en el
  detalle del menú. No se repite en cada pantalla.
- **Fuente y unidad:** cada valor lleva su unidad; al pie se muestran las
  fuentes del cálculo (tipo, dataset y versión que entrega la API). Si hay
  varias fuentes, se listan y se puede consultar la fuente de cada alimento.

### 3.6 Detalle de paciente

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ Pacientes / Ana Gómez                                              [cuenta]  │
├────────────────────┬─────────────────────────────────────────────────────────┤
│ inicio             │ Ana Gómez                                    [activo]   │
│ pacientes      ●   │ 34 años, vínculo desde 12 mar 2026                      │
│ menús              │ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │
│ alimentos          │ Datos   Antropometría   Laboratorios   Menús            │
│ invitaciones       │ ─────────────────────────────────────────────────────── │
│ configuración      │                                                         │
│                    │ Antropometría                                           │
│                    │ [Registrar registro]                                    │
│                    │ ┌──────────┬────────┬───────┬────────┬──────┬─────────┐ │
│                    │ │ Fecha    │ Peso   │ Talla │ Cintura│ IMC  │ Acciones│ │
│                    │ ├──────────┼────────┼───────┼────────┼──────┼─────────┤ │
│                    │ │ 12 oct 26│ 68.4 kg│ 168 cm│ 82 cm  │ 24.1 │ Editar  │ │
│                    │ │ 14 sep 26│ 69.1 kg│ 168 cm│ Sin dato│ 24.5│ Editar  │ │
│                    │ └──────────┴────────┴───────┴────────┴──────┴─────────┘ │
│                    │ El IMC lo calcula el backend. No se agregan categorías.  │
└────────────────────┴─────────────────────────────────────────────────────────┘
```

- Pestañas con subrayado de 2 px y `aria-selected`; no píldoras.
- Laboratorios: formulario con forma de reporte, fecha y notas arriba, una
  fila por resultado. La unidad del analito es de solo lectura, junto al campo.
  Un valor imposible (`422`) conserva lo escrito y señala el campo. La marca
  "fuera de referencia" solo aparece si la API la entrega; si los rangos vienen
  vacíos, no se muestra la columna ni una marca vacía.
- Tabla cronológica filtrable por analito; el encabezado se mantiene fijo y
  las fechas se formatean con `Intl` (`es-MX`).
- Bajas lógicas con un diálogo que dice qué deja de mostrarse ("Este registro
  dejará de aparecer en el historial"), no "¿Estás seguro?".

### 3.7 Inicio del paciente (móvil, 360 px)

```
┌────────────────────────────────┐
│ NutriSmart            [cuenta] │
│                                │
│ Hola, Ana                      │
│                                │
│ Tu siguiente comida            │
│ Desayuno, hoy                  │
│ ┌────────────────────────────┐ │
│ │ Avena con leche            │ │
│ │ Plátano                    │ │
│ │                            │ │
│ │ Ver el menú de hoy         │ │
│ └────────────────────────────┘ │
│                                │
│ Tus menús                      │
│ Semanal, desde el 27 oct       │
│ ┌────────────────────────────┐ │
│ │ Menú semanal               │ │
│ │ 27 oct al 2 nov            │ │
│ │ Abrir                      │ │
│ └────────────────────────────┘ │
│                                │
│ Tu profesional de nutrición                  │
│ Laura Méndez                   │
│ Vínculo activo                 │
│                                │
│ Inicio   Menús   Mi cuenta     │
└────────────────────────────────┘
```

- Letra base de 18 px, contraste AAA en texto y datos, botones de 48 px.
- Una tarea por pantalla. Sin catálogo, sin cálculos, sin notas internas.
- El detalle del menú lee el snapshot asignado: comidas, platillos,
  ingredientes y porciones. No hay edición. Un aviso breve explica que el plan
  es el que entregó su nutriólogo y no cambia si el profesional edita el
  original.
- "Mi nutriólogo" muestra el estado del vínculo, los consentimientos y la
  revocación. La consecuencia se escribe completa: "Tu nutriólogo dejará de ver
  tus datos. Los menús que ya te entregó seguirán disponibles."
- Si el vínculo está revocado, la persona sigue viendo lo entregado y la
  pantalla lo explica sin culparla.

### 3.8 Administración

- Bandeja de solicitudes con columnas: solicitante, cédula, fecha, estado,
  acciones. Aprobar y rechazar desde la fila; el rechazo abre un campo de
  motivo obligatorio en la misma bandeja, sin perder la posición.
- Suspender y reactivar explican la consecuencia en el botón: "Suspender
  acceso", "Reactivar acceso".
- Sin datos clínicos, sin accesos a pacientes, sin catálogo clínico más allá
  de los alimentos globales.

---

## 4. Principios

1. **La etiqueta manda.** El panel nutrimental es el único lugar donde el
   diseño alza la voz. Todo lo demás es silencioso y disciplinado.
2. **Una regla pesada por pantalla.** La estructura se lee por peso de línea y
   jerarquía tipográfica, no por cajas.
3. **El dato faltante tiene forma.** "Sin dato" es texto, icono y trama; un
   total incompleto es una regla discontinua con un conteo y un enlace.
4. **Densidad para el nutriólogo, calma para el paciente.** Misma paleta y
   misma tipografía, distinta escala, distinta velocidad, distinta cantidad de
   decisiones por pantalla.
5. **El rojo es clínico.** Solo focos, críticos y acciones irreversibles. Si el
   rojo aparece en un titular, está mal.
6. **El teclado es una herramienta de trabajo.** En el constructor, cada acción
   repetitiva tiene atajo y la búsqueda nunca exige el mouse.
7. **Nada de metas inventadas.** La interfaz muestra lo que calcula la API. No
   hay semáforos, límites ni categorías de IMC propios.
8. **La fuente es parte del dato.** Un número sin unidad y sin procedencia no
   se muestra.
9. **La acción conserva su nombre.** El botón "Asignar menú" produce "Menú
   asignado"; "Revocar acceso" produce "Acceso revocado".
10. **La interfaz no juzga.** Especialmente en la zona del paciente: informa,
    explica y deja decidir.

**Elemento memorable único:** el panel de cálculo con forma de etiqueta
nutrimental, con su regla de 4 px, cifras tabulares y la marca visible de total
incompleto. Se gasta ahí la audacia; el resto del producto se mantiene sobrio.

---

## 5. Movimiento

**Un solo momento orquestado.** La primera vez que llega un cálculo al panel,
el estado vacío (esqueleto con la forma exacta de la etiqueta) se sustituye por
las cifras reales en 200 ms: la regla superior se completa y los valores
aparecen sin deslizarse. Comunica "ya hay cálculo", no decora la entrada.

**Respuestas a acciones (siempre locales).**

- Agregar un ingrediente: la fila se inserta con un cambio de altura de 120 ms
  y el foco pasa al peso.
- Cambiar un peso: el total afectado marca un fondo yema de 300 ms y muestra
  el delta ("+12 mg") junto al valor por 3 s. El delta es texto, no solo color.
- Guardar: el botón muestra su propio progreso y conserva el ancho; no aparece
  un spinner global.
- Error: el mensaje entra con opacidad de 120 ms y el campo conserva el valor.
- `429`: cuenta regresiva visible en el propio formulario, sin bloquear el
  resto de la pantalla.
- `prefers-reduced-motion`: todas las transiciones se reducen a un cambio
  instantáneo de estado; no hay desplazamientos, ni conteos animados, ni
  parpadeos.

Sin animaciones de entrada por sección, sin hover en cada tarjeta, sin
transiciones decorativas entre páginas.

---

## 6. Voz y glosario

**Reglas.** Español de México, tuteo, oraciones en minúscula, verbos activos y
concretos. Una acción conserva su nombre en todo el flujo. Nada de "Enviar",
"Procesar", "OK" ni "¿Estás seguro?".

| Acción | Texto de la acción | Resultado |
| --- | --- | --- |
| Entrar | Iniciar sesión | Sesión iniciada |
| Crear cuenta de nutriólogo | Solicitar acceso | Solicitud recibida |
| Recuperar acceso | Recuperar contraseña | Revisa tu correo |
| Cambiar contraseña | Restablecer contraseña | Contraseña actualizada |
| Guardar datos de contacto | Guardar cambios | Cambios guardados |
| Pedir cambio de nombre o cédula | Solicitar cambio | Solicitud enviada |
| Invitar | Invitar paciente | Invitación enviada |
| Cancelar invitación | Cancelar invitación | Invitación cancelada |
| Aceptar vínculo | Aceptar vínculo | Vínculo activo |
| Quitar acceso del nutriólogo | Revocar acceso | Acceso revocado |
| Agregar alimento | Agregar alimento | Alimento agregado |
| Calcular | Calcular menú | Menú calculado |
| Recalcular tras editar | Recalcular menú | Cálculo actualizado |
| Ajustar un total | Guardar ajuste | Ajuste guardado |
| Asignar a paciente | Asignar menú | Menú asignado |
| Archivar | Archivar menú | Menú archivado |
| Laboratorio | Registrar laboratorio | Laboratorio registrado |
| Antropometría | Registrar antropometría | Registro guardado |
| Aprobar alta | Aprobar solicitud | Cuenta aprobada |
| Rechazar alta | Rechazar solicitud | Solicitud rechazada |
| Suspender | Suspender acceso | Acceso suspendido |
| Reactivar | Reactivar acceso | Acceso reactivado |

**Términos.**

- **Paciente:** la persona vinculada. No "usuario" ni "cliente".
- **Nutriólogo:** el profesional. En la zona del paciente se usa el nombre
  propio ("Tu profesional de nutrición, Laura Méndez").
- **Vínculo:** relación activa entre nutriólogo y paciente. Estados: activo,
  revocado, pendiente.
- **Menú:** el conjunto de días, comidas y platillos.
- **Comida:** desayuno, comida, cena u otra que defina el nutriólogo.
- **Platillo:** agrupación dentro de una comida.
- **Ingrediente:** alimento con peso en gramos.
- **Porción:** cantidad sugerida con su unidad y pesos bruto y neto.
- **Sin dato:** valor `null`; nunca se presenta como 0.
- **Total incompleto:** total que depende de alimentos con `null` en un
  nutrimento crítico; siempre indica cuántos faltan.
- **Cálculo desactualizado:** el menú cambió después de calcularse.
- **Fuente:** procedencia del dato (tipo, dataset, versión).
- **Aviso de apoyo a la decisión:** una línea que recuerda que el cálculo no
  sustituye el juicio clínico.

**Errores.** Dicen qué pasó y cómo corregirlo, en la voz de la interfaz, sin
disculpas. Ejemplos: "El correo o la contraseña no coinciden. Vuelve a
intentarlo." / "Este valor está fuera del rango posible. Revisa la unidad
(mg)." / "El menú cambió en otra pestaña. Recarga para continuar; tu borrador
se conserva."

---

## 7. Autocrítica contra las señales de página "vibecodeada"

| Señal de la lista | ¿Cae el plan? | Qué se hizo |
| --- | --- | --- |
| Crema con serif y terracota; casi negro con un acento ácido o bermellón | No | Papel neutro, tinta, sin serif y sin acento ácido. El rojo es semántico y tiene origen en la etiqueta. |
| Periódico con líneas finas y cero radio | No | Mezcla deliberada: reglas de 4 px y 2 px para estructura, 1 px para separadores, radio de 4 px en controles. No hay retícula editorial de fondo. |
| Kit SaaS: tarjetas idénticas, misma sombra, degradados, héroe centrado, vidrio | No | No hay rejillas de tarjetas en las vistas de datos. Las superficies son planas; la única sombra es de capas emergentes. |
| Mayúsculas con tracking, cadenas con puntos medios, `PALABRA — fragmento`, flechas al final, mono para microetiquetas | No | Microtexto en minúscula. Sin cadenas con puntos medios. Sin flechas decorativas. Sin monoespaciada. |
| Titular con una sola palabra en cursiva o color | No | Los titulares son completos y en tinta; el color no resalta palabras aisladas. |
| Números 01/02/03 donde no hay secuencia | No | Solo se numeran los días 1 a 7 y los pasos reales de un formulario. |
| Animación de entrada en cada sección y hover en cada tarjeta | No | Un solo momento orquestado y respuestas locales a acciones. Nada de entrada por sección. |
| Emojis como iconos, textos de relleno, testimonios, cifras o logos inventados | No | Sin emojis. En la landing no hay testimonios, métricas ni logos; se muestra el producto real. |
| shadcn/ui con apariencia por defecto | No | Se usan primitivas accesibles sin estilo y se reestilizan con los tokens; nada de apariencia por defecto. |

**Revisión adicional.** Si este diseño sirviera para cualquier SaaS, estaría
mal. Lo que lo ata al dominio es concreto: el panel es una etiqueta con grupos
nutrimentales, las cifras son tabulares porque se comparan, el total
incompleto existe porque la ausencia de un dato cambia la decisión clínica, y
la zona del paciente usa una tipografía de baja visión porque su público la
necesita. Si se quita el panel, la app podría ser otro producto; por eso el
esfuerzo visual se concentra ahí.

---

## 8. Decisiones pendientes de aprobación

1. **Dirección.** Se recomienda A, "Etiqueta y báscula". ¿Se aprueba para pasar
   a los fundamentos de la Fase 0b?
2. **Tipografías.** Archivo y Atkinson Hyperlegible, ambas autoalojadas con
   `next/font`. ¿Hay alguna restricción de licencia o de marca?
3. **Modo oscuro.** Se propone no incluirlo en la Fase 1. ¿De acuerdo?
4. **Acento rojo.** Se usa como acento de foco y cálculo vivo, además de
   peligro/crítico. Si se prefiere un acento no clínico, la alternativa es
   tinta con un subrayado yema, pero pierde el vínculo con la etiqueta.
5. **Landing.** Sin cifras, testimonios ni logos inventados; solo qué es, para
   quién, el panel real y las acciones de entrar y solicitar acceso.

**Puerta 0.** Dirección A aprobada el 03-11-2026. A partir de aquí se
construyeron los fundamentos de la Fase 0b.

---

## 9. Implementación de la Fase 0b

### Fundamento

- Tokens en `app/globals.css`, con variables CSS para paleta, semántica,
  tipografía, espaciado, radios y sombras. La integración con Tailwind v4 se
  hace con `@theme inline`.
- Fuentes autoalojadas con `next/font`: Archivo (variable) y Atkinson
  Hyperlegible (400 y 700). `lang="es-MX"` y `color-scheme: light`.
- Sin modo oscuro en la Fase 1, tal como se aprobó.
- Sin dependencias nuevas para los componentes. El diálogo usa el elemento
  nativo `<dialog>`, que aporta trampa de foco y `Esc`; las pestañas y los
  toasts son componentes propios y accesibles.

### Componentes

En `components/ui/`:

| Componente | Notas |
| --- | --- |
| `Boton` | Variantes primario, secundario, terciario y peligro; tamaños; carga; ancho completo. |
| `Campo`, `CampoArea`, `CampoSelector` | Etiqueta visible, ayuda, error asociado, unidades, `aria-invalid`, `inputmode` y `autocomplete` heredados del input. |
| `Casilla` | Nativa, sin marcar por defecto, con descripción asociada. |
| `Aviso` | Info, éxito, advertencia, peligro y clínico; icono y texto. |
| `InsigniaEstado` | Estados de vínculo, cuenta y menú; el estado incompleto usa borde discontinuo. |
| `ValorNutrimental` | `null` como "Sin dato" con trama; `0` como cero; cifras tabulares. |
| `BarraNutrimento` | Proporción provista por quien la usa; no representa metas ni límites. |
| `Pestanas` | Teclado con flechas, Inicio y Fin; paneles con `aria-labelledby`. |
| `TablaPaginada` | Encabezado, carga con esqueleto, vacío, paginación accesible. |
| `Dialogo` | `<dialog>` nativo, centrado, con acciones y descripción de consecuencia. |
| `ProveedorToasts` / `useToasts` | Avisos temporales con tono, cierre y auto-cierre. |
| `Esqueleto`, `EstadoVacio` | Forma real del contenido y estado vacío con acción. |

### Revisión de capturas y correcciones

La página `/dev/estilos` se revisó a 1280 y 360 px. Después de mirar las
capturas se corrigió:

- El diálogo aparecía arriba a la izquierda porque el preflight de Tailwind
  reinicia `margin`. Se restauró `margin: auto` y se añadió altura máxima con
  desplazamiento.
- El selector mostraba la primera opción en lugar del marcador "Elige un
  grupo". Ahora el valor inicial es vacío cuando no se pasa uno controlado.
- La tabla de 360 px desbordaba y cortaba la columna "Vínculo". En móvil se
  reducen el relleno y el `white-space` del encabezado; la tabla cabe y, si
  crece, el contenedor permite desplazamiento horizontal.
- La tabla en carga decía "Sin registros". Ahora dice "Cargando registros" y
  no muestra un conteo de páginas falso.
- La marca de "Sin dato" parecía una casilla vacía. Se cambió a una trama
  diagonal más legible, siempre acompañada del texto.
- El indicador de desarrollo de Next.js solo aparece con `next dev`; no forma
  parte del producto ni del build de producción.
- En 360 px las pestañas no cabían y "Menús" quedaba cortada. Ahora pasan a
  una cuadrícula de dos columnas, sin desplazamiento horizontal, y la activa se
  rellena con tinta. La navegación por teclado se conserva.

### Comprobaciones

- `npx tsc --noEmit` limpio.
- `npm run lint` limpio.
- `npm run build` limpio, con `instant = false` en el layout del detalle de
  paciente para cumplir la prerenderización de Next 16.
- Playwright: sin errores de consola, fuentes cargadas, sin desbordamiento
  horizontal a 360 ni 1280, diálogo abierto y toast visible en ambos tamaños.
- Capturas en `docs/capturas/`: `0b-estilos-1280.png`,
  `0b-estilos-360.png`, `0b-pestanas-*.png`, `0b-dialogo-*.png` y
  `0b-toast-*.png`.

### Pendiente para la Fase 1

- Generar tipos desde `openapi.json` y montar el cliente único de API.
- Implementar la sesión con cookies `httpOnly` y `proxy.ts`.
- Playwright con `@playwright/test` y axe; por ahora las capturas se hicieron
  con el CLI de Playwright sin agregar la dependencia al proyecto.
- Contenido real de las vistas; `/dev/estilos` no se publica en producción.

---

## 10. Implementación del acceso (base de Fase 1)

### Estructura

- Dos columnas en escritorio: marca y mensaje a la izquierda; formulario a la
  derecha. La columna izquierda usa tinta y una etiqueta nutrimental
  ilustrativa con la nota "Total incompleto"; no presenta metas ni valores
  clínicos.
- A ≤860 px pasa a una columna: se conserva el mensaje de marca, se oculta la
  etiqueta y el formulario queda a ancho completo con relleno de 24 px.
- El formulario tiene correo y contraseña con etiquetas visibles, `autocomplete`
  correcto, error anunciado a nivel de formulario y botón de ancho completo.
- El error de credenciales no confirma si el correo existe. Los 429 muestran
  una cuenta regresiva visible y deshabilitan el envío hasta que termina.
- Enlaces secundarios: recuperación de contraseña, registro de nutriólogo y
  canje de invitación de paciente.

### Sesión

- El acceso se envía al Route Handler del frontend; la respuesta del backend
  con tokens se convierte en cookies `httpOnly`. La pantalla no ve ni guarda
  tokens.
- Al terminar, se navega al destino seguro solicitado o al inicio del rol.
- La barra de sesión muestra el correo y permite cerrar sesión; el cierre
  borra ambas cookies y vuelve a `/login`.

### Revisión

- Capturas a 360 y 1280 px en `docs/capturas/1-login-360.png` y
  `1-login-1280.png`.
- Axe no reporta hallazgos graves en la pantalla de acceso.
- El indicador de desarrollo de Next.js no se publica en producción; las
  capturas se tomaron en desarrollo.

### Pendiente de diseño

- Registro de nutriólogo, estado pendiente de aprobación y recuperación de
  contraseña.
- Mensajes específicos para cuenta suspendida/rechazada y para expiración de
  sesión durante una acción.
- Revisar si la etiqueta ilustrativa debe reaparecer en móvil en formato
  compacto, hoy se oculta para no competir con el formulario.
