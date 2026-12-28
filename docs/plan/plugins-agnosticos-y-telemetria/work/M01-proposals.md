# Propuestas M01 — documentos compartidos y migraciones diferidas

Documento de propuestas para el orquestador; no modifica documentos compartidos.

## 1. `docs/tests/log-output.md`

**Tabla: Alta propuesta de UT-OUT-07**

| Bloque | Contenido propuesto |
|---|---|
| Título | `#### UT-OUT-07 — Primitivas de plataforma, errores planos y warnings extensibles` |
| Requisitos y archivo | `Requisitos: RF-112, RF-116, AC-179, AC-186, AC-187 · Archivo: tests/test_platform_errors.py` |
| Casos | `.01` sobre plano de 1 fallo, `hint` nulo y saneado; `.02` gramática `core`/`driver`/`driver\|plugin_code`, descarte de `plugin_code` inválido; `.03` `build_error_payload` de 1 y N fallos, deduplicación, lista vacía rechazada y `code` desconocido ⇒ `E_INTERNAL`; `.04` `E_CLIENT_NOT_RUNNING` (exit 6), `E_CLIENT_BUSY` (exit 5), ausencia de `E_OUTLOOK_NOT_RUNNING`/`E_DB_BUSY`/`E_ACCOUNT_LABELS_UNAVAILABLE` y validación de `plugin_code`; `.05` `W_PLUGIN_UNAVAILABLE` con y sin `plugin_code` y saneado; `.06` agrupación genérica de códigos de plugin (`W_EMLX_*`, `W_ACCOUNT_LABELS_UNAVAILABLE`, `W_BODY_NOT_LOCAL`, `W_STORE_EXCLUDED`, `W_PLUGIN_UNAVAILABLE`) por detalle; `.07` validación `W_[A-Z0-9_]{1,62}`; `.08` `is_windows`, `supports_posix_permissions`, `path_limits` y respaldo `pathconf`; `.09` permisos privados `0600`/`0700` y `fchmod`; `.10` bloqueo `fcntl`/`msvcrt`; `.11` límite de `argv` Windows/POSIX y respaldo `ARG_MAX`; `.12` soporte ANSI en consola (no-Windows, Windows con entorno, VT simulado y respaldo); `.13` flags `subprocess` sin ventana y `stream_isatty`; `.14` ausencia de referencias a clientes en `_platform.py`, `errors.py` y `warnings.py`. |

**Tabla: Ajustes propuestos en UT-OUT-05**

| Caso | Ajuste propuesto |
|---|---|
| `.04` | Retirar `W_BODY_NOT_LOCAL` y `W_EMLX_MISSING`; el caso queda para `W_REPLY_TO_MISMATCH`, `W_HTML_NO_TEXT` y `W_ATTACHMENTS_UNAVAILABLE`. |
| `.05` | Retirar `W_EMLX_CORRUPT`; el caso queda para `W_BODY_UNREADABLE` en formas `in <uid>` y `for uid <uid>`. |
| `.07` | Mencionar `W_PLUGIN_UNAVAILABLE` como código genérico con respaldo al detalle y la validación `W_[A-Z0-9_]{1,62}`. |
| `.09` | Sustituir la agrupación específica de `W_STORE_EXCLUDED` por la agrupación genérica de códigos de plugin repetidos por su detalle. |

## 2. `docs/tests/acceptance-matrix.md`

**Tabla: Avance propuesto de la matriz de aceptación**

| AC | Cambio propuesto en la fila |
|---|---|
| AC-179 | Añadir `UT-OUT-07.08–.14` como cobertura parcial de M01 (primitivas de `_platform.py` y ausencia de referencias a clientes en los 3 módulos tocados); conservar `UT-LOG-03` y `UT-BE-06` para el cierre en M03/M16. |
| AC-186 | Añadir `UT-OUT-07.01–.04` como cobertura parcial de M01 (sobre plano, gramática y códigos generalizados); conservar `UT-ERR-05`, `UT-CLI-28` y `test_mcp_server` para M02/M13/M14a/M15. |
| AC-187 | Añadir `UT-OUT-07.05–.07` y `.14` como cobertura parcial de M01 (validación `W_*`, `W_PLUGIN_UNAVAILABLE` y agrupación genérica); conservar `UT-PL-07`, `test_apple_mail_plugin` y `test_outlook_plugin` para M02/M05–M08/M11. |

## 3. `docs/changes/arquitectura-plugins-agnostica.md`

**Tabla: Avance parcial propuesto de RC-20 y RC-25**

| RC | Propuesta |
|---|---|
| RC-20 | Anotar avance parcial en M01: `errors.py` ya usa el sobre plano, la gramática `core`/`driver`/`driver\|plugin_code`, `E_CLIENT_NOT_RUNNING` (exit 6) y `E_CLIENT_BUSY` (exit 5), retira `E_DB_BUSY`, `E_ACCOUNT_LABELS_UNAVAILABLE` y `E_OUTLOOK_NOT_RUNNING`, y valida `plugin_code` `[A-Z0-9_]{1,64}`. El diccionario del PRD y los consumidores se cierran en M13/M14a/M16. |
| RC-25 | Anotar avance parcial en M01: `warnings.py` retira los códigos de cliente y helpers asociados, añade `W_PLUGIN_UNAVAILABLE` con `plugin_unavailable_warning(...)`, valida `W_[A-Z0-9_]{1,62}` y agrupa cualquier `W_*` de plugin por su detalle. El catálogo del PRD y los documentos consumidores se cierran en M16. |

