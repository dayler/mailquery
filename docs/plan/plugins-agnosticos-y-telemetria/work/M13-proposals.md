# Propuestas M13 — CLI (`cli_doctor`, `cli`, `cli_help`), `doctor` y `--version` unificados

Documento de propuestas para documentos compartidos; no se modificó ningún documento fuera de `docs/plan/`. Evidencia de respaldo: `evidencia/M13.md` (rama `feature/plugins-agnosticos-y-telemetria-m13`, commit de código y tests `7d1eb54`).

## 1. Conciliación con el PRD (UC `docs/changes/arquitectura-plugins-agnostica.md`)

**Tabla: Propuestas de avance de RC para M13**

| RC | Documento / ancla | Propuesta | Evidencia |
|---|---|---|---|
| RC-05 | `06-requisitos-funcionales.md` (`RF-29`) | Avance: `mailquery --version` ya no emite `backend` y lista alfabéticamente todos los drivers desde metadata sin importarlos ni filtrarlos por SO (`mailquery <v> (Python <x>; <SO> <rel> <arch>; drivers: …)`). Queda la prosa de RF-29 en la conciliación de M16. | `src/mailquery/cli.py` (`_version_line`, `_VersionAction`), `tests/test_cli_unified.py` (`UT-CLI-28.07–.08`) |
| RC-07 | `06-requisitos-funcionales.md` (`RF-74`, `RF-79`, `RF-84`, `RF-91`, `RF-104`, `RF-105`, `RF-106`) | Avance: `doctor` unificado (solo 6 checks comunes en `checks[]` y todos los plugins declarados en `plugins[]` con `W_PLUGIN_UNAVAILABLE`), `mailboxes --account` con `<driver>:` obligatorio, JSON y `--text` sin `excluded_stores`, `mailboxes --text` sin `excluded_stores`, `<driver>:` en argumentos CLI (`show`, `attachment`, `--account`), sobre plano en CLI y `doctor` sobre plugins reales/externos. Quedan `mcp serve` con errores planos y `E_CLIENT_NOT_RUNNING` (M14a), citas HTML genéricas (M11/M12) y la prosa de los RF en M16. | `src/mailquery/cli_doctor.py`, `src/mailquery/cli.py`, `src/mailquery/cli_help.py`, `tests/test_cli_unified.py` (`UT-CLI-28.01–.15`), `tests/test_doctor.py` (`UT-DR-11.01–.06`) |
| RC-18 | `12.05-2-ejemplos-show-attachment.md` (`**Ejemplos de`) | Avance: la CLI emite el sobre plano `{ok, command, code, errors, hint}` para 1 o N fallos en `show`/`attachment` (incluidas varias líneas de driver en `show` y `<driver> [CODE\|PLUGIN_CODE]` en `attachment`); los fallos por uid en `show` van a `failed[]` con `{uid, code, message, hint}`. Queda convertir los ejemplos C–H y el `Error:` anidado en la prosa de `12.05-2` (M16). | `src/mailquery/cli.py` (`_report_error`, `_error_payload`, `_show_failure`), `tests/test_cli_unified.py` (`UT-CLI-28.01–.06`) |
| RC-21 | `12.07-ayuda.md` (`### 12.7 Ayuda`) | Avance: ayuda raíz y epílogos sin `backend`; ejemplo `--version` y `mailquery show <driver>:<native_id>`; `doctor --help` documenta diagnóstico y `--failures`; `--version` con drivers desde metadata. Queda la prosa de `12.07-ayuda.md` (M16). | `src/mailquery/cli.py` (`_ROOT_EPILOG`, ayuda de `--version`), `src/mailquery/cli_help.py` |
| RC-22 | `12.07-2-ayuda.md` (`Cada subcomando añade`) | Avance: ayuda de `attachment` exige `<driver>:<native_id>` y elimina la mención de uid legado del driver nativo; ejemplos de `show`/`attachment` generalizados a `<driver>:<native_id>`; `mailboxes`/`config`/`init` ya exigen `<driver>:` (M10). Nota: `mailboxes_text.py` conserva el ejemplo `apple_mail:` (fuera del ámbito de M13). Queda alinear la prosa de `12.07-2` y, si procede, generalizar ese ejemplo en M16. | `src/mailquery/cli_help.py`, `src/mailquery/cli.py`, `tests/help_expectations.py` |
| RC-23 | `12.08-doctor.md` (`**Tabla: Chequeos de`, `**Tabla: Chequeos propios`, `- **Dependencias:**`) | Avance: `doctor` unificado implementado: retira chequeos nativos de nivel superior, mantiene `python, home, driver, config, state, lock` en `checks[]` y todos los plugins declarados (incluidos `apple_mail` y `outlook`) en `plugins[]` con `doctor_checks()`, `config` propio, `plugin` fallido y `W_PLUGIN_UNAVAILABLE`; `--failures` filtra checks y plugins. Queda la prosa de `12.08-doctor.md` (M16). | `src/mailquery/cli_doctor.py`, `tests/test_doctor.py` (`UT-DR-01–09`, `UT-DR-11.01–.06`) |
| RC-24 | `12.09-version.md` (`### 12.9`) | Avance: implementado el formato sin `backend` y la lista alfabética de todos los entry points sin filtrar por SO; documentado en la ayuda de `--version`. Queda la prosa de `12.09-version.md` (M16). | `src/mailquery/cli.py` (`_version_line`), `tests/test_cli_unified.py` (`UT-CLI-28.07–.08`) |

