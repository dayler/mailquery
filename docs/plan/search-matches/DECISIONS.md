# Decisiones, riesgos y respuestas del dueño — search-matches

## Decisiones abiertas

Ninguna.

## Decisiones aplicadas

- **D-01 (resuelto 2026-12-02).** `docs/changes/search-matches.md` aprobada por Ariel Salazar Hinojosa (2026-12-02) con IDs definitivos `RF-98`, `AC-134…AC-139` sustituidos en la unidad y en los archivos del plan.

- **D-02.** Toda la lógica nueva de localización, mapeo de índices normalizados→saneados, conteo de `hits`, ventana de contexto y clasificación `in` vive en el módulo nuevo `src/mailquery/matches.py` (≤ 800 líneas, ≤ 120 caracteres, ≤ 4 niveles de anidamiento) para cumplir los límites de `CLAUDE.md` y mantener el núcleo desacoplado.
- **D-03.** Los archivos legados por encima del límite de 800 líneas totales (`output.py`: 1.931, `search.py`: 3.393, `cli.py`: 3.378 en commit `527b0e1`) no crecen:
  - En M01, `output.py` expone `quoted_spans(...)` reutilizando la lógica de `strip_quoted_text`, y se extraen `quoted_marker`, `_marker_safe_cut`, `truncate_body` y `make_snippet` a `matches.py` (re-exportados al final de `output.py` para evitar importaciones circulares y mantener compatibilidad total) para garantizar saldo ≤ 0 líneas en `output.py`.
  - En M02, `search.py` delega `wildcard_to_regex`, `matches` y `_fold` a `matches.py` (re-exportando `wildcard_to_regex` y `matches` en `search.py`) para garantizar saldo ≤ 0 líneas en `search.py`.
  - En M02, `cli.py` extrae `_grouping_selection` (ampliado con la validación previa de `--matches` en una rama `if` independiente para no alterar el mensaje de error verificado por `UT-GRP-05.04`) a `src/mailquery/cli_validation.py` para garantizar saldo ≤ 0 líneas en `cli.py`.
- **D-04.** Todos los tests nuevos se añaden en módulos nuevos (`tests/test_matches_engine.py`, `tests/test_search_matches.py`, `tests/test_mcp_matches.py`, cada uno ≤ 1.050 líneas) y `DOC-28` en `tests/test_packaging.py` (738 líneas totales, muy por debajo del tope de 1.050) para no hacer crecer `tests/test_search.py` (3.880) ni `tests/test_mcp_server.py` (1.989).
- **D-05.** En el caso borde de un patrón compuesto únicamente por comodines `*` (por ejemplo `--text "*"` o `--text "**"`), al recortar los `*` iniciales y finales queda una cadena vacía: `matches.py` lo trata de forma determinista y sin bucles infinitos en `re.finditer`, situando la ventana al inicio del cuerpo con `hits: 1` e `in` según el carácter 0 del cuerpo saneado.
- **D-06 (resuelto 2026-12-02).** `docs/tests/search.md` (325 líneas) y `docs/tests/docs-packaging.md` (321 líneas) ya superan el tope orientativo de 300 líneas del catálogo en `develop`. Las filas nuevas se añaden en esos mismos archivos (listados como "Documentos consumidores" de `SPEC`); partir el área por prefijo queda fuera del alcance de esta unidad y se registra como deuda aceptada.

- **D-07 (resuelto 2026-12-02, orquestador).** La unidad `search-text-any` se integró en `develop` después de redactar este plan y ocupó los IDs que los briefs reservaban como libres (`UT-SR-25`, `UT-MCP-21`, `DOC-27`). Los grupos de este plan se renumeran al siguiente ID libre: M01 `UT-SR-25`→`UT-SR-26`; M02 `UT-SR-26/27/28`→`UT-SR-27/28/29`; M03 `UT-MCP-21`→`UT-MCP-22`; M04 `DOC-27`→`DOC-28`. Los topes de archivos legados se rebasan al tip actual (`527b0e1`): `search.py` 3.393, `cli.py` 3.378, `output.py` 1.931, `tests/test_packaging.py` 738. Los rangos de líneas citados en los briefs son orientativos; cada subagente localiza por nombre o encabezado.

- **D-08 (resuelto 2026-12-02, orquestador).** El brief de M02 citaba `wildcard_to_regex`/`matches`/`_fold` en `search.py` y `_SEARCH_EPILOG` en `cli.py`; en el tip del lote viven en `search_filters.py` (L35/L53/L24) y `cli_help.py` (L9). M02 unifica las primitivas delegando `search_filters.py` a `matches.py`, compensa el cableado de `include_matches` con otra extracción pura de `search.py` (saldo ≤ 0, ≤ 3.393) y edita el epílogo en `cli_help.py`. Ámbito de escritura de M02 ampliado con `search_filters.py` y `cli_help.py`; brief actualizado en el lote.

