# Propuestas M14a — `mcp_server.py` y tests de MCP

Documento de propuestas para documentos compartidos; no se modificó ningún documento fuera de `docs/plan/`. Evidencia de respaldo: `evidencia/M14a.md` (rama `feature/plugins-agnosticos-y-telemetria-m14a`, commit de código y tests `aecbb0a`).

## 1. Conciliación con el PRD (UC `docs/changes/arquitectura-plugins-agnostica.md`)

**Tabla: Propuestas de avance de RC para M14a**

| RC | Documento / ancla | Propuesta | Evidencia |
|---|---|---|---|
| RC-35 | `21-harness.md` (`### 21.1 Contrato`; `### 21.4 Servidor MCP`) | **Avance:** el lado MCP del sobre plano queda reflejado en `mcp_server.py` (`_error_result` → `{ok, command, code, errors, hint}`) y en los 4 módulos de tests MCP sincronizados; `_rpc_error` conserva `error.code` negativo solo para errores de protocolo JSON-RPC (`-32700`, `-32600`, `-32601`, `-32602`). `E_CLIENT_NOT_RUNNING` no se cablea en `mcp_server.py`: llega por `errors.py`/`plugins/runtime.py` en el hijo y el servidor lo entrega en `content[0].text`; `E_OUTLOOK_NOT_RUNNING` no aparece en el archivo. **Queda para M16:** en §21.1.3 cambiar «se deducen de `error.code`» por el `code` raíz del sobre plano (aclarando que solo los errores JSON-RPC usan `error.code`); en §21.4 sustituir `E_OUTLOOK_NOT_RUNNING` por `E_CLIENT_NOT_RUNNING` y documentar el sobre plano de errores propios del servidor y del hijo. | `src/mailquery/mcp_server.py`, `tests/test_mcp_server.py` (`UT-MCP-05.03/.06`, `UT-MCP-06.01/.08`, `UT-MCP-17.01/.04`), resto de módulos MCP |
| RC-07 | `06-requisitos-funcionales.md` (`RF-74`, `RF-79`, `RF-84`, `RF-91`, `RF-104`, `RF-105`, `RF-106`) | **Avance:** el resto que M13 dejó abierto para M14a («`mcp serve` con errores planos y `E_CLIENT_NOT_RUNNING`») queda atendido en la parte MCP: las respuestas de error del servidor y del hijo son planas y los tests MCP ya no esperan `error.code`/`error.message`; `E_CLIENT_NOT_RUNNING` sigue en el núcleo de errores. M14a no añade un caso MCP explícito de `Reason.CLIENT_NOT_RUNNING`; M16 decide si lo cubre en `docs/tests/mcp-server.md` o lo da por cubierto por la suite de errores. Quedan las citas HTML genéricas y la prosa de los RF en M16. | `src/mailquery/mcp_server.py`, `tests/test_mcp_server.py`, `tests/test_mcp_matches.py`, `tests/test_mcp_max_bytes.py`, `tests/test_mcp_text_any.py` |
| RC-14 | `12-cli.md` (`**Tabla: Comandos**`) | **Avance:** `mailboxes` a través de MCP devuelve el payload del hijo tal cual, sin `excluded_stores` (pass-through literal verificado en `UT-MCP-17.02/.03` y en las llamadas reales de los módulos MCP). La prosa sigue en M16. | `tests/test_mcp_server.py` (`UT-MCP-17.02/.03`, `UT-MCP-21`), `tests/test_mcp_max_bytes.py` |
| RC-16 | `12.04-show.md` (`### 12.4`) | **Avance:** `show --fields source` a través de MCP entrega `source.location` (pass-through literal del hijo). La prosa sigue en M16. | `tests/test_mcp_server.py` (`UT-MCP-17.02/.03`) |
| RC-17 | `12.05-1-contrato-json.md` (`### 12.5 Contrato de salida (JSON)`) | **Avance:** las aserciones MCP pasan al sobre plano; `new` a través de MCP conserva `cursors` por driver y `mailboxes` no incluye `excluded_stores` (pass-through literal). La prosa sigue en M16. | `src/mailquery/mcp_server.py`, 4 módulos MCP |
| RC-20 | `12.06-errores.md` (`**Tabla: Códigos de salida**`; `**Tabla: Errores propios de cada plataforma**`; `**Tabla: Correspondencia e…`) | **Avance parcial:** `mcp_server.py` no introduce `E_OUTLOOK_NOT_RUNNING` ni códigos propios de plataforma; los errores del hijo pasan con su `code`/`errors`/`hint` planos y `E_CLIENT_NOT_RUNNING`/`E_CLIENT_BUSY` vienen de `errors.py`. M14a no toca `12.06`; la sustitución de `E_OUTLOOK_NOT_RUNNING` en tests/SKILL.md es de M14b (textos) y la prosa de `12.06` de M16. | `src/mailquery/mcp_server.py` (grep sin `E_OUTLOOK_NOT_RUNNING`), `tests/test_mcp_*.py` |
| CL-10 | `docs/changes/arquitectura-plugins-agnostica.md` (`Checklist de conciliación`, CL-10) | **Avance:** `src/mailquery/mcp_server.py` queda con cero `sys.platform` directo (`_platform.subprocess_window_kwargs()`, `_platform.command_line_fits()`); se suma a `cli_doctor.py` (M13). Queda el test AST de CL-10/AC-179 (M16) y la lectura informativa de `--version` sigue siendo la única excepción. | `src/mailquery/mcp_server.py` (`SubprocessToolRunner.run`, `_check_argv_length`), `tests/test_mcp_server.py` (`UT-MCP-06.06`) |