**Notas de coordinación RC:** AC-179 (`event=start` sin `backend=`) y AC-182/AC-183/AC-185/AC-186/AC-187/AC-188/AC-189 se avanzan o completan en la CLI con `UT-CLI-28` y `UT-DR-11` (sección 4); RC-28 (logs `event=start` sin `backend=`) y RC-25 (`W_PLUGIN_UNAVAILABLE` en el catálogo) pueden registrarse también como avance con `UT-CLI-28.05/.09` y `UT-DR-11.03/.06`, aunque la prosa de `14-logs.md` y `12.10-warnings.md` siga en M16.

## 2. Catálogo de pruebas: alta de `UT-CLI-28`

**Tabla: Propuesta de alta en `docs/tests/cli-config.md` (tras `UT-CLI-27`)**

| Grupo / caso | Tipo | Verifica |
|---|---|---|
| UT-CLI-28 — CLI unificada sobre plugins: sobre plano, `--version`, `--account` y carga diferida (AC-179, AC-182, AC-183, AC-184, AC-185, AC-186, AC-187, AC-188, AC-189) | — | Archivo: `tests/test_cli_unified.py`; `Requisitos: RF-114, RF-115, RF-116, RF-117 · Archivo: tests/test_cli_unified.py`; registro por entry points inyectado (`BackendRegistry`), sin tocar `~/.mailquery` real. |
| UT-CLI-28.01 | P | Un fallo de uso en `search` ⇒ sobre plano `{ok, command, code, errors, hint}` en orden, `ok: false`, `code: E_USAGE`, exit 2, una línea `core [E_USAGE]: …`, `hint` y eco en stderr; sin `error` anidado. |
| UT-CLI-28.02 | N | `config.toml` roto ⇒ sobre plano con una línea `core [E_CONFIG_INVALID]: …`, `hint` no nulo y exit 2. |
| UT-CLI-28.03 | N | `search`, `new` y `mailboxes` con dos plugins incompatibles ⇒ exit 3, `code` del primero `E_PLUGIN_INCOMPATIBLE`, dos líneas `bad_one`/`bad_two [E_PLUGIN_INCOMPATIBLE\|E_TEST_OS]: …` en orden, `hint` y eco en stderr. |
| UT-CLI-28.04 | N | `show` con dos uids de drivers que fallan agrega las dos líneas en `errors[]`; `attachment` de un uid de driver fallido da una línea `bad_one [E_PLUGIN_INCOMPATIBLE\|E_TEST_OS]: …`, `ok: false` y exit 3. |
| UT-CLI-28.05 | N | Plugin sano + incompatible en `[scope]`: `mailboxes` exit 0, `ok: true`, cuenta del sano y `W_PLUGIN_UNAVAILABLE: bad_one [E_PLUGIN_INCOMPATIBLE\|E_TEST_OS]: …` en `warnings`. |
| UT-CLI-28.06 | N | `show` con un uid legible y otro inexistente: `ok: true`, un mensaje y `failed[0]` con claves `uid, code, message, hint`, `E_USAGE` y «was not found». |
| UT-CLI-28.07 | P | `--version` lista alfabéticamente todos los entry points (`alpha 1.2.3, apple_mail 3.0.0, outlook 2.1.0, zeta 9.9.9`) desde metadata sin importarlos (`load_calls == 0`), con el formato exacto y sin `backend`. |
| UT-CLI-28.08 | P | Con `platform.system` simulado en Windows/Darwin/Linux, `--version` muestra la misma lista de drivers (sin filtro por SO). |
| UT-CLI-28.09 | P | `search`, `new` y `mailboxes` registran `event=start command=<c> drivers=graph` y ningún `backend=` en el log. |
| UT-CLI-28.10 | N | `mailboxes --account` sin `<driver>:` ⇒ `E_USAGE` exit 2, sobre plano, línea `core [E_USAGE]: …` y `hint` con `<driver>:`. |
| UT-CLI-28.11 | P | `mailboxes --account "<driver>:<label>"` filtra a esa cuenta y el payload no incluye `excluded_stores`. |
| UT-CLI-28.12 | P | Sin `[scope]`, `mailboxes` devuelve `accounts: []` + `W_NO_ACCOUNTS`, sin `excluded_stores` y sin importar plugins instalados no declarados. |
| UT-CLI-28.13 | P | En `search`, `new`, `mailboxes`, `doctor --json` y `show`, solo se carga el plugin declarado; un plugin instalado no declarado (con `import_error` forzado) nunca se importa. |
| UT-CLI-28.14 | N | `show` y `attachment` con un driver instalado no declarado ⇒ `E_ACCOUNT_NOT_IN_SCOPE` exit 2 con sobre plano y sin importarlo. |
| UT-CLI-28.15 | P | `doctor --json` sin `[scope]` ⇒ `plugins: []`, exactamente los 6 checks comunes y ningún plugin abierto. |

