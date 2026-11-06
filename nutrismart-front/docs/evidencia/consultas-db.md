# Verificación directa en PostgreSQL

Ejecutado el 2026-11-05 después de `npx playwright test e2e/flujos-reales.spec.ts`.

## Menús calculados y versiones

```sql
select nombre, estado, version, calculado_version,
       jsonb_array_length(estructura->'dias') as dias
from menus where nombre like 'Menú E2E%'
order by creado_en desc limit 3;
```

Resultado: tres menús en `calculado`, `version = calculado_version = 3`,
un día. El cálculo está vigente en la base, no solo en la UI.

## Snapshot inmutable de la asignación

```sql
select m.nombre, a.fecha_inicio, a.snapshot->>'version' as snapshot_version,
       a.snapshot->'totales_efectivos'->>'energia_kcal' as energia
from asignaciones_menu a join menus m on m.id = a.menu_id
order by a.asignado_en desc limit 3;
```

Resultado: `snapshot_version = 2` y `energia = 583.5` para los tres menús,
aunque el menú original ya está en versión 3 y con otro peso. La e2e comprueba
además que `peso_g` sigue en 150 y no en 200 dentro del snapshot.

## Laboratorio y resultados

```sql
select l.fecha, l.notas, count(r.id) as resultados
from laboratorios l
left join resultados_laboratorio r on r.laboratorio_id = l.id
where l.notas like 'Estudio E2E%'
group by l.id order by l.creado_en desc limit 3;
```

Resultado: estudios con un resultado persistido cada uno.

## Vínculo y consentimiento

```sql
select u.correo, p.estado_vinculo, count(c.id) as consentimientos
from usuarios u
join pacientes p on p.usuario_id = u.id
left join consentimientos c on c.paciente_id = p.id
where u.correo like 'paciente.e2e.%'
group by u.correo, p.estado_vinculo
order by u.correo desc limit 3;
```

Resultado: `estado_vinculo = revocado` después de la revocación, con un
consentimiento aceptado registrado. La revocación del vínculo no borra el
consentimiento histórico; esa es la semántica actual.

## Nota de limpieza

Estas corridas dejan cuentas y datos ficticios con identificadores únicos
(`*E2E*`, `paciente.e2e.*@example.com`). No se usan cuentas reales.
