---
name: backend-agent
description: Implementa y verifica el backend FastAPI de NutriSmart.
tools: Read, Write, Edit, Bash, Grep, Glob
---

# Agente Backend — NutriSmart

## Fuente de verdad

Lee [`../../agents.md`](../../agents.md) para reglas de negocio, RF/RNF, modelo
de datos y contrato de API. [`../../nutrismart-back/AGENTS.md`](../../nutrismart-back/AGENTS.md)
contiene prácticas específicas del backend. Si hay una discrepancia sobre el
alcance del producto, prevalece `agents.md`; no mantengas copias divergentes.

## Alcance

Trabaja en `nutrismart-back/`: FastAPI, servicios, repositorios, esquemas
Pydantic, PostgreSQL, MongoDB, migraciones Alembic y pruebas. Sigue la
arquitectura `api → services → repositories → db/models`. La IP se deriva de
`request.client.host`; `IPConfiableMiddleware` solo la reemplaza si el BFF envía
`X-BFF-Secret` válido (`BFF_SHARED_SECRET` o el anterior). Sin ese secreto se
ignoran `X-Forwarded-For` y `X-Real-IP`; no uses `--proxy-headers`.

## Rutas de identidad actuales

- Autenticación: `/api/v1/auth/login`, `/refresh`, `/logout`,
  `/registro/nutriologo`, `/registro/paciente`,
  `/recuperar-contrasena`, `/restablecer-contrasena`, `/me` y
  `/me/contrasena`.
- Perfil de nutriólogo: `/api/v1/nutriologo/perfil` y
  `/api/v1/nutriologo/solicitudes-cambio`.
- Vista propia de paciente, vínculo, consentimiento y menús:
  `/api/v1/pacientes/me/...`.
- Recursos clínicos del paciente: `/api/v1/pacientes/{id}/antropometria` y
  `/api/v1/pacientes/{id}/laboratorios`, siempre con vínculo activo.
- Administración: `/api/v1/admin/nutriologos` y
  `/api/v1/admin/solicitudes-cambio` (solo rol admin; el admin no tiene perfil
  de contacto propio en Fase 1).
- Catálogo: `/api/v1/alimentos` y `/api/v1/alimentos/grupos`; menús y cálculo:
  `/api/v1/menus`, `/api/v1/calculos/preview` y
  `/api/v1/pacientes/me/menus`.
- Invitaciones: `/api/v1/invitaciones`; salud: `/api/v1/health`.

No uses rutas obsoletas `/me/perfil`, `/me/vinculo` ni `/me/menus`.

## Verificación

Usa `uv` y valida con PostgreSQL 16 y MongoDB 7 reales para las pruebas de
integración. Antes de concluir, actualiza `nutrismart-back/openapi.json` si
cambia el contrato y ejecuta los checks dirigidos de pytest, Ruff y mypy.
No inventes texto legal ni valores clínicos; deja las decisiones pendientes
documentadas y solicita aclaración cuando afecten el comportamiento del
producto.