## 3. Catálogo de pruebas: actualización de `UT-DR-01–09` y alta de `UT-DR-11`

**Tabla: Propuesta de actualización en `docs/tests/doctor.md`**

| Grupo | Requisitos propuestos | Cambio propuesto |
|---|---|---|
| UT-DR-01 | AC-56, AC-184 | `.01` sin cambios; el payload sano ya incluye `plugins: []` y `warnings: []` (sin `not_evaluated`). |
| UT-DR-02 | AC-56, AC-184 | Reemplazar los escenarios nativos (TCC de Apple Mail / Outlook cerrado) por fallos de plugin: `.01` metadata de plugin inválida ⇒ `checks` solo `driver` (con `E_PLUGIN_INCOMPATIBLE`), `not_evaluated: []`, sección `plugins` con `plugin` `ok: false` y `config` `not evaluated: driver failed`, warning `W_PLUGIN_UNAVAILABLE`; `.02` constructor que falla ⇒ `checks: []`, sección con `plugin` y `config`; `.03` un `not evaluated: <causa concreta>` que no es `<chequeo> failed` se queda en `checks` del plugin y no en `not_evaluated` (D-05); `.04` exit 0 y `ok: true` en metadata inválida, fallo de open, fallo de `doctor_checks` y config rota. |
| UT-DR-03 | AC-56, AC-184 | `.01` sin cambios. `.02` con fallo de plugin: `Plugins:` con `[FAIL] plugin`, `not evaluated: config`, warning y sin `Checks:` ni `[ok]`. Alta de `.03`: fallo de nivel superior (`state.json` corrupto) ⇒ `Checks:` con `[FAIL] state` y `E_STATE_CORRUPT`, sin `Plugins:` ni `[ok]`. |
| UT-DR-04 | AC-56, AC-184 | `.01` sin cambios salvo confirmar `checks[]` con exactamente los 6 nombres comunes en orden, `plugins: []` y ausencia de `not_evaluated`; texto con `Result: 6/6 checks passed` y sin `Plugins:`. |
| UT-DR-05 | AC-184 | `.01` y `.02` sin cambios. `.03` actualizar: `checks[]` de primer nivel solo comunes; `driver` con metadata `(api=1; …)`; `config` de nivel superior `N account block(s) declared for driver(s): <drivers>` (sin «driver nativo»). `.04` y `.05` sin cambios. |
| UT-DR-06 | AC-184, AC-187 | `.01` plugin incompatible: sección `plugin` `ok: false` (`E_PLUGIN_INCOMPATIBLE: …`), `config` `not evaluated: driver failed`, `doctor_checks()` no se llama, `driver` fallido y `W_PLUGIN_UNAVAILABLE`. `.02` fallo al abrir/construir: `plugin` `ok: false` (`E_PLUGIN_INCOMPATIBLE: driver '…' failed to start: …`), `config` `not evaluated: plugin failed`, resto igual; exit 0. |
| UT-DR-07 | AC-184, AC-187 | Casos `.01–.04` sin cambios de comportamiento: excepción ⇒ `plugin` `E_PLUGIN_FAILED` + `config`; diez retornos inválidos ⇒ `plugin` `E_PLUGIN_FAILED: driver '…' returned an invalid result for doctor_checks`; timeout ⇒ texto fijo `timeout after 30 s: plugin '<driver>' did not respond` con el resto del informe igual; fallos/timeout de `accounts()`/`resolve_mailbox()`, cuenta malformada y fallo del wrapper ⇒ `config` del plugin con formato de error y hint. |
| UT-DR-08 | AC-184 | `.01` sin cambios (texto con `Plugins:`, filas y líneas ≤ 100); `.02` `Result: 8/9 checks passed (1 failed)` contando plugins. |
| UT-DR-09 | AC-184 | `.01–.03` sin cambios (solo plugins con fallo o no evaluados, `plugins[].not_evaluated`, texto sin `Checks:` si solo falla un plugin, `all checks passed` si nada falla). |
| UT-DR-10 | AC-56, AC-184, AC-187 | Sigue en `tests/test_outlook.py`; actualizar en M15a al contrato uniforme (Outlook en `plugins[]`, sin checks nativos de primer nivel ni `not_evaluated` de nivel superior por stores/readonly) o retirarlo si la cobertura queda absorbida por `UT-DR-11` y `UT-DR-06/07`. |
| UT-DR-11 — `doctor` unificado sobre plugins reales y externos (AC-181, AC-184, AC-187, AC-189) | AC-181, AC-184, AC-187, AC-189 | Alta en `tests/test_doctor.py`: `checks[]` solo comunes, todos los plugins declarados en `plugins[]` (incluidos `apple_mail` y `outlook` reales sobre fixture/fake COM), `W_PLUGIN_UNAVAILABLE` en fallo/incompatibilidad y `plugins: []` sin `[scope]`. |
| UT-DR-11.01 | P | `checks[]` contiene solo `python, home, driver, config, state, lock`, todos OK, con `apple_mail` real (fixture), `outlook` real (fake COM) y plugin externo declarados; ningún chequeo nativo (`store`, `envelope_index`, `schema`, `readonly_strategy`, `accounts_db`, `outlook`, `pywin32`, `stores`) en el nivel superior. |
| UT-DR-11.02 | P | Los tres plugins aparecen en `plugins[]` en el orden de su primer bloque, con formato `{driver, checks}`, su `config` propio OK con `INBOX`, checks propios (`store` en Apple Mail, `pywin32` en Outlook) y sin `W_PLUGIN_UNAVAILABLE`. |
| UT-DR-11.03 | N | Plugin incompatible + plugin sano: `checks[]` solo comunes; sección del incompatible con `plugin` `ok: false` y `config` `not evaluated: plugin failed`; warning `W_PLUGIN_UNAVAILABLE: bad [E_PLUGIN_INCOMPATIBLE\|E_TEST_OS]: …`; texto con `[FAIL] plugin` y `Plugins:`. |
| UT-DR-11.04 | P | Sin `config.toml` o sin `[scope]`, `plugins: []`, los 6 checks comunes y 0 cargas de entry points (incluidos los incompatibles). |
| UT-DR-11.05 | P | `doctor` solo carga plugins declarados: un plugin instalado no declarado con `import_error` forzado queda con `load_calls == 0` (AC-189). |
| UT-DR-11.06 | P | El plugin recibe `PluginContext` completo en `doctor` (`driver`, `home`, `tmp_dir` en `home/tmp/plugin-<driver>`, `native_ids`, `short_id`, `emit_warning`, `log_event`, `abort_on_timeout`) y su warning de sesión llega a `warnings`. |

