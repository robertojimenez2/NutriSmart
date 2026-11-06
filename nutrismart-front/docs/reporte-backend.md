# Reporte al backend-agent

Fecha: 2026-11-05
Alcance: contratos usados por el frontend de Fase 2, constructor de menús,
laboratorios y operación de pruebas. No se modificó código del backend.

## 1. `GET /alimentos?q=` depende de un índice de texto no garantizado

**Severidad:** alta en despliegue nuevo, silenciosa en desarrollo.

**Reproducción**

1. Levantar MongoDB vacío y arrancar la API **sin** ejecutar
   `python -m nutrismart_back.scripts.crear_coleccion_alimentos`.
2. Crear al menos un alimento.
3. `GET /api/v1/alimentos?q=avena` devuelve 500 (`OperationFailure: text index
   required`).

**Causa**

`AlimentoRepository.listar` usa `$text` cuando llega `q`. La suite de tests no
lo detecta porque `tests/conftest.py` llama a `configurar_coleccion`, y el
script de operación crea el índice. Pero la API no valida ni crea el índice al
arrancar.

**Impacto**

El constructor de menús y la búsqueda de alimentos fallan por completo en un
entorno nuevo si se olvida el script.

**Recomendación**

- Ejecutar `configurar_coleccion(db)` de forma idempotente en el lifespan de
  arranque (o en un health check de dependencias).
- Alternativa mínima: detectar `OperationFailure` por índice de texto y
  responder 503 con mensaje operativo, nunca 500.
- Añadir prueba que arranque contra Mongo sin índices y exija 200 (creación
  automática) o 503 controlado.
- Documentar el paso como obligatorio en despliegue mientras no sea automático.

**Mitigación aplicada en local**

Se ejecutó `uv run python -m nutrismart_back.scripts.crear_coleccion_alimentos`.
La búsqueda `q` ya responde 200 y el flujo e2e de menús pasa.

## 2. Registro de paciente permite crear cuenta sin fecha de nacimiento

**Severidad:** media (bloqueo funcional posterior).

**Comportamiento**

`POST /api/v1/auth/registro/paciente` acepta `fecha_nacimiento: null`. Después,
`POST /api/v1/pacientes/me/vinculo/aceptar` responde correctamente con
“Registra tu fecha de nacimiento antes de aceptar el vínculo”. El paciente
queda en un callejón sin salida si no encuentra dónde capturarla.

**Cambio aplicado en frontend**

El formulario de registro ahora exige fecha de nacimiento.

**Recomendación backend**

Alinear el contrato: exigir `fecha_nacimiento` en el registro de paciente o
permitir capturarla/actualizarla desde el flujo de vínculo con un error
accionable y un enlace directo. Mantener la validación clínica actual.

## 3. Aviso de privacidad en producción: ya protegido

`core/config.py` exige `AVISO_PRIVACIDAD_VERSION` y
`AVISO_PRIVACIDAD_TEXTO` cuando el entorno es producción, y existe
`tests/test_health.py::test_configuracion_produccion_exige_aviso_aprobado`.
No se requiere cambio. El aviso ficticio solo se usa en desarrollo.

## 4. Cabeceras de IP: backend correcto, BFF endurecido

`tests/test_proxy_headers.py` cubre que FastAPI solo confía en
`X-Forwarded-For` desde proxies permitidos. En el frontend se añadió
`BFF_TRUSTED_PROXY_SECRET`: el BFF ignora XFF/X-Real-IP si la petición no trae
el secreto correcto. Ver `docs/bff-ip.md` y `e2e/ip-bff.spec.ts`. No se requiere
cambio en backend, solo asegurar que el proxy de confianza configure
`FORWARDED_ALLOW_IPS` y envíe el secreto al BFF.

## 5. Límite de intentos de login y pruebas e2e

`AUTH_LOGIN_IP_MAX_ATTEMPTS=30` por ventana de 15 minutos hizo que una corrida
repetida de Playwright recibiera 429, incluso con credenciales correctas. No es
un defecto de seguridad. Para CI se recomienda:

- elevar el límite solo en el entorno de pruebas, o
- usar IPs de proxy de confianza distintas por worker.

En la corrida local de evidencia se reinició la API con
`AUTH_LOGIN_IP_MAX_ATTEMPTS=100000` y se limpió únicamente el bucket
`login_ip` de `limites_autenticacion`.

## 6. Contratos verificados sin cambios

- `POST /calculos/preview` devuelve `{totales, incompletos, advertencias}`.
- `PATCH /menus/{id}` incrementa versión, invalida cálculo y responde 409 con
  “La versión del menú cambió; vuelve a cargarlo antes de editar”.
- `POST /menus/{id}/calcular` exige estructura válida.
- `POST /menus/{id}/asignar` crea snapshot fijo; editar el menú después no
  altera la copia del paciente (verificado por e2e).
- `GET /pacientes/{id}/laboratorios/{laboratorio_id}` entrega resultados con
  `fuera_de_referencia`; se usa en el detalle cronológico del frontend.
