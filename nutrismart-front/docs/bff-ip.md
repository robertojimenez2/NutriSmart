# IP del cliente en el BFF

## Topología admitida

```
navegador → proxy de confianza (TLS, reescribe XFF) → Next.js BFF → FastAPI
```

El proxy de confianza debe:

1. Descartar cualquier `X-Forwarded-For` que venga del navegador.
2. Escribir `X-Forwarded-For` con la IP de la conexión.
3. Añadir `X-Proxy-Secret` con el valor de `BFF_TRUSTED_PROXY_SECRET`.

El BFF solo acepta `X-Forwarded-For`, `X-Real-IP` o `CF-Connecting-IP` cuando
`X-Proxy-Secret` coincide con `BFF_TRUSTED_PROXY_SECRET`. Si la variable no está
configurada o el secreto no coincide, devuelve `null` y no reenvía ninguna IP.
Así, un cliente directo contra el BFF no puede falsear la IP con cabeceras.

Cuando hay una cadena, se toma la última IP válida de `X-Forwarded-For`: es la
que añadió el proxy inmediato de confianza. El BFF envía una sola IP en
`X-Forwarded-For` y `X-Real-IP` a FastAPI. FastAPI solo confía en esas cabeceras
si la conexión viene de `FORWARDED_ALLOW_IPS` (el BFF).

## Pruebas

- `e2e/ip-bff.spec.ts`: cabecera falsificada sin secreto → `null`; secreto
  incorrecto → `null`; secreto correcto → última IP válida.
- `nutrismart-back/tests/test_proxy_headers.py`: el backend ignora XFF de un
  origen no confiable y solo lo acepta del BFF.
- `e2e/gateway.spec.ts`: el gateway mantiene allowlist, origen y límites.

## Despliegue

Sin `BFF_TRUSTED_PROXY_SECRET`, la app funciona pero no registra la IP real del
navegador. Es la opción segura por defecto. Configurar el secreto y el proxy es
obligatorio si se usan límites por IP o auditoría con IP del cliente.