## 4. Matriz de aceptación

**Tabla: Propuesta de actualización de `docs/tests/acceptance-matrix.md`**

| AC | Cobertura propuesta | Nota |
|---|---|---|
| AC-179 | Añadir `UT-CLI-28.09` | Avance: `event=start command=… drivers=…` sin `backend=` en `search`/`new`/`mailboxes`; el shim `mailquery.backends` ya no existe. Siguen pendientes UT-LOG-03/UT-BE-06 (M15e) y los tests AST (M16) para completar AC-179. |
| AC-181 | Añadir `UT-DR-11.01–.06` | `doctor` sobre plugins reales (`apple_mail`, `outlook`) y externo con `PluginContext`, checks uniformes y warnings; con `UT-MD-14`/`UT-RMT-06` la superficie pública queda cubierta (revisar en M16). |
| AC-182 | Añadir `UT-CLI-28.05` | Parcial: degradación parcial con `W_PLUGIN_UNAVAILABLE` verificada en `mailboxes` por CLI; `UT-MD-15` cubre `search`/`new`; `UT-PL-08.01/.02/.10–.15` el registro. |
| AC-183 | Añadir `UT-CLI-28.03–.04, .06` | CLI cubre fallo total con todas las líneas en `errors[]`, fallo directo de `show`/`attachment` con `plugin_code` y `failed[]` de `show`; la cobertura de CLI queda completa (MCP en AC-186/M14a). |
| AC-184 | **Alta de fila** | `UT-DR-11.01–.03`, `UT-DR-01–09`: `checks[]` solo los 6 comunes, `plugins[]` con todos los plugins declarados de forma uniforme, `ok: false` y `W_PLUGIN_UNAVAILABLE` en incompatibilidad/disponibilidad. |
| AC-185 | Añadir `UT-CLI-28.10–.11, .14` | CLI: `--account` sin `<driver>:` ⇒ `E_USAGE` (exit 2), `--account` con prefijo filtra, driver no declarado ⇒ `E_ACCOUNT_NOT_IN_SCOPE`; `uid`/estado ya cubiertos por UT-UID-04/UT-ST-09/UT-CFG-12/UT-MD-15/UT-RMT-06; completar con UT-DRV-01. |
| AC-186 | Añadir `UT-CLI-28.01–.06` | Sobre plano `{ok, command, code, errors, hint}` en CLI con 1 y N fallos, gramática `core [CODE]`, `<driver> [CODE\|PLUGIN_CODE]` y `E_USAGE`/`E_CONFIG_INVALID`/`E_PLUGIN_INCOMPATIBLE`; queda `mcp_server.py` (M14a) para completar. |
| AC-187 | Añadir `UT-CLI-28.05`, `UT-DR-11.03, .06` | Warnings de sesión de plugin y `W_PLUGIN_UNAVAILABLE` llegan a `warnings` (texto y JSON) en CLI y `doctor`; los tests legados de warnings se migran en M15d/M15e. |
| AC-188 | Añadir `UT-CLI-28.07–.08, .11–.12` | `--version` sin `backend`, alfabético, sin importar plugins ni filtrar por SO; `mailboxes` sin `excluded_stores` y sin `[scope]` ⇒ `accounts: []` + `W_NO_ACCOUNTS` sin abrir plugins. Quedan UT-MBX-06/UT-FLD-04 para completar. |
| AC-189 | Añadir `UT-CLI-28.12–.15`, `UT-DR-11.04–.05` | Carga diferida estricta verificada en `search`/`new`/`show`/`attachment`/`mailboxes`/`doctor`: solo se importa/instancia lo declarado; sin `[scope]`, ninguno. Con `UT-PL-08.03/.05` queda cubierta. |

