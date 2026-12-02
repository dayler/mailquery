# Decisiones, riesgos y respuestas del dueño — `search-text-any`

## Decisiones abiertas

Ninguna.

## Decisiones aplicadas

- **D-01 (resuelta el 2026-12-02).** El dueño aprobó `docs/changes/search-text-any.md` (`Ariel Salazar Hinojosa, 2026-12-02`) con los IDs definitivos `RF-97` y `AC-129`…`AC-133` (`doc_15` en verde). Los IDs se propagaron a `MASTER-PLAN.md`, `TRAZABILIDAD.md` y los briefs `M01`–`M03`.

- **D-02.** Para cumplir los límites de `CLAUDE.md` sobre archivos legacy que superan el tope (`src/mailquery/search.py` con 3,507 líneas y `src/mailquery/cli.py` con 3,423 líneas), M01 extrae los helpers puros de filtros y tope de escaneo a `src/mailquery/search_filters.py` y M02 extrae los epílogos de ayuda a `src/mailquery/cli_help.py`, garantizando que ni `search.py` ni `cli.py` crezcan. Ambos refactors son estrictamente preservadores de comportamiento y mantienen re-exportaciones si algún test existente importa un helper interno.
- **D-03.** Para no hacer crecer archivos de test legacy sobre 1,050 líneas (`tests/test_search.py` con 3,880 líneas y `tests/test_mcp_server.py` con 1,989 líneas), los nuevos grupos `UT-SR-25` y `UT-MCP-21` se crean en módulos nuevos (`tests/test_search_text_any.py` y `tests/test_mcp_text_any.py`). `DOC-27` se añade a `tests/test_packaging.py` (622 líneas, bien por debajo del tope de 1,050).
- **D-04.** `docs/tests/search.md` (303 líneas) y `docs/tests/docs-packaging.md` (308 líneas) ya rozan/superan la pauta de 300 líneas de `docs/tests/TEST-CATALOG.md`. Al aplicar las propuestas de catálogo en fase 0 / cierre de lote, el orquestador puede dividir el área o mantener el grupo nuevo conforme a `TEST-CATALOG.md` y verificar que `doc_14` y `doc_15` pasen.
- **D-05.** En `src/mailquery/search.py`, `_scan_too_large()` actualmente fija el literal `"--text would read..."` cuando `opens_recipients` es `False` (macOS y plugins). M01 unifica ambas ramas para formatear el mensaje con `_flag_names(content_flags)`, cumpliendo AC-132 en todas las plataformas.
- **D-06 (resuelta el 2026-12-02).** El sandbox de la sesión solo permite escribir dentro del repositorio: los worktrees hermanos (`../wt-…`) quedan bloqueados. Solución más sencilla, anunciada al dueño antes de comenzar y aceptada: worktrees en `.worktrees/m<NN>` dentro del checkout principal, excluidos por `.git/info/exclude` (sin archivos rastreados nuevos). `REGLAS.md` actualizado; el resto del protocolo no cambia.
- **D-07 (resuelta el 2026-12-02).** El revisor independiente superó el pico de contexto (158k > 150k) con la revisión ya completa y sin trabajo restante que dividir. Solución más sencilla: aceptar el informe (0 bloqueantes, 2 no bloqueantes) tras la verificación puntual de ambos hallazgos por el orquestador, registrar el exceso en `BITACORA.md` y no relanzar ni dividir. Los 2 no bloqueantes se corrigieron en la rama de unidad (paridad `?` en UT-SR-25.02 + redacción de catálogo/brief; 3 docstrings DOC-27 plegados).

## Riesgos

- **R-01. Incompatibilidad de `scripts/run-test.py` en Windows.** `scripts/run-test.py` importa `fcntl` (solo POSIX) y falla en Windows nativo. Mitigación: `REGLAS.md` documenta la invocación equivalente en PowerShell con `python -B -m unittest` y redirección a archivo de log fuera del checkout.
- **R-02. Tests existentes que importan helpers internos de `search.py` o `cli.py`.** Extraer `_filter_terms`, `_scan_too_large`, `_content_flags` o `_SEARCH_EPILOG` podría romper imports directos en `tests/`. Mitigación: re-exportar en `search.py` y `cli.py` cualquier símbolo que `tests/` importe directamente y verificar con búsqueda antes de cerrar el refactor.
- **R-03. Divergencia de textos obsoletos (`CL-06`).** Afirmaciones dispersas en `README.md`, `README.es.md` o `skills/mailquery/SKILL.md` que indiquen que `--text` es el único filtro de cuerpo o que repetir filtros positivos siempre es `AND`. Mitigación: M03 revisa cada ocurrencia de `--text` y "positive filter" / "filtro positivo" en los tres documentos y añade comprobaciones automatizadas en `DOC-27.04`.
- **R-04. Regresión en `DOC-26.04` (todos los ejemplos de `mailquery search` deben llevar `--since`).** Un ejemplo nuevo de `--text-any` sin `--since` rompería `DOC-26.04`. Mitigación: todos los ejemplos en `_SEARCH_EPILOG`, `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` incluyen `--since`.

## Respuestas del dueño

- **2026-12-02 (`D-01`):** «aprueba search-text-any» — unidad `docs/changes/search-text-any.md` aprobada por Ariel Salazar Hinojosa con `RF-97` y `AC-129`…`AC-133`.
- **2026-12-02 (`D-06`):** «perfecto, si no hay preguntas inicia la implementacion» — inicio de `--implement` con `--merge on` por defecto y visto bueno a la solución de worktrees dentro del workspace anunciada en el mensaje previo.
