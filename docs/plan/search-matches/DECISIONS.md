# Decisiones, riesgos y respuestas del dueño — search-matches

## Decisiones abiertas

- **D-01 (bloquea fase 0).** `docs/changes/search-matches.md` está en estado `borrador`, con `Aprobación: —` y marcadores provisionales (`RF-x1`, `AC-x1…AC-x6`). Según `docs/changes/PROTOCOLO.md`, una unidad solo puede implementarse cuando el dueño la aprueba, reserva sus IDs definitivos y la integra en `develop`. Antes de abrir la rama de unidad y lanzar M01 debe aprobarse la unidad y sustituirse los marcadores `RF-x1`/`AC-x1…AC-x6` en la unidad y en las referencias de tests.

## Decisiones aplicadas

- **D-02.** Toda la lógica nueva de localización, mapeo de índices normalizados→saneados, conteo de `hits`, ventana de contexto y clasificación `in` vive en el módulo nuevo `src/mailquery/matches.py` (≤ 800 líneas, ≤ 120 caracteres, ≤ 4 niveles de anidamiento) para cumplir los límites de `CLAUDE.md` y mantener el núcleo desacoplado.
- **D-03.** Los archivos legados por encima del límite de 800 líneas totales (`output.py`: 1.931, `search.py`: 3.507, `cli.py`: 3.423 en commit `4dcb1a4`) no crecen:
  - En M01, `output.py` expone `quoted_spans(...)` reutilizando la lógica de `strip_quoted_text`, y se extraen `quoted_marker`, `_marker_safe_cut`, `truncate_body` y `make_snippet` a `matches.py` (re-exportados al final de `output.py` para evitar importaciones circulares y mantener compatibilidad total) para garantizar saldo ≤ 0 líneas en `output.py`.
  - En M02, `search.py` delega `wildcard_to_regex`, `matches` y `_fold` a `matches.py` (re-exportando `wildcard_to_regex` y `matches` en `search.py`) para garantizar saldo ≤ 0 líneas en `search.py`.
  - En M02, `cli.py` extrae `_grouping_selection` (ampliado con la validación previa de `--matches` en una rama `if` independiente para no alterar el mensaje de error verificado por `UT-GRP-05.04`) a `src/mailquery/cli_validation.py` para garantizar saldo ≤ 0 líneas en `cli.py`.
- **D-04.** Todos los tests nuevos se añaden en módulos nuevos (`tests/test_matches_engine.py`, `tests/test_search_matches.py`, `tests/test_mcp_matches.py`, cada uno ≤ 1.050 líneas) y `DOC-27` en `tests/test_packaging.py` (622 líneas totales, muy por debajo del tope de 1.050) para no hacer crecer `tests/test_search.py` (3.880) ni `tests/test_mcp_server.py` (1.989).
- **D-05.** En el caso borde de un patrón compuesto únicamente por comodines `*` (por ejemplo `--text "*"` o `--text "**"`), al recortar los `*` iniciales y finales queda una cadena vacía: `matches.py` lo trata de forma determinista y sin bucles infinitos en `re.finditer`, situando la ventana al inicio del cuerpo con `hits: 1` e `in` según el carácter 0 del cuerpo saneado.
- **D-06.** `docs/tests/search.md` (303 líneas) y `docs/tests/docs-packaging.md` (308 líneas) superan el tope orientativo de 300 líneas del catálogo; el orquestador decidirá al aplicar propuestas si añadir las filas en esos archivos (como lista "Documentos consumidores" de `SPEC`) o partir el área según `docs/tests/TEST-CATALOG.md`.

## Riesgos

- **R-01. Desalineación entre índices NFKD/`casefold` y texto original saneado.** Caracteres como `ß` (1→2 en `casefold`), `ﬁ` (1→2 en NFKD) o combinaciones con diacríticos cambian la longitud entre el texto original y el plegado. Mitigación: construir un mapa carácter-a-carácter (`norm_to_orig`) durante el plegado en `matches.py` y cubrir todos esos casos explícitamente en `UT-SR-25`.
- **R-02. Corte de URLs en los bordes de la ventana de contexto.** Ajustar los extremos a límites de palabra podría partir una URL o perder su esquema. Mitigación: usar `output.find_urls` sobre el texto saneado antes de recortar la ventana y expandir/ajustar los bordes para que ninguna URL intersectada quede partida por la mitad, verificado en `UT-SR-25` y `UT-SR-27`.
- **R-03. Divergencia entre `in: "quoted"` y `strip_quoted_text`.** Reimplementar heurísticas de citas produciría discrepancias en respuestas, reenviados `FW:` o marcas de reenvío. Mitigación: compartir exactamente el mismo cálculo de regiones removidas (`output.quoted_spans`) con `strip_quoted_text`.
- **R-04. Lecturas adicionales de cuerpo en Outlook o Apple Mail.** Si `_build_messages` no reutiliza `_cached_body(row)` cuando `include_matches=True`, se abriría cada mensaje dos veces. Mitigación: reutilizar `_cached_body(row)` (que ya almacena `_body_text`, `_body_quote_segments` y `_body_reply_evidence` desde `_scan_bodies`) y verificar `scan.messages_read` igual que sin `--matches` en `UT-SR-26`.

## Respuestas del dueño

Ninguna todavía.
