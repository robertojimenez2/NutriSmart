# Autocrítica de evidencia visual

Capturas: `docs/evidencia/capturas/` a 360, 768 y 1280 px, generadas con
`npx playwright test e2e/capturas.spec.ts` sobre `next build && next start`.

## Lo que funciona

- Login sobrio: una sola tarjeta, sin panel decorativo, foco en correo,
  contraseña y entrar. A 360 no hay desbordamiento horizontal.
- Constructor a 1280: árbol de menú a la izquierda y etiqueta en vivo a la
  derecha; el cálculo se lee sin competir con la edición. La jerarquía
  día → comida → platillo → ingrediente se entiende.
- Constructor a 360: una sola columna, primero edición y después etiqueta;
  acciones al alcance del pulgar y sin tablas anchas.
- Laboratorio: nombre y clave del analito ahora se apilan; la cronología
  distingue “Este estudio”.
- Administración: filtros alineados a la izquierda y tarjetas en rejilla.
- Rojo reservado a peligro/sello clínico; acento y foco ya no son rojos.
- La insignia “1 Insight” es el contador de advertencias del preview, no el
  overlay de desarrollo; las capturas se hicieron en producción y el overlay
  desapareció.

## Hallazgos y correcciones

- Tabla de laboratorio concatenaba nombre y clave (`Glucosa séricaglucosa_serica`).
  Corregido con `.tabla th > span { display: block; }`.
- Formularios de filtro se centraban por combinar `.formulario` y
  `.formulario__acciones`. Se separó a `.filtros` en pacientes, catálogo y
  administración.
- SHA-256 del aviso desbordaba a 360 px. Se añadió `overflow-wrap: anywhere`
  a `.t-micro`.
- Botón “Quitar comida” deshabilitado ya no conserva el rojo de peligro: se
  muestra neutro con borde. Los controles deshabilitados están exentos de
  contraste WCAG, pero se evitó que el rojo sugiera una acción disponible.
- El header móvil parte el nombre de la cuenta en varias líneas cuando el
  correo es largo; no rompe el layout, pero puede recortarse el correo.
- Los nombres de menú de prueba son largos y fuerzan varias líneas; con datos
  reales el impacto es menor.

## Pendiente de validar manualmente con lector de pantalla

- Reordenar comidas e ingredientes anuncia el cambio por `aria-live` en el
  panel, pero no se mueve el foco al nuevo lugar. Una mejora futura es enfocar
  el control movido después de reordenar.