## 4. `TRAZABILIDAD.md`, `MASTER-PLAN.md` y `BITACORA.md`

- Marcar M01 como completado tras el merge del lote 1 y registrar el commit de cierre.
- Anotar que AC-179, AC-186 y AC-187 reciben cobertura parcial en M01 (UT-OUT-07) y se cierran en M13/M14a/M15/M16.

## 5. Migraciones diferidas de consumidores (fuera del ámbito de M01)

**Tabla: Consumidores pendientes de migrar**

| Archivo | Punto | Cambio requerido | Milestone previsto |
|---|---|---|---|
| `src/mailquery/cli.py` | `_show_failure` (~L1133), `_report_error` (~L3122-3125) | Leer el sobre plano (`payload["errors"]`, `payload["hint"]`); para `failed[]` derivar `code`/`message`/`hint` de la línea de error o conservar `exc.code`/`exc.message`. | M13 |
| `src/mailquery/mcp_server.py` | `error.to_payload(tool)` (~L572) | Adaptar la respuesta MCP al sobre plano y a `errors[]`; usar `E_CLIENT_NOT_RUNNING`. | M14a |
| `src/mailquery/mcp_server.py` | `SubprocessToolRunner.run` (~L114), `_check_argv_length` (~L390), `_arg_max` (~L418) | Delegar en `_platform.subprocess_window_kwargs()` y `_platform.command_line_fits(...)`/`command_line_limit()`. | M14a |
| `src/mailquery/store.py` | ~L292, L305, L328 | Sustituir `E_DB_BUSY` por `E_CLIENT_BUSY`. | M05/M06 (módulo movido a `mailquery_plugins.apple_mail`) |
| `src/mailquery/backends/apple_mail.py` | ~L1018 | Sustituir `E_DB_BUSY` por `E_CLIENT_BUSY`; emitir `W_EMLX_*` por el mecanismo genérico de warnings de plugin. | M05/M06 |
| `src/mailquery/backends/outlook_com.py` | `outlook_not_running` (~L296) | Sustituir `E_OUTLOOK_NOT_RUNNING` por `E_CLIENT_NOT_RUNNING` (y `Reason.CLIENT_NOT_RUNNING` con `plugin_code` cuando aplique). | M07/M08 |
| `src/mailquery/init_wizard.py` | ~L248-249 | Sustituir la comprobación de `E_OUTLOOK_NOT_RUNNING` por `E_CLIENT_NOT_RUNNING`. | M10 |
| `src/mailquery/config.py` | ~L307, L545 | Retirar `E_ACCOUNT_LABELS_UNAVAILABLE`; `apple_mail` emite `W_ACCOUNT_LABELS_UNAVAILABLE` por el mecanismo genérico y una etiqueta no resuelta usa `E_CONFIG_ACCOUNT_UNKNOWN`. | M09 |
| `src/mailquery/search.py` | ~L2818-2819 | Retirar `W_STORE_EXCLUDED` y `excluded_stores` conforme a `AccountRow.excluded_reason`; el agrupado genérico actual ya no compacta ese código a `<store> (<reason>)`. | M11 |
| `tests/test_outlook.py`, `tests/test_plugins.py`, `tests/test_cli.py`, `tests/test_doctor.py`, `tests/test_config.py`, `tests/test_init_wizard.py`, `tests/test_search.py`, `tests/test_store.py`, `tests/test_mcp_server.py`, `tests/test_content_wiring.py`, `tests/test_warnings_search.py` | Aserciones del sobre `error: {...}`, de `E_OUTLOOK_NOT_RUNNING`/`E_DB_BUSY`/`E_ACCOUNT_LABELS_UNAVAILABLE` y de compactación específica de warnings de cliente. | Migrar a sobre plano, códigos generalizados y agrupado genérico. | M13/M14a/M15a–M15e/M17 |
| `README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `docs/prd/*`, `docs/INTERFACES.md`, `scripts/install.ps1` | Referencias a códigos retirados, sobre antiguo y catálogo de warnings de clientes. | Actualizar a sobre plano, `E_CLIENT_NOT_RUNNING`/`E_CLIENT_BUSY` y `W_PLUGIN_UNAVAILABLE`. | M16 |

## 6. Notas para el orquestador

- No hay contradicciones bloqueantes.
- `E_CLIENT_BUSY` ya existía en el exit 5 y se conserva; `E_DB_BUSY` se retira sin alias de compatibilidad porque el nombre contiene el cliente y AC-186 exige su ausencia. `E_OUTLOOK_NOT_RUNNING` tampoco admite alias por el mismo motivo.
- `warnings.py` conserva las reglas genéricas de compactación del núcleo (`W_SENDER_AUTH_FAILED`, `W_EXTERNAL_LINKS`, `W_SCRIPT_LINK`, `W_LONG_URL`, `W_NON_ASCII_DOMAIN`, `W_HIDDEN_CONTENT`, `W_REPLY_TO_MISMATCH`, `W_HTML_NO_TEXT`, `W_ATTACHMENTS_UNAVAILABLE`, `W_BODY_UNREADABLE`, `W_ATTACHMENT_ACTIVE_CONTENT`); solo se retiraron las reglas y constantes ligadas a códigos de cliente.
