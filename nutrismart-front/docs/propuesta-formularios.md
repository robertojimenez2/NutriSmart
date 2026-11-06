# Propuesta de formularios y combobox para la Fase 2

Esta propuesta no instala dependencias todavía. El objetivo es decidir con qué
se construyen los formularios de acceso, perfil, administración y después los
formularios clínicos y el constructor de menús.

## Principio

La biblioteca propia de `components/ui/` ya cubre campo, área, selector,
casilla, aviso y botón. No se cambia esa base: cualquier dependencia nueva debe
aportar estado de formulario, validación o interacción compleja, no apariencia.
El backend sigue siendo la autoridad de validación y los tipos se derivan del
OpenAPI.

## Formularios

| Opción | Ventajas | Costos | Cuándo usarla |
| --- | --- | --- | --- |
| React controlado + componentes propios | Cero dependencias, control total, encaja con el diseño actual | Mucho código repetido en formularios grandes, manejo manual de errores por campo y de arreglos dinámicos | Fase 2: login, registro, recuperación, perfil y solicitudes |
| `react-hook-form` | Poco re-render, errores por campo, arreglos dinámicos (`useFieldArray`), buen soporte de teclado y `aria-invalid` | Una dependencia y una API que hay que enseñar | Fase 5 en adelante: laboratorios con varios resultados, antropometría y menús |
| TanStack Form | Tipado fuerte y composición explícita | Comunidad y ecosistema menores; más decisiones de arquitectura | Solo si `react-hook-form` no cubre un caso concreto |
| Formularios nativos con `FormData` y Server Actions | Menos JavaScript, buen funcionamiento sin hidratación | La sesión y el BFF ya usan Route Handlers; mezclar dos caminos complica el refresco y los errores 429 | No se recomienda en esta fase |

**Recomendación.** Mantener React controlado y los componentes propios hasta
terminar la Fase 4. Antes de la Fase 5, evaluar `react-hook-form` para los
formularios clínicos con listas variables; no añadir `zod` en el cliente salvo
que se necesite validación compartida entre varios formularios. Las reglas
clínicas y los límites viven en FastAPI y no se duplican.

Si se adopta `react-hook-form`, se usa sin su estilo por defecto: los campos
siguen siendo `Campo`, `CampoArea` y `CampoSelector`, con `register` o
`Controller` según el control.

## Combobox y búsqueda al teclear

Los casos reales son: buscar alimentos en el constructor de menús, elegir un
paciente con vínculo activo y filtrar analitos. Todos necesitan teclado,
lector de pantalla, estados de carga, vacío y error, y respuestas que llegan
fuera de orden.

| Opción | Ventajas | Costos |
| --- | --- | --- |
| Listbox propio sobre el campo de búsqueda | Cero dependencias, control visual total | Hay que implementar y probar `aria-activedescendant`, flechas, Inicio/Fin, Escape, foco, anuncio de resultados y cancelación |
| `downshift` | Headless, enfocado en combobox accesible, controla resaltado y teclado; deja el marcado y el estilo | Dependencia pequeña; hay que integrar el estado de carga y cancelación |
| `cmdk` | Muy cómodo para paletas de comandos y búsqueda difusa | Su modelo encaja mejor con comandos que con un combobox de formulario con valor seleccionado |
| `react-aria-components` | Accesibilidad muy completa, `ComboBox` y `ListBox` incluidos | Paquete más grande y un modelo de componentes distinto al actual |
| Radix Popover + lista propia | Buena base de posicionamiento y foco | Radix no resuelve por sí solo el patrón combobox completo |

**Recomendación.** Para el constructor de menús y la elección de pacientes,
adoptar `downshift` cuando empiece la Fase 5/7 y construir el combobox como un
componente propio `Buscador` en `components/ui/`. Para filtros simples de una
lista corta (por ejemplo, grupo de alimento o analito) usar el `CampoSelector`
nativo ya existente.

Reglas del componente `Buscador`:

- La búsqueda se dispara al teclear con retardo de 250 a 300 ms y cancela la
  petición anterior con `AbortController`.
- `Enter` selecciona la opción resaltada; si no hay opción, no envía el
  formulario.
- La lista anuncia el número de resultados con `aria-live="polite"` y cada
  opción muestra su identificador secundario (grupo, unidad o correo), sin
  datos clínicos innecesarios.
- `null` o sin resultados se muestra como "Sin resultados", nunca como una
  lista vacía sin explicación.
- El valor seleccionado se guarda como ID; el texto visible no se usa como
  llave.
- Los errores de red se muestran dentro del combobox y no borran lo escrito.

## Plan de adopción

1. Fase 2: sin dependencias nuevas. Formularios controlados y componentes
   propios.
2. Fase 4: medir cuánto código se repite en consentimiento, datos del paciente
   y perfil. Si el costo es bajo, seguir sin dependencias.
3. Antes de la Fase 5: instalar `react-hook-form` solo si los formularios con
   arreglos lo justifican; registrar la decisión en `agents.md` §13 y
   `AGENTS.md`.
4. Antes de la Fase 7: instalar `downshift` y crear `Buscador` con pruebas de
   teclado, lector de pantalla y cancelación de peticiones.

## Criterios de aceptación para cualquier adopción

- No cambia la apariencia por defecto ni introduce un tema paralelo.
- No duplica reglas de negocio ni límites clínicos.
- Funciona con teclado, axe sin hallazgos graves y a 360 px.
- No guarda tokens ni datos de pacientes fuera de la vista actual.
- Se puede retirar sin reescribir las pantallas que no lo usan.
