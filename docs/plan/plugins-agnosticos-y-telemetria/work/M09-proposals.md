# Propuestas de M09 — documentos compartidos

M09 no modifica documentos compartidos; estas propuestas son para el orquestador y los hitos consumidores (M10, M11, M13, M15a, M15b, M16).

## Avance de unidades de cambio

**Tabla: Propuestas de avance de RC-04, RC-06 y RC-29**

| Unidad | Documento destino | Propuesta | Evidencia |
|---|---|---|---|
| RC-04 | `docs/prd/15-configuracion.md` (`### 15.2`, `### 15.3`) | Avance: todo bloque `[scope."<driver>:<cuenta>"]` exige `<driver>:` válido (`[a-z0-9_]{1,64}`); omitir el prefijo falla con `E_CONFIG_INVALID` (exit 2) y hint `<driver>:<cuenta>`; el prefijo malformado sigue siendo `E_DRIVER_UNKNOWN` y el bien formado no instalado también. Se retira la inferencia por SO del núcleo de configuración. Pendiente M10: argumentos de cuenta CLI (`config add`/`remove`, `init --yes --account`). | `evidencia/M09.md`; `src/mailquery/config_schema.py`, `src/mailquery/config.py` |
| RC-06 | `docs/prd/09-arquitectura.md` (`### 9.2`), `docs/prd/15-configuracion.md` (`### 15.1`) | Avance: `pyproject.toml` registra `apple_mail` y `outlook` en `[project.entry-points."mailquery.backends"]` apuntando a `mailquery_plugins.*` e incluye `src/mailquery_plugins` en `[tool.coverage.run].source`; `tests/test_packaging.py` valida los entry points directamente desde `pyproject.toml` sin fallback estático. Pendiente M16: refresco editable del orquestador en el checkout principal y `UT-BE-06`. | `evidencia/M09.md`; `pyproject.toml`, `tests/test_packaging.py` |
| RC-29 | `docs/prd/15-configuracion.md` (`### 15.2`–`### 15.6`) | Avance: prefijo obligatorio y `AccountRow.excluded_reason` implementados en la tríada; la cuenta declarada con `excluded_reason` se omite sin `E_CONFIG_ACCOUNT_UNKNOWN` y sin duplicar `W_STORE_EXCLUDED`; `E_ACCOUNT_LABELS_UNAVAILABLE` se retira del núcleo (etiqueta no resuelta ⇒ `E_CONFIG_ACCOUNT_UNKNOWN`; UUID y prefijo ≥ 8 de drivers reservados resuelven). Pendiente M16: ejemplos de `docs/config.example.toml`, catálogo y PRD. | `evidencia/M09.md` |

## Pruebas y trazabilidad

**Tabla: Propuestas de catálogo de pruebas para M09**

| Archivo | Caso | Propuesta | Motivo |
|---|---|---|---|
| `docs/tests/packaging.md` | PKG-01.02 | Reescribir: valida los entry points en `pyproject.toml` y la resolución con metadatos inyectados; la comparación con `importlib.metadata` se omite si no hay distribución instalada (CI) o si corre en un worktree con metadatos editables desactualizados. | Se retira el fallback estático (M04); el orquestador refresca `.venv` en el checkout principal tras integrar M09. |
| `docs/tests/packaging.md` | PKG-03.03 | Añadir: `[tool.coverage.run].source == ["src/mailquery", "src/mailquery_plugins"]`. | AC-180. |
| `docs/tests/plugins.md` | UT-PL-11 (.01–.04) | Alta del grupo en `tests/test_config_reorg.py`: .01 bloque sin prefijo ⇒ `E_CONFIG_INVALID` (exit 2) con hint `<driver>:<cuenta>`; .02 bloque prefijado conserva `driver`/`account`; .03 `excluded_reason` omite la cuenta declarada sin `E_CONFIG_ACCOUNT_UNKNOWN` ni entrada en `excluded` (sin doble `W_STORE_EXCLUDED`); .04 etiqueta no legible ⇒ `E_CONFIG_ACCOUNT_UNKNOWN` y el UUID resuelve. | AC-185, RF-115, RF-118, AC-187. |
| `docs/tests/cli-config.md` | UT-CFG-09.15 | Alta: `apply_config_change` rechaza `[scope."<cuenta>"]` sin prefijo con `E_CONFIG_INVALID` (exit 2) y hint `<driver>:<cuenta>`, sin tocar disco. | AC-185. |
| `docs/tests/plugins.md` | UT-DRV-01.02/.03/.04 | Retirar `.02` (ya no hay driver nativo por SO; bloque sin prefijo ⇒ `E_CONFIG_INVALID`); en `.03`, la etiqueta con `:` sin prefijo ahora es `E_CONFIG_INVALID` (falta el prefijo); `.04` se conserva: prefijo malformado ⇒ `E_DRIVER_UNKNOWN`. | RF-115, AC-185. |
| `docs/tests/plugins.md` | UT-DRV-02.04 | Actualizar: store excluido declarado se omite por `AccountRow.excluded_reason` sin `excluded_stores`; el aviso `W_STORE_EXCLUDED` lo emite el plugin. | RF-118, AC-187. |
| `docs/tests/acceptance-matrix.md` | AC-180, AC-185 | Avance: AC-180 pendiente de refresco editable/`UT-BE-06` (M16) y de retirar el guard de `test_packaging.py` (M13/M15); AC-185 pendiente de argumentos CLI (M10), `uid`/`state`/`new` (M11/M13) y tests legados (M15a/M15b). | Estado real tras M09. |

## Coordinación y registro

**Tabla: Propuestas de coordinación para hitos consumidores**

| Tema | Propuesta | Hitos afectados |
|---|---|---|
| Resolución (c) del orquestador | Registrar en `BITACORA.md`/`DECISIONES.md`: `tests/test_packaging.py` usa guard tolerante de `mailquery.cli` y `@unittest.skipIf` en DOC-17.03/DOC-28.01 mientras `cli → config_cli` no importe; el guard se retira cuando M10/M13 arreglen la cadena. Deuda de limpieza en `work/M09-handoff.md`. | M13/M15 |
| Firma de configuración | `resolve_scope`/`declared_drivers`/`driver_in_scope`/`require_driver_in_scope` sin `native=`; `_resolve_account(key, accounts, *, opaque=False)` sin `labels_available`; `AccountRow.excluded_reason` sustituye `excluded`/`store_index`/`labelled`. | M10, M11, M13, M15 |
| Sink de warnings | Construir y cablear `PluginContext(emit_warning=...)` en `config_cli.py`/`init_wizard.py` (M10), `search.py` (M11) y `cli.py` (M13); el aviso del plugin entra como `"<code>: <detail>"`. No reañadir `W_STORE_EXCLUDED` desde `resolve_scope`/`excluded`. | M10, M11, M13 |
| Refresco editable | Tras integrar M09, el orquestador ejecuta `.venv/bin/python -m pip install --no-deps --no-build-isolation -e .` en el checkout principal y luego `python3 scripts/run-test.py one tests/test_packaging.py` para confirmar `importlib.metadata`. Nunca en el worktree. | Orquestador |
| Documentación de ejemplo | `docs/config.example.toml` aún muestra ejemplos y comentarios de `[scope]` sin prefijo (hoy comentados; `DOC-26.01` pasa); actualizar a `<driver>:<cuenta>` y retirar el texto de "driver nativo". | M16 |