**Notas de coordinación RC:** AC-183/AC-186/AC-188 se avanzan en M14a por el lado MCP y de tests (ver sección 3); el cierre de AC-186 requiere que M16 aplique la prosa de RC-35/RC-20. No se propone ningún RC nuevo.

## 2. Catálogo de pruebas: `docs/tests/mcp-server.md`

No hay IDs nuevos: se sincronizan aserciones de `UT-MCP-01–27`; el siguiente ID libre sigue siendo `UT-MCP-28` (no se propone alta).

**Tabla: Propuestas de actualización de `docs/tests/mcp-server.md`**

| Caso / grupo | Línea aprox. | Propuesta |
|---|---:|---|
| UT-MCP-05.03 | 80 | Describir el sobre plano: `E_INTERNAL` con `code`, `errors` (`["core [E_INTERNAL]: the command did not write a JSON object"]`), `hint` (``run `mailquery doctor` and check the mailquery log``), `command` igual a la herramienta e `isError: true`; sin `message` anidado. |
| UT-MCP-05.06 | 83 | «claves raíz planas `ok, command, code, errors, hint` en orden y con el mismo formato que el JSON de error de la CLI». |
| UT-MCP-06.01, .06, .08 | 94, 97, 101 | `.01`/`.08`: `E_USAGE` con `code`, `errors`/`hint` planos y `command` igual a la herramienta, sin claves anidadas. `.06`: la comprobación de longitud usa `_platform.command_line_limit()` (antes `32_767`/`_arg_max` del servidor), válida en macOS y Windows. |
| UT-MCP-09.02, .03, .06 | 137–141 | `E_CONFIG_INVALID`/`E_USAGE` llegan en el `code` plano del JSON del hijo; la igualdad con la CLI se mantiene literal (salvo `generated_at`). |
| UT-MCP-13.02 | 188 | `E_CONFIG_INVALID` en el `code` plano del payload del hijo con `isError: true`. |
| UT-MCP-15.03, .04, .06, .07 | 210–215 | `.03`/`.04`/`.06`: `E_USAGE` con claves planas `code`, `errors`, `hint` y `command` `show`. `.07`: el mensaje `show accepts at most 50 uids, got 51` va en `errors[0]` como `core [E_USAGE]: …`. |
| UT-MCP-16.03, UT-MCP-17.01/.04/.06, UT-MCP-18.02, UT-MCP-19.02/.03, UT-MCP-20.02/.03, UT-MCP-22.04/.05, UT-MCP-25.02, UT-MCP-26.03/.04, UT-MCP-27.02/.03/.06 | 227–371 | Cambiar referencias a `error.code`/`message` anidadas por las claves planas del sobre; en `.06` de UT-MCP-27 y `.02` de UT-MCP-18, decir que `code` es `E_CONFIG_INVALID`/`E_USAGE`. |
| UT-MCP-21.01, .03, .04, .05 | 289–293 | Errores (`E_USAGE`) y paridad CLI/MCP descritos con el sobre plano; los tests usan config prefijada (`[scope."apple_mail:…"]`), uid `apple_mail:<native_id>` y registro inyectado en proceso. |
| UT-MCP-17.03, UT-MCP-21.04, UT-MCP-27.02/.03/.06 (harness) | 239, 292, 366–371 | Nota de arnés: los tests en proceso inyectan el plugin real `apple_mail` sobre el fixture con `execution="direct"` y `BackendRegistry(entry_points=[...])`; los que lanzan el servidor real usan `config.toml` con bloques `[scope."apple_mail:…"]` y uids `apple_mail:<id>` (no `DEFAULT_CONFIG` sin prefijo). Mantener la nota en la cabecera de la sección de integración. |