- **D-09 (resuelto 2026-12-03, orquestador).** M02 destinó la extracción compensatoria `stripped_body`/`body_snippet` a `matches.py` (335→375 líneas, ≤ 800), destino autorizado por la sección Refactors del brief aunque no listado en el ámbito de escritura; se amplía el ámbito de M02 con `matches.py` y se conserva el alias `search._body_snippet` para el test legado. La telemetría de M02 superó los límites (114/100 llamadas, pico 156.277/150.000): el hito quedó completo (DoD cumplida, suite 2086 OK, cobertura 93,6 %, límites de líneas respetados, sin fallos ni trabajo pendiente), por lo que no hay trabajo restante que dividir; se acepta la entrega con gates funcionales verificados de forma independiente y se registra la desviación. `verify-milestone` marca FAIL solo por la alerta de telemetría.

## D-10 — Archivos ordenados por el dueño viajan en el PR de la unidad

- **Fecha:** 2026-12-03
- **Pregunta del revisor (I-06):** el diff de la unidad incluye `.agents/skills/mplan/assets/rules.md`, `.agents/skills/mplan/references/implement.md`, `.gitignore` y `docs/plan/warnings-costly-scan-grouping/{MASTER-PLAN,RULES}.md` (commit `7a7a282`), ajenos a RF-98 y a los ámbitos de los milestones.
- **Resolución (orquestador, solución más sencilla):** se conservan en el PR. Son ediciones deliberadas del dueño (regla de worktrees `.worktrees/`, `.gitignore` y ajustes del otro plan) ya presentes en el árbol al reiniciar; separarlas añadiría trabajo sin beneficio. No tocan código de producto de RF-98; la CI ignora `docs/**` y `**/*.md`. Se registran como deuda de higiene aceptada, no como defecto.
- **Estado:** resuelta.

## D-11 — Telemetría del revisor independiente por encima del pico

- **Fecha:** 2026-12-03
- **Hecho:** el revisor fresco (`d0b7ce33-50d`) cerró con 54 llamadas y pico 157 k tokens (> 150 k); ALERT de telemetría. El reconciler (`c5d8d1e9-3e4`) quedó ok (53 llamadas, 149 k).
- **Resolución (orquestador):** la revisión estaba completa (veredicto `verified`, 0 bloqueantes, AC-134…139 `verified`) y no quedaba trabajo de revisión que dividir; la regla de split aplica al trabajo restante de un milestone, no a una revisión concluida. Se acepta la desviación (precedente D-09) y se registra. Los 5 hallazgos no bloqueantes se corrigieron y verificaron con tests objetivo (27 OK + 267 OK); la pregunta I-06 se resolvió en D-10.
- **Estado:** aceptada.

## Riesgos

- **R-01. Desalineación entre índices NFKD/`casefold` y texto original saneado.** Caracteres como `ß` (1→2 en `casefold`), `ﬁ` (1→2 en NFKD) o combinaciones con diacríticos cambian la longitud entre el texto original y el plegado. Mitigación: construir un mapa carácter-a-carácter (`norm_to_orig`) durante el plegado en `matches.py` y cubrir todos esos casos explícitamente en `UT-SR-26`.
- **R-02. Corte de URLs en los bordes de la ventana de contexto.** Ajustar los extremos a límites de palabra podría partir una URL o perder su esquema. Mitigación: usar `output.find_urls` sobre el texto saneado antes de recortar la ventana y expandir/ajustar los bordes para que ninguna URL intersectada quede partida por la mitad, verificado en `UT-SR-26` y `UT-SR-28`.
- **R-03. Divergencia entre `in: "quoted"` y `strip_quoted_text`.** Reimplementar heurísticas de citas produciría discrepancias en respuestas, reenviados `FW:` o marcas de reenvío. Mitigación: compartir exactamente el mismo cálculo de regiones removidas (`output.quoted_spans`) con `strip_quoted_text`.
- **R-04. Lecturas adicionales de cuerpo en Outlook o Apple Mail.** Si `_build_messages` no reutiliza `_cached_body(row)` cuando `include_matches=True`, se abriría cada mensaje dos veces. Mitigación: reutilizar `_cached_body(row)` (que ya almacena `_body_text`, `_body_quote_segments` y `_body_reply_evidence` desde `_scan_bodies`) y verificar `scan.messages_read` igual que sin `--matches` en `UT-SR-26`.

## Respuestas del dueño

- **2026-12-02 — Aprobación de unidad y plan:** Ariel Salazar Hinojosa aprueba `docs/changes/search-matches.md` (`RF-98`, `AC-134…AC-139`) y el plan `docs/plan/search-matches/` sin corrida adicional de `--check`.
- **2026-12-02 — Delegación de HITL y modelo:** el dueño ordena implementar con el orquestador como supervisor, lanzando los subagentes implementadores con `deepseek-account/deepseek-flash` (DeepSeek-V4.1-Flash), y delega en el orquestador la resolución de dudas y problemas de los subagentes con la solución más sencilla (registrada aquí como decisión aplicada).
- **2026-12-02 — Worktrees ignorados y reinicio:** el dueño modifica `RULES.md` y la skill `mplan` para usar worktrees en `.worktrees/m<NN>` dentro del checkout principal (ignorados en `.gitignore`), borrados inmediatamente tras el merge, y ordena reiniciar la ejecución desde cero. Aplicado en commit `7a7a282`.
