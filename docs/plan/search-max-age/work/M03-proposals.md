# Propuestas de M03 — documentos compartidos

Milestone: **M03 — Documentación, config.example.toml, skill y verificación documental**
Fecha: 2026-12-01

## Propuestas formales

1. **`docs/changes/search-max-age.md` — "Documentos consumidores" → `actualizado`.**
   Marcar como `actualizado` (o eliminar el marcador de pendiente) en la sección de
   reconciliación, fila de documentos consumidores: `README.md`, `README.es.md`,
   `skills/mailquery/SKILL.md` y `docs/config.example.toml`. Los cuatro reflejan
   `--since` obligatorio (CLI y parámetro MCP `since`), `[search].max_age` (default
   `"1y"`, rango `1d`–`100y`, `"none"` para desactivar, sin flag de anulación),
   `E_TIME_OUT_OF_RANGE` (exit 4) y la recomendación de empezar con `--since 3mo` y
   no superar los 3 meses sin preguntar antes al usuario; toda referencia a
   `E_UNBOUNDED_SCAN` fue retirada y todos los ejemplos de `mailquery search` llevan
   `--since` (evidencia: grupo `DOC-26` en verde y greps en `evidence/M03.md`).

2. **`docs/tests/docs-packaging.md` — entrada `DOC-26` (AC-128).**
   Añadir la fila de `DOC-26` (casos `.01`–`.05`) al catálogo de pruebas de
   packaging y retirar el marcador `[pendiente]` que ya existe para el caso `.04`
   ("todos los ejemplos de `mailquery search` … incluyen `--since`"). Implementación
   real en `tests/test_packaging.py` → clase `SearchMaxAgeDocumentationTests`
   (`test_doc_26_01…test_doc_26_05`), que cubre AC-128.
   Casos:
   - `DOC-26.01` — `docs/config.example.toml` declara `max_age = "1y"` en `[search]`,
     documenta `"none"`, el rango `1d..100y` y `3mo`, y al descomentar `[search]`
     pasa `load_config()` con los defaults (`max_age = "1y"`,
     `max_age_seconds = 365 * 86400`).
   - `DOC-26.02` — `README.md` y `README.es.md` documentan `--since` obligatorio,
     `[search].max_age`, `E_TIME_OUT_OF_RANGE` y `3mo`, y no contienen
     `E_UNBOUNDED_SCAN`.
   - `DOC-26.03` — `skills/mailquery/SKILL.md` documenta `--since` obligatorio,
     `[search].max_age`, `E_TIME_OUT_OF_RANGE` y la regla operativa (preguntar al
     usuario antes de pasar de `3mo`; nunca saltar `[search].max_age`), y no
     contiene `E_UNBOUNDED_SCAN`.
   - `DOC-26.04` — todos los ejemplos de `mailquery search ` en las dos README y el
     skill incluyen `--since`.
   - `DOC-26.05` — las tablas añadidas o modificadas (códigos de salida y
     troubleshooting en ambas README, tabla de comandos del skill) llevan su título
     (`**Table:`/`**Tabla:`) en la línea inmediatamente superior.

3. **`docs/tests/acceptance-matrix.md` — fila `AC-128` (estado).**
   Reflejar que la parte documental de `AC-128` (documentación de usuario,
   `config.example.toml`, skill y ausencia de `E_UNBOUNDED_SCAN`) queda cerrada por
   `DOC-26.01…DOC-26.05`; el resto del AC (ayuda de `search --help`, retiro en el
   núcleo) ya lo cubren `UT-CLI-22.07` y `UT-SR-24.08` (M02). Quedan pendientes solo
   las partes de M04 (MCP).

## Observaciones fuera de alcance (decisión del orquestador)

- `docs/INTERFACES.md` sigue mencionando `E_UNBOUNDED_SCAN` como código vivo en el
  catálogo de errores (línea ~270), en un ejemplo de error de `search` (línea
  ~2461) y en las reglas de acotamiento de `--text` (líneas ~2545–2548). El tipo
  `SearchConfig` ya se actualizó en la línea ~1256 (única línea en el alcance de
  M03 según la decisión de `DECISIONS.md`). Actualizar el resto de `INTERFACES.md`
  no pertenece al alcance de M03: proponer su actualización en el milestone que
  reconcilie `E_UNBOUNDED_SCAN` en los documentos permanentes, o ampliar el alcance
  de un milestone siguiente.
- `docs/ROADMAP.md` (línea ~81) menciona `E_UNBOUNDED_SCAN` ("Protección contra
  escaneos ilimitados") como rasgo en curso; el código dejó de emitirlo en M02.
  Revisar si el texto sigue siendo correcto como descripción histórica o requiere
  actualización.
- `docs/KNOWN-DEFECTS.md` y `docs/archive/*` conservan menciones históricas a
  `E_UNBOUNDED_SCAN` (registro histórico; no requieren cambio).
- `src/mailquery.egg-info/PKG-INFO`: sin cambio (ver `evidence/M03.md`, punto 7 del
  encargo; la suite no regenera ni verifica el README del egg-info; `PKG-02.02`/los
  tests de packaging derivan la versión del paquete, no del `PKG-INFO`).

## Decisiones aplicadas

- D-03 (`SearchConfig` con `max_age` y `max_age_seconds`) — texto de
  `docs/INTERFACES.md`:1256 actualizado.
- Decisión de `DECISIONS.md` (2026-12-01) de ampliar el alcance de M03 solo a esa
  línea de `docs/INTERFACES.md`.
- Recomendación de `3mo` en documentación (texto espejo del epílogo de
  `search --help` implementado en M02, `src/mailquery/cli.py:252-263`).