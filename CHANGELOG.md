# Changelog

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/)
y versionado semántico. El histórico previo a la 0.1.0 no se documenta: el
único tag antiguo del repo era `v0.1.0-android-debug` (build de prueba de la
app Android).

## [0.2.0] - 2026-12-30

Primera release formal del repo: versiones coherentes en API y MCP server,
tag `v0.2.0` e imagen Docker `huawei-health-api:v0.2.0` publicada en local.

### API (`api/` 0.1.0 → 0.2.0)

#### Added

- **F-01** — Guard fail-closed de Bearer `api_token` en los endpoints de
  datos de salud: sin token válido configurado, la petición se rechaza en
  lugar de abrir paso (PR #5).
- **F-02** — CORS con allowlist explícita de orígenes (antes reflejaba
  cualquiera) (PR #5).
- **F-03** — Cifrado en reposo del token OAuth (Fernet) y base SQLite con
  permisos `0600` (PR #5).
- Suite de tests ampliada: `test_api_token_auth.py`, `test_cors.py`,
  `test_encryption.py` (80 tests en verde).

#### Security

- **H-01** — Endpoints de documentación interactiva desactivados
  (`docs_url=None`, `redoc_url=None`, `openapi_url=None`): `/docs`,
  `/redoc` y `/openapi.json` devuelven 404 **a propósito** desde el
  19-dic-2026 (auditoría web H-01; Cloudflare ya devolvía 403 en la zona).
  No es un defecto de la imagen `v0.2.0`; reactivarlos requiere una
  decisión de seguridad explícita.
- `gitleaksignore` con fingerprints full-SHA de la historia para las
  alertas de secretos ya rotadas.
- Baseline pick-C: `.env.production` solo en local, ignorado por git.

### MCP server (`mcp-server/` 0.4.0 → 0.4.1)

- Dependabot #61-#65: versiones parcheadas fijadas vía `npm overrides`
  en el árbol de dependencias (PR #6). Sin cambios de código ni de API
  desde la 0.4.0, por eso es bump de patch y no baja a la 0.2.0 del repo.

### Misc

- `docker-compose.yml`: `APP_VERSION` alineada con la versión real de la
  API (antes 1.0.0).
- Este CHANGELOG, creado en esta release.

## [0.1.0] - 2026-12-25 (baseline informal)

Estado de partida referenciado por la imagen `huawei-health-api:latest`
construida el 25-dic-2026; nunca tuvo tag git propio.

- API 0.1.0: FastAPI con OAuth Huawei, rate limiting, retries con backoff,
  Docker multi-stage non-root, healthcheck propio.
- MCP server 0.4.0 (23-oct): transporte streamable HTTP, `registerTool`
  con annotations, errores estructurados, zod v4, suite vitest (35 tests).
- App Android `v0.1.0-android-debug` (versionName 1.1, versionCode 2).

[0.2.0]: https://github.com/SabaTech-dev/huawei-health-mcp/compare/v0.2.0...HEAD
[0.1.0]: https://github.com/SabaTech-dev/huawei-health-mcp/commit/d821ed2
