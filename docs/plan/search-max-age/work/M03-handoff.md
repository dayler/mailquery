# M03 — Nota de relevo

Fecha: 2026-12-01

## Hecho

- `docs/config.example.toml`: `# max_age = "1y"` en `[search]` con rango
  `1d..100y` o `"none"`, sin flag de anulación, y nota recomendando `--since 3mo`
  en el día a día (inglés).
- `README.md` y `README.es.md` (contenido equivalente): `--since` obligatorio en
  `search` (y `since` obligatorio en MCP), `[search].max_age` (default `"1y"`,
  rango `1d`–`100y`, `"none"` desactiva, sin override), `E_TIME_OUT_OF_RANGE`
  (exit 4) en la tabla de exit codes, ejemplo de error y troubleshooting;
  recomendación `--since 3mo` sin pasar de 3 meses sin preguntar al usuario;
  retiradas todas las referencias a `E_UNBOUNDED_SCAN`; corregidos los ejemplos
  `mailquery search --from proveedor --group-by from` y
  `mailquery search --unread --count`; nueva subsección de configuración
  `[search]`.
- `skills/mailquery/SKILL.md`: tabla de comandos con `--since TIME`, párrafo
  "`--since` is mandatory and `[search].max_age` is a hard ceiling",
  `E_TIME_OUT_OF_RANGE`, regla operativa del agente (empezar con `--since 3mo`,
  preguntar antes de retroceder más, nunca saltar `[search].max_age`), ejemplo
  `--unread --count` corregido, `E_UNBOUNDED_SCAN` retirado.
- `docs/INTERFACES.md`:1256 — `SearchConfig(default_limit, max_scan, max_age,
  max_age_seconds)` (decisión D-03 y decisión de `DECISIONS.md`).
- `tests/test_packaging.py`: grupo `DOC-26` (`test_doc_26_01…test_doc_26_05`,
  cubre AC-128), verde en solitario (5/5).
- `tests/test_install_scripts.py`: `test_template_is_valid_toml_with_defaults`
  verifica ahora `config.search.max_age == "1y"` y
  `max_age_seconds == 365 * 86400`; grupo verde en solitario (26 tests,
  skipped=5).
- Brief actualizado con valores inyectados y luces de fases 1–2.

## Pendiente

- Gate 3: suite completa (exit y resumen con el commit) — en ejecución al cierre
  de esta nota; se completa en la primera pasada o se relega con la causa.
- Evidencia (`evidence/M03.md`), propuestas (ya creadas) y nota (este archivo)
  commiteadas en `feature/search-max-age-m03`.

## Próximo comando

```bash
PYTHON="$(git rev-parse --git-common-dir)/../.venv/bin/python"
"$PYTHON" -B -m unittest discover -s tests -t . > /tmp/mailquery-plan-logs/search-max-age/m03-suite.log 2>&1; ec=$?; echo "exit=$ec"
```

## Fallos abiertos

- Ninguno propio. Los 3 fallos transitorios de MCP
  (`test_ut_mcp_09_02`, `test_ut_mcp_13_01`, `test_ut_mcp_13_02` en
  `tests/test_mcp_server.py`) son de M04, no se persiguen.
- Sin contradicciones bloqueantes.