# IP del cliente en el BFF

## Topología

```
navegador → proxy de Render → Next.js BFF → FastAPI
```

Render termina TLS y añade `X-Forwarded-For`. El BFF solo confía en esa cadena
cuando corre en Render (`RENDER=true`) o cuando el proxy local se marca
explícitamente con `TRUST_PROXY_HEADERS=true`. En otro caso devuelve `null` y no
reenvía ninguna IP.

El BFF toma la última IP válida de `X-Forwarded-For` (o `X-Real-IP` /
`CF-Connecting-IP`), envía una sola IP en `X-Forwarded-For` y `X-Real-IP`, y
añade `X-BFF-Secret` con el valor de `BFF_SHARED_SECRET`.

FastAPI solo reemplaza `request.client.host` si `X-BFF-Secret` coincide en tiempo
constante con `BFF_SHARED_SECRET` o `BFF_SHARED_SECRET_ANTERIOR`. Si el secreto
falta o no coincide, la petición sigue su curso pero se ignora cualquier IP
reenviada. Así un cliente directo contra la API no puede falsear la IP.

La API ya no depende de `--proxy-headers` ni de `FORWARDED_ALLOW_IPS`. El
middleware `IPConfiableMiddleware` es la única vía de confianza.

## Variables

| Variable | Servicio | Uso |
| --- | --- | --- |
| `BFF_SHARED_SECRET` | backend y frontend | Secreto compartido, mínimo 32 bytes |
| `BFF_SHARED_SECRET_ANTERIOR` | backend | Rotación temporal |
| `RENDER` | frontend | Render la define; activa la confianza en XFF |
| `TRUST_PROXY_HEADERS` | frontend local | `true` solo con un proxy controlado |

`BFF_SHARED_SECRET` es de servidor. No uses `NEXT_PUBLIC_BFF_SHARED_SECRET` ni lo
devuelvas al navegador.

## Rotación

1. Copia el secreto actual a `BFF_SHARED_SECRET_ANTERIOR` en el backend.
2. Genera uno nuevo con `openssl rand -base64 48`.
3. Actualiza el grupo `nutrismart-bff` y despliega backend y frontend.
4. Cuando no queden peticiones con el valor anterior, elimina
   `BFF_SHARED_SECRET_ANTERIOR`.

## Pruebas

- `e2e/ip-bff.spec.ts`: sin confianza explícita la IP es `null`; con confianza se
  toma la última IP válida; las cabeceras BFF incluyen el secreto y la IP.
- `nutrismart-back/tests/test_proxy_headers.py`: el middleware ignora XFF sin
  secreto, acepta el secreto actual y el anterior, y rechaza secretos inválidos.
- `e2e/gateway.spec.ts`: allowlist, origen, límites y cabeceras del gateway.

## Despliegue

En Render el Blueprint genera `BFF_SHARED_SECRET` en el grupo
`nutrismart-bff`, consumido por backend y frontend. No configures el secreto en
el navegador. Los detalles de despliegue están en
`docs/DESPLIEGUE_RENDER.md`.
