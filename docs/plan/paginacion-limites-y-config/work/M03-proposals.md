# Propuestas M03 — catálogo de pruebas

Cambios que el orquestador debe aplicar en los documentos compartidos. No se escribieron en `docs/tests/`.

## `docs/tests/cli-config.md` — UT-CLI-25

Requisitos propuestos: RF-106, RF-111, AC-156, AC-157, AC-158, AC-177.

**Tabla: Filas propuestas para UT-CLI-25**

| Caso | Tipo | Verifica (propuesto) |
|---|---|---|
| .05 | P | Re-ejecución: diff unificado al añadir cuenta o `No changes.`, preselecciona y preserva `mailbox_list`, las claves escalares de `[commands]`, las subtablas `[commands.*]` (incluida `[commands.mcp]`) y las subtablas `[runtime.*]` (incluida `[runtime.logging]`); sin `.bak-*` si no hay cambios. |
| .06 | P/N | `--advanced` actualiza `commands.search.max_age`, `commands.attachments.enabled` y `commands.url_display`, valida los valores y los rechaza si son inválidos; el resumen de cambios (`render_summary`) muestra esas rutas con puntos. |

## `docs/tests/cli-config.md` — UT-CLI-26

Requisitos propuestos: RF-106, RF-111, AC-159, AC-160, AC-177.

**Tabla: Filas propuestas para UT-CLI-26**

| Caso | Tipo | Verifica (propuesto) |
|---|---|---|
| .02 | P | `mailquery init --help`: exit `0`, texto plano sin ANSI, secciones `Options:`, `Examples:` y `Notes:`; la ayuda de `--advanced` nombra `commands.search.max_age`, `commands.attachments.enabled` y `commands.url_display`. |

## `docs/tests/acceptance-matrix.md`

**Tabla: Filas propuestas para la matriz de aceptación**

| AC | Fila propuesta |
|---|---|
| AC-157 | Reemplazar `search.max_age`, `attachments.enabled` y `content.url_display` por `commands.search.max_age`, `commands.attachments.enabled` y `commands.url_display` en la descripción de `--advanced`; referencias `UT-CLI-25.05–.07` se mantienen. |
| AC-177 | Sustituir `UT-CLI-24.01 (parcial; completa con UT-CLI-25 y UT-CLI-26 [pendiente])` por `UT-CFG-09.12–.14, UT-CFG-10.02–.05, UT-POL-03, UT-CLI-24.01, UT-CLI-25.05–.06, UT-CLI-26.02`. |
