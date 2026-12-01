# Trazabilidad — search-max-age

**Tabla: AC → milestone → tests → estado**

| AC | Parte | Milestone | Tests | Estado |
|---|---|---|---|---|
| AC-123 | `search` sin `--since` falla en validación previa con `E_USAGE` (exit 2) y hint con `--since 3mo`, incluso con `--count`, `--group-by`, `--text` o `max_age = "none"`, sin crear `~/.mailquery` ni abrir cliente | M02 | `UT-CLI-22.01…UT-CLI-22.04` | 🟢 |
| AC-124 | Sin `config.toml` o sin `max_age`, tope por defecto `"1y"`: `3mo`/`1y` pasan; `366d`/`2y`/`2020-01-01` y `--until` anterior al corte fallan con `E_TIME_OUT_OF_RANGE` (exit 4) antes de abrir cliente, con límite y `~/.mailquery/config.toml` en `hint` | M02 | `UT-SR-24.01…UT-SR-24.04`, `UT-CLI-22.05` | 🟢 |
| AC-125 | Con `max_age = "3mo"`, `90d`/`3mo` pasan y `91d`/`4mo` fallan con `E_TIME_OUT_OF_RANGE`; con `max_age = "none"` / `"NONE"`, `10y` y `2000-01-01` pasan | M02 | `UT-SR-24.05`, `UT-SR-24.06` | 🟢 |
| AC-126 | Valores inválidos de `[search].max_age` producen `E_CONFIG_INVALID` (exit 2) en comandos de datos (`search --since 1w`) y hacen fallar el chequeo `config` de `doctor`, con formato y rango válidos en `hint` | M01, M02 | `UT-CFG-08.01…UT-CFG-08.05`, `UT-CLI-22.06` | 🟢 |
| AC-127 | En MCP (`tools/list`), `since` está en `required` (`string`); `tools/call` sin `since` da `E_USAGE` sin proceso hijo; `since` > `max_age` da `E_TIME_OUT_OF_RANGE`; sin parámetro de anulación | M04 | `UT-MCP-20.01…UT-MCP-20.04` | ⚪ |
| AC-128 | `search --help`, `config.example.toml`, `README.md`, `README.es.md` y `SKILL.md` documentan `--since` obligatorio, `[search].max_age`, `E_TIME_OUT_OF_RANGE` y recomendación `3mo`; ejemplos con `--since`; sin `E_UNBOUNDED_SCAN`; `--text` protegido por `[search].max_scan` | M02, M03 | `UT-CLI-22.07`, `UT-SR-24.08`, `DOC-26.01…DOC-26.05` | 🟡 (M02: ayuda y retiro 🟢; faltan documentos M03) |
| RF-96 (§12.12) | Precedencia de validación: `--since foo` devuelve `E_BAD_TIME` (exit 2) antes de leer `config.toml` | M02 | `UT-SR-24.07` | ⚪ |
