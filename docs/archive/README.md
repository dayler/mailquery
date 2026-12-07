# Archivo — historial de implementación de 2.0.0

Documentos de las fases ya cerradas de la implementación de 2.0.0 (Windows +
Outlook clásico, paridad macOS), guardados como registro histórico. **No se
mantienen actualizados**: el contrato vigente está en [`../prd/`](../prd/00-indice.md) y
las reglas de desarrollo y pruebas en [`../INTERFACES.md`](../INTERFACES.md).

El prefijo de cada archivo es la fecha del informe (campo «Fecha» del propio
documento), para poder identificarlo.

| Documento | Fase | Fecha | Contenido | Commit de la fase |
|---|---|---|---|---|
| [`2026-11-04-Walkthrough-w0-parity.md`](2026-11-04-Walkthrough-w0-parity.md) | W0 | 2026-11-04 | Portabilidad, paridad macOS y auditoría de tests | `437ec2c` |
| [`2026-11-04-Walkthrough-w2-backend-interface.md`](2026-11-04-Walkthrough-w2-backend-interface.md) | W2 | 2026-11-04 | Interfaz de backend y adaptador de Apple Mail | `c52825b` |
| [`2026-11-04-Walkthrough-w3-outlook-read.md`](2026-11-04-Walkthrough-w3-outlook-read.md) | W3 | 2026-11-04 | Backend de lectura de Outlook, fake, proxy de solo lectura y goldens | `595891b` |
| [`2026-11-04-Walkthrough-w4-outlook-complete.md`](2026-11-04-Walkthrough-w4-outlook-complete.md) | W4 | 2026-11-04 | `new`, `--text`/`--to`/`--cc`, `doctor`, exit 6 y pruebas cross-backend | `6e8b439` |
| [`2026-11-04-Walkthrough-w5-polish.md`](2026-11-04-Walkthrough-w5-polish.md) | W5 | 2026-11-04 | Instaladores, empaquetado 2.0.0, SMOKE, rendimiento de Outlook y documentación de usuario | `bf1d50d` |

## Unidades de cambio archivadas

Unidades de `docs/changes/` que el dueño ordenó archivar sin aprobar ni implementar. No son unidades abiertas y no reservan IDs.

- [`2026-11-24-mcp-worker-persistente.md`](2026-11-24-mcp-worker-persistente.md) — Proceso hijo persistente del servidor MCP. Archivada el 2026-11-24 en `borrador`, con las notas de su revisión.

## Plan de 2.0.0

El plan de ejecución `2026-11-03-v2.0.0-windows-outlook.md` (rev. 18) se eliminó al
cerrar la fase: era un artefacto de proceso y sigue disponible en el historial de git
(commit `0784651`).

## Postmortems de ejecución

Registros históricos de corridas de agentes de implementación. Nombra planes
pasados como eventos; no son requisito ni justificación de nada vigente.

**Tabla: Postmortems de ejecución de agentes**

| Documento | Fecha | Contenido |
|---|---|---|
| [`2026-12-01-postmortem-ejecucion-mplan.md`](2026-12-01-postmortem-ejecucion-mplan.md) | 2026-12-01 | Análisis de tokens, tiempos y límites de la corrida de 7 planes (11-29) y de `search-max-age` (12-01); plan de acción y reglas aplicadas en `mplan` |
| [`2026-12-06-postmortem-empaquetado-init-config.md`](2026-12-06-postmortem-empaquetado-init-config.md) | 2026-12-06 | Telemetría auditada de la corrida de `empaquetado-init-config` (152,6 M prompt, 12 sesiones), fallo `HTTP 400 tool_choice` en compactación de `auto` y plan de acción |
| [`2026-12-06-postmortem-empaquetado-init-config.md`](2026-12-06-postmortem-empaquetado-init-config.md) | 2026-12-06 | Análisis de la corrida `empaquetado-init-config` (12 sesiones, 152,6 M prompt): 70 fallos `HTTP 400 tool_choice` en compactación de `auto`, desglose corregido y plan de acción |
| [`2026-12-06-postmortem-empaquetado-init-config.md`](2026-12-06-postmortem-empaquetado-init-config.md) | 2026-12-06 | Análisis de telemetría de la ejecución de `empaquetado-init-config` (152,6 M prompt, 70 fallos `HTTP 400` de compactación en `auto` por `tool_choice`, sobrecosto indirecto ~43–49 M y plan de acción) |
| [`2026-12-06-postmortem-empaquetado-init-config.md`](2026-12-06-postmortem-empaquetado-init-config.md) | 2026-12-06 | Análisis de tokens, tiempos y fallos de compactación (`HTTP 400 tool_choice` en `auto`) de la corrida `empaquetado-init-config` (PR #34, `4ff6c12`); plan de acción mecánico |
| [`2026-12-06-postmortem-empaquetado-init-config.md`](2026-12-06-postmortem-empaquetado-init-config.md) | 2026-12-06 | Análisis de la ejecución de `empaquetado-init-config` (12 sesiones, 152,6 M prompt): 70 fallos `HTTP 400` (`tool_choice`) de compactación en `token-plan/auto`, crecimiento sin comprimir hasta 397 k y 429; desglose corregido y plan de acción |
