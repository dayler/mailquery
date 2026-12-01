# Propuestas de M02 sobre documentos compartidos

Estas propuestas las aplica el orquestador (único escritor de documentos compartidos); M02 no toca
`docs/changes/`, `docs/prd/` ni `docs/tests/`.

## 1. Filas `RC-*` de `docs/changes/search-max-age.md`

**Tabla: Estado propuesto de las filas RC tras M02**

| RC | Cambio propuesto |
|---|---|
| RC-03 | Avanzado: el núcleo ya no emite `E_UNBOUNDED_SCAN` (retirado `_require_bounded_scan` en `src/mailquery/search.py`); se mantienen `[search].max_scan` (`E_SCAN_TOO_LARGE`, exit 4), `scan.candidates`, `scan.messages_read` y la extensión a `--to`/`--cc` en Windows. |
| RC-05 | Avanzado: las exclusiones no emiten `E_UNBOUNDED_SCAN` y siguen sin contar como candidatos (cubierto por `UT-SR-23.12/13`). |
| RC-07 | Avanzado (parte CLI): `--since` es obligatorio en el parser de `search` y `--since`/`--until` anteriores a `now - max_age` fallan con `E_TIME_OUT_OF_RANGE` (exit 4) antes de abrir el cliente. |
| RC-08 | Avanzado (parte CLI): el ejemplo de consulta rechazada pasa de `E_UNBOUNDED_SCAN` a `E_TIME_OUT_OF_RANGE`. |
| RC-09 | Avanzado: `_EXIT_ERRORS[4]` en `src/mailquery/errors.py` sustituye `E_UNBOUNDED_SCAN` por `E_TIME_OUT_OF_RANGE`. |
| RC-10 | Avanzado (parte CLI): `mailquery search --help` documenta `--since` obligatorio, `[search].max_age` (default `"1y"`, `"none"`) y la recomendación de `3mo`; retirada la mención al acotamiento obligatorio de `--text` y a `E_UNBOUNDED_SCAN`. |
| RC-11 | Avanzado (parte CLI): el orden de validación implementado es presencia de `--since` (`E_USAGE`), formato de `--since`/`--until` (`E_BAD_TIME`) y resto de argumentos en la validación previa; después `config.toml` (`E_CONFIG_INVALID`); después, antes del lock y de abrir drivers, el tope `[search].max_age` (`E_TIME_OUT_OF_RANGE`). |
| RC-12 | Corregir el estado de la fila a `implementado` (a secas). El texto actual `implementado (configuración M01; tope en `search` y MCP en M02/M04)` no está en `ROW_STATES["aprobado"]` y hace fallar `test_doc_15_08_reconciliation_table` en la punta del lote (preexistente al lanzar M02; ver evidencia). Si se prefiere, estado `pendiente` hasta que M04 termine la parte MCP. |
| RC-13 | Avanzado (parte código): el criterio AC-120 (protección de `--text`/`--to`/`--cc`) ya no depende de `E_UNBOUNDED_SCAN`; queda cubierto por `E_SCAN_TOO_LARGE` + `--since` obligatorio. |
| RC-14 | Avanzado (parte código): `--since` obligatorio, `[search].max_age` (default `"1y"`), `E_TIME_OUT_OF_RANGE` (exit 4) y retiro de `E_UNBOUNDED_SCAN` de `src/`. |

Los puntos de MCP de RC-04, RC-07 y RC-08 y la parte de documentación de RC-10/RC-14 (README,
`config.example.toml`, SKILL.md) siguen pendientes (M03/M04).

## 2. Grupos nuevos en el catálogo y la matriz de aceptación

- **`docs/tests/cli-config.md`:** activar el grupo `UT-CLI-22` (`--since` obligatorio y tope
  `[search].max_age` en la CLI; requisitos RF-96, AC-123, AC-124, AC-126, AC-128) con los casos
  `UT-CLI-22.01`…`UT-CLI-22.07` implementados en `tests/test_cli.py` (clase `SearchMaxAgeCliTests`),
  girando las marcas `[pendiente]`.
- **`docs/tests/search.md`:** activar el grupo `UT-SR-24` (tope `[search].max_age` en el núcleo de
  `search`; requisitos RF-96, RF-15, AC-124, AC-125, AC-128) con los casos `UT-SR-24.01`…`UT-SR-24.08`
  implementados en `tests/test_search.py` (clase `SearchMaxAgeTests`), girando las marcas
  `[pendiente]`.
- **`docs/tests/acceptance-matrix.md`:** girar las celdas de AC-123, AC-124, AC-125, AC-126 y AC-128
  que citan `UT-CLI-22.*` y `UT-SR-24.*` (las filas ya referencian esos IDs; basta con quitar los
  `[pendiente]` que correspondan).

## 3. Retiros en `docs/tests/retired.md`

Retirar los casos de `E_UNBOUNDED_SCAN` ya eliminados o adaptados en M02:

- `UT-SR-03.01`, `UT-SR-03.02` y `UT-SR-03.03` (acotamiento mínimo de `--text`; `--since` es ahora
  obligatorio). Se mantienen activos `UT-SR-03.04`, `UT-SR-03.05` y `UT-SR-03.06`, actualizados con
  `--since`.
- `UT-SR-23.11` (`--text` con solo exclusiones era `E_UNBOUNDED_SCAN`).
- El caso `E_UNBOUNDED_SCAN` de `UT-GRP-05.05` (`--count --text` sin acotamiento); el caso
  `E_SCAN_TOO_LARGE` del mismo ID sigue activo, actualizado con `--since`.
- `OL-24.01` (`--to` sin acotamiento) y `OL-24.02` (`--text` sin acotamiento). `OL-24.03` se
  actualiza (un solo `E_SCAN_TOO_LARGE` nombrando `--text` y `--to`) y el resto de `OL-24`
  (`OL-24.04…`) sigue activo.

## 4. Actualizaciones de aserciones en `docs/tests/cli-config.md`/`search.md`/`acceptance-matrix.md`

- `UT-CLI-09.01` pasa a mapear `E_TIME_OUT_OF_RANGE` → exit 4 (sustituyendo la fila de
  `E_UNBOUNDED_SCAN`).
- `UT-ATC-09.04` y `UT-CLI-22.07` reflejan la nueva ayuda de `search` (sin `E_UNBOUNDED_SCAN`, con
  `--since` obligatorio, `[search].max_age`, `E_TIME_OUT_OF_RANGE` y `3mo`).
- `DOC-25.01/02` ya no exigen los textos «Exclusions do not narrow» / «No acotan» / «do not narrow
  `--text`» en READMEs y SKILL.md (M03 renueva esos documentos).
- `OL-30` (sweep de solo lectura) ejecuta cada búsqueda con `--since` y su matriz de errores de
  salida 4 pasa a `E_TIME_OUT_OF_RANGE`.
- Nota: `src/mailquery.egg-info/PKG-INFO` (artefacto de empaquetado generado) conserva menciones de
  `E_UNBOUNDED_SCAN` hasta que M03 renueve el README; fuera del alcance de M02.