# Revisión independiente M13 (reviewer-a) — CLI, `doctor` y `--version` unificados

**Veredicto: APROBADO**

Revisor: `reviewer-m13-a`. Diff revisado: `a24992c...9eb6466` (13 ficheros, +2146/−1859). Ningún hallazgo bloqueante, mayor ni menor; 2 nits documentales sin impacto funcional. No se modificó código ni tests; este informe es la única escritura.

## 1. Contrato verificado

**Tabla: Contrato de M13 verificado con evidencia**

| Punto | Resultado | Evidencia (fichero:línea) |
|---|---|---|
| 1. `checks[]` solo 6 comunes | OK | `cli_doctor.py:52` (`_COMMON_CHECKS`), `:357–359` (`ordered()`), test `UT-DR-11.01` (`test_doctor.py:836`) |
| 1. `plugins[]` uniforme (`doctor_checks()` + `config` propio) | OK | `cli_doctor.py:608–623` (`_collect_plugin_sections`), `:626–666` (`_plugin_checks`), `:748–780` (`_plugin_config_check`); test `UT-DR-11.02` (`test_doctor.py:854`) |
| 1. `W_PLUGIN_UNAVAILABLE` ante incompatibilidad/fallo/timeout | OK | `cli_doctor.py:736–745` (`_append_unavailable`), `:724–733` (`_plugin_failure_detail`), `:656–662` (resultado inválido), `:685–687` (timeout); test `UT-DR-11.03` (`test_doctor.py:883`) |
| 1. `--failures` filtra | OK | `cli_doctor.py:199–211` (`_filter_doctor_checks`), `:214–228` (`_filter_doctor_plugins`); tests `UT-DR-02/.09` |
| 1. Sin `[scope]` ⇒ `plugins: []` sin abrir plugins | OK | `cli_doctor.py:610–611` (retorno temprano), `:613` (bucle sobre `declared_drivers`); tests `UT-CLI-28.15`, `UT-DR-11.04` |
| 1. Exit 0 cuando puede diagnosticar | OK | `cli_doctor.py:138` (`return 0`); test `UT-DR-02.04` |
| 2. `--version` agnóstico (sin `backend`, alfabético, metadata, sin importar ni filtrar SO) | OK | `cli.py:245–258` (`_version_line`), `registry.py:169–174` (`versions()` metadata-only), `:161–167` (`installed`/`is_installed` sin import); tests `UT-CLI-28.07–.08` |
| 3. Sobre plano `{ok,command,code,errors,hint}` y gramática | OK | `errors.py:114–151` (`build_error_payload`), `:90–111` (`format_error_line`); `cli.py:1830–1855` (`_error_payload`/`_report_error`); tests `UT-CLI-28.01–.06` |
| 4. `event=start` sin `backend=` | OK | `cli.py:1256–1264` (`command=`, `drivers=`); test `UT-CLI-28.09` |
| 5. Carga diferida estricta | OK | `registry.py:182–221` (`info`/`load`/`open` perezosos, `check_compatibility` pre-instanciación); tests `UT-CLI-28.13–.15`, `UT-DR-11.04–.05` |
| 6. R-01: `main(argv,*,home=None)` y `run_doctor(...)` sin `mail_root/accounts_db/backend` | OK | `cli.py:667–671`, `cli_doctor.py:110–118`; grep de `_excluded_store_error`/`_store_excluded_warning`/`_make_backend`/`_open_drivers`/`ExcludedStoreError`/`mail_root`/`accounts_db`/`backend=`/`_native_driver`/`native_driver`/`from mailquery.backends import`/`sys.platform` en `cli.py`: **0 coincidencias** |
| 7. D-06: `ExcludedStoreError` y `backends/__init__.py` retirados | OK | diff `backends/base.py` (clase eliminada, docstring `find_message` limpiado), `backends/__init__.py` eliminado (32 l.); `base.py` conserva `MessageNotFound`, `MailBackend` y dataclasses |
| 9. Comentarios sin citas prohibidas en `src/` | OK | grep de `PRD|milestone|AC-|RF-|UT-|ADR-|plan|ticket` en `src/`: solo falsos positivos (`spec` como variable, `inspect`/`specification`) |
| 9. `tests/` solo cita RF/AC/UT, nunca milestones | OK | docstrings de `test_cli_unified.py:3–7` y `test_doctor.py:3–8` citan `RF-*`/`AC-*`/`UT-*`; grep de `M13|M14|M15|M16|milestone` en `tests/`: 0 citas reales |
| 10. Tests cubren AC citados con dobles sintéticos | OK | `UT-CLI-28.01–.15` (15 tests), `UT-DR-11.01–.06` (6 tests) presentes; dobles `FakeEntryPoint`/`FakePluginBackend`/fixture `apple_mail`/fake COM `outlook`; sin tocar `~/Library/Mail` ni `~/.mailquery` |
| 11. Coherencia de propuestas | OK | `M13-proposals.md` §2 (UT-CLI-28.01–.15) y §3 (UT-DR-11.01–.06) coinciden 1:1 con los tests escritos (IDs, casos, AC) |

## 2. Hallazgos

**Tabla: Hallazgos por severidad**

| Severidad | Cantidad |
|---|---|
| Bloqueante | 0 |
| Mayor | 0 |
| Menor | 0 |
| Nit | 2 |

**Tabla: Nits**

| # | Fichero:línea | Observación | Corrección propuesta |
|---|---|---|---|
| 1 | `cli_doctor.py:133` | `run_doctor` construye `BackendRegistry()` con el nombre importado del módulo, no vía `cli.BackendRegistry`; un llamador directo que parchee `cli_mod.BackendRegistry` sin pasar `registry=` no vería el parche. No es defecto: `cli.main` inyecta `registry=` explícitamente (`cli.py:752`, `:802–809`). | Sin acción; documentar en el handoff para M14a que la inyección por `mock.patch.object(cli_mod, "BackendRegistry", …)` exige pasar por `cli.main` (ya asumido por los tests). |
| 2 | `tests/help_expectations.py:37` | El archivo pasa de terminar sin salto de línea final a terminarlo (byte-level). Sin impacto; alinea con convención POSIX. | Ninguna. |

## 3. Límites y puertas

**Tabla: Límites de código**

| Fichero | Líneas | Límite | Estado |
|---|---|---|---|
| `src/mailquery/cli.py` | 1947 | ≤ 3269 (no crece; base 3269) | OK (reducido) |
| `src/mailquery/cli_doctor.py` | 780 | ≤ 800 | OK |
| `tests/test_cli_unified.py` | 453 | ≤ 1050 | OK |
| `tests/test_doctor.py` | 1036 | ≤ 1050 | OK |

**Tabla: Puertas re-ejecutadas por el revisor**

| Puerta | Resultado |
|---|---|
| `verify-milestone.py --worktree . --base feature/plugins-agnosticos-y-telemetria-batch-4 …` | `status: PASS`, `functional_status: PASS`, `clean: True`, `python_files_checked: 8`, exit 0 (línea ≤120 y anidamiento ≤4 verificados) |
| `python3 scripts/run-test.py one tests/test_cli_unified.py tests/test_doctor.py` | `Ran 50 tests in 1.266s` — `OK`, exit 0 |

Ambas puertas en verde, reproduciendo el resultado declarado en `M13-handoff.md`.

## 4. Conclusión

M13 cumple RF-112/114/116/117 y AC-179/183/184/186/188/189 dentro de su ámbito; `doctor`, `--version`, el sobre plano de errores y la carga diferida estricta están correctamente implementados y cubiertos por tests. Los 2 nits son documentales y no bloquean. Procede el cierre del milestone.