## 3. Matriz de aceptación: `docs/tests/acceptance-matrix.md`

**Tabla: Propuestas de actualización de `docs/tests/acceptance-matrix.md`**

| AC | Línea aprox. | Propuesta |
|---|---:|---|
| AC-183 | 189 | Mantener `parcial` y anotar: errores agregados cubiertos en CLI por `UT-CLI-28.03/.04` y pass-through literal del servidor por `UT-MCP-17.02/.03`; M14a no añade un caso MCP con plugins caídos. M16 decide si eso completa el AC o pide caso explícito. |
| AC-186 | 193 | Avance M14a: lado MCP sincronizado — sobre plano en errores propios y del hijo (`UT-MCP-05.03/.06`, `UT-MCP-06.01/.08`, `UT-MCP-17.01/.04`, `UT-MCP-15.07`, `UT-MCP-27.03/.06` y resto de `test_mcp_*.py`); las 7 aserciones restantes con `error.code` son errores JSON-RPC. Mantener `parcial`: M16 aplica RC-35/RC-20; el mapeo `E_CLIENT_NOT_RUNNING`/`E_CLIENT_BUSY` queda en la suite de errores/CLI. |
| AC-188 | 196 | Avance M14a: pass-through por MCP de `source.location` y `mailboxes` sin `excluded_stores`, con config prefijada y uid `apple_mail:<id>` en los 4 módulos MCP. Sin aserciones nuevas dedicadas; la prosa y el catálogo quedan en M16. |
| AC-179 / CL-10 | 80 / checklist | Avance: `mcp_server.py` sin `sys.platform` directo (delegado en `_platform`), junto a `cli_doctor.py` de M13; el test AST sigue pendiente para M16. |

## 4. Coordinación y pendientes

- Aplicar estas propuestas junto con `work/M13-proposals.md` en la conciliación de M16; no se modificó ningún documento compartido en M14a.
- `docs/tests/TEST-CATALOG.md` no requiere cambios: los 4 módulos MCP siguen en el mismo grupo `UT-MCP`.
- Hallazgos fuera de ámbito para triage (detalle en `evidencia/M14a.md`): `AppleMailBackend` con `execution="worker_thread"` sobre el fixture falla con `SQLite objects created in a thread…` en el CLI real (`search`/`new`/`mailboxes`/`attachment`), y `attachment` falla con `E_PLUGIN_FAILED: invalid result for parse_native_id` porque el validador exige `str` y el backend devuelve `int`. No son regresiones de M14a; afectan a M06/M14b/M16.
- M14b: tests de integración/contenido/harness/humo y sustitución de `E_OUTLOOK_NOT_RUNNING` en tests y SKILL.md. M15a–e: tests legados. M18: `MAILQUERY_CALLER=mcp`.