## 5. Coordinación con milestones consumidores

**Tabla: Propuestas de coordinación de M13**

| Tema | Propuesta | Hitos afectados |
|---|---|---|
| Contrato de `doctor` | Los catálogos y tests legados que esperan checks nativos en `checks[]` (`UT-DR-10` en `test_outlook.py`, `test_cli.py`) deben migrar a `plugins[]` y `--failures` con `plugins[].not_evaluated`. El contrato implementado está fijado en `evidencia/M13.md`, `work/M13-handoff.md` y `UT-DR-11`. | M15a, M15e, M16 |
| `main` y `run_doctor` | `cli.main(argv, *, home=None)` ya no acepta `mail_root`/`accounts_db`/`backend`; `run_doctor(home_path, log_level, *, registry=None, json_output=False, failures=False, compact=False)`. Los tests que necesiten backends/plugins inyectan `BackendRegistry` por `mock.patch.object(cli_mod, "BackendRegistry", …)` y entry points de `tests/fakes/plugin.py`. | M14a, M15a, M15e |
| Paquete `mailquery.backends` | El paquete shim `src/mailquery/backends/__init__.py` y `ExcludedStoreError` ya no existen; `mailquery.backends.base` sigue con protocolos/dataclasses. Tests legados que importan `get_backend`/`backend_class`/`ExcludedStoreError` (`test_plugins_v1.py`, `test_outlook.py`, etc.) se migran en M15a. | M15a |
| Sobre plano en MCP | `mcp_server.py` puede reutilizar `build_error_payload`, `format_error_line` y `PluginUnavailableError.to_payload` para el mismo sobre y la gramática de `plugin_code`; `E_CLIENT_NOT_RUNNING`/`E_CLIENT_BUSY` ya están en `errors.py`. | M14a |
| `event=start` | Logs: `command=<c> drivers=<declarados o `-`>`; sin `backend=`; `UT-LOG-03` y `test_logging.py` deben migrarse en M15e. | M15e, M16 |
| Ayuda de `mailboxes` | `mailboxes_text.py` conserva un ejemplo `apple_mail:` en su epílogo; generalizarlo a `<driver>:` si se aplica RC-22 a los textos de ayuda en M16 (archivo fuera del ámbito de M13). | M16 |
| Documentos consumidores | Aplicar RC-05/07/18/21/22/23/24, actualizar catálogos (`doctor.md`, `cli-config.md`) y matriz (secciones 2–4) y la prosa de `12.05-2`, `12.07`, `12.07-2`, `12.08`, `12.09`, `12.10`, `12.11`, `14-logs.md` y `README*` en M16. | M16 |
