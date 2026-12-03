# Propuestas M02 — Cambios en documentos compartidos

El subagente no escribe documentos compartidos: estas son las propuestas para
que el orquestador las aplique en la integración del lote.

## 1. `docs/tests/search.md` — quitar la marca `[pendiente]`

En las tablas de `UT-SR-27`, `UT-SR-28` y `UT-SR-29` (líneas ~351–397), quitar
el prefijo `[pendiente] ` de la columna «Verifica» en **las 21 filas**:

- `UT-SR-27`: `.01`–`.08` (8 filas).
- `UT-SR-28`: `.01`–`.06` (6 filas).
- `UT-SR-29`: `.01`–`.07` (7 filas).

Las filas `UT-SR-27`/`UT-SR-28`/`UT-SR-29` ya están registradas con archivo
`tests/test_search_matches.py`, que ahora existe y pasa (21 tests). No se
propone cambiar los textos ni los tipos (P/B/N).

## 2. `docs/tests/TEST-CATALOG.md` — añadir el archivo nuevo

En la fila del grupo `UT-SR` (o la fila de `tests/test_search.py` si el catálogo
agrupa por archivo), añadir `tests/test_search_matches.py` con la descripción:
«`--matches` en `search` extremo a extremo (Apple Mail, Outlook y plugin),
URLs/seguridad/combinación y validación previa `E_USAGE`». Mantener el orden
alfabético/natural de la tabla.

## 3. `docs/tests/acceptance-matrix.md` — ACs cubiertos

Marcar como cubiertos, con `tests/test_search_matches.py` como evidencia:

| AC | Tests |
|---|---|
| AC-134 | `UT-SR-27.01`–`.04`, `.06` |
| AC-135 | `UT-SR-27.04`–`.08` |
| AC-136 | `UT-SR-27.08` |
| AC-137 | `UT-SR-28.01`–`.03` |
| AC-138 | `UT-SR-29.01`–`.05` |
| AC-139 | `UT-SR-28.04`–`.06`, `UT-SR-29.06`, `.07` |

## 4. `docs/plan/search-matches/DECISIONS.md` — registrar la resolución de D-08

Añadir (o completar) la entrada de D-08 con:

- `wildcard_to_regex`, `matches` y `_fold` viven en `search_filters.py` y
  delegan en `matches.wildcard_to_regex`, `matches.matches` y
  `matches.fold_text`; los nombres públicos permanecen en `search_filters.py`.
- El saldo de `search.py` (≤ 3393) se compensó extrayendo `stripped_body` y
  `body_snippet` a `matches.py` e inlineando `_rendered_body`. `matches.py`
  crece de 335 a 375 líneas, aceptado por ser lógica pura de cuerpo/ventana.
- `_SEARCH_EPILOG` sigue en `cli_help.py` (77 líneas).

## 5. `docs/plan/search-matches/TRACEABILITY.md` — M02

Añadir la fila de M02 con: AC-134…AC-139, tests `UT-SR-27.01`–`UT-SR-27.08`,
`UT-SR-28.01`–`UT-SR-28.06`, `UT-SR-29.01`–`UT-SR-29.07`, evidencia
`docs/plan/search-matches/evidence/M02.md`, y las decisiones D-03/D-08.

## 6. `docs/plan/search-matches/LOG.md` — entrada de ejecución

Añadir la entrada de M02: commit base `c590b4c`, rama
`feature/search-matches-m02`, suite `Ran 2086`, `OK (skipped=9)`, exit 0
(cobertura `Ran 2086`, `OK (skipped=8)`), cobertura total 93.6 %, un solo
lanzamiento (sin relanzamientos), sin fallos abiertos.

## 7. `docs/changes/search-matches.md` — RC-01…RC-09

Nada que aplicar en M02: la transición de `SPEC` a `implementado` la ejecuta el
orquestador en Fase 3 Cierre.

## 8. Brief M02

Actualizado por el subagente en su propio archivo (commit base, línea base,
luces de fase y registro de progreso). Propuesta: al integrar, archivar el
brief con la evidencia como hizo M01.
