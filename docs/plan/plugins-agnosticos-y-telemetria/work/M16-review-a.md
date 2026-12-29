# Review M16 Pass A INTEGRAL (1a/1b/1c/2: código/tests/ACs/contrato) — reviewer-m16

- **Veredicto:** APPROVE (sin issues blocking).
- **Rama/worktree:** `feature/plugins-agnosticos-y-telemetria-m16`, `.worktrees/m16`, HEAD `a37bd10`. Base `feature/plugins-agnosticos-y-telemetria-batch-4`. Diff: 71 files, +1506/−646; `git diff --check` limpio; `verify-milestone.py` → PASS (38 py files, clean, línea ≤120, anidamiento ≤4).

## Verificaciones CRÍTICAS

1. **F-01..F-09 cerrados + regresión 1b corregida.** `runtime.py` (F-01 watchdog `search_plugins._context` inyecta `abort_on_timeout` con sobre plano/stderr/log/`os._exit(3)`, doctor vía `cli_doctor.bind_command("doctor")`; F-02 `MessageNotFound` re-lanzado en ambos modos + docstring `base.py`; F-03 validador `_valid_native_id` `int|str` sin `bool`); `cli.py`/`search.py`/`uid_validation.py` (F-05 validación pre-home + tipado); `attachment_errors.py`/`engine.py` (F-08 duck-typing sin importar `mailquery.plugins`); `apple_mail/backend.py`+`store_query.py` (F-06 eco de claves, F-07 `check_same_thread=False`+`_QUERY_LOCK`); `outlook/body.py` (F-09 fallback HTMLBody→Body). **Regresión AC-189:** `uid_validation.validate_native_part` retorna temprano si `driver not in declared` (solo drivers declarados hacen `registry.load`); `UT-CLI-28.14` (`test_cli_unified.py`, sin tocar), `UT-MD-07.03` (x3 subcasos) y `UT-MD-10.04` (`test_multidriver.py`, sin tocar) en verde solo por el fix de src. ✓
2. **D-15 = alineación al contrato, NO enmascaramiento.** F-04: `OL-03.04`/`OL-35.04`/`OL-35.11`/`OL-40.05` y `test_com_internal_error_is_logged_with_traceback` → `E_PLUGIN_FAILED` (exit 3) con `plugin_code`/hint no vacío/HRESULT (proposals citan RF-50/AC-16/UT-ERR-01.03/05.05). F-10 `OL-32.06` → `E_CLIENT_BUSY`(5)/`E_PERMISSION`(3)/`E_PLUGIN_FAILED`(3) con hints exactos `_LOCKED_HINT`/`_PERMISSION_HINT` (cita UT-NID-04.01/UT-PL-05.06; `native_ids.py` intacto). `OL-35.13` honesto `E_USAGE` "was not found" + `_NOT_FOUND_HINT`. Goldens `TC-09.03/.04` recompuestos al sobre plano `code`/`errors`/`hint`. Sin `skipIf`/`skipUnless`/`expectedFailure` nuevos ni aserciones debilitadas (el único `skipTest` nuevo es el condicional de metadatos editables desfasados de `test_packaging.py`, autorizado en brief M16-2; el `assertEqual` real corre en el checkout principal). ✓
3. **D-16.** `Capabilities.accepts_uuid_prefix: NotRequired[bool]` aditivo default `False` (RF-34 intacto); `apple_mail`/`outlook` declaran `True`; `registry.py` valida bool opcional; núcleo (`config.py`, `config_cli.py`, `init_wizard.py`, `mailboxes_text.py`) lee la capability y retira `RESERVED_DRIVER_NAMES` (también `plugins/__init__.py` y `_legacy_reserved` de `runtime.py`); obtención sin cargar drivers no declarados; hook de compatibilidad (`check_compatibility` requerido + flag `internal`) intacto; los 6 tests de resolución (`UT-DRV-02.01/.02`, `UT-CFG-12.13`, prefijos test_config/test_mailboxes_cli) intactos y verdes. ✓
4. **Tests retirados genuinamente obsoletos.** `test_registry_dynamic.py`: 2 tests del shim `mailquery.backends` (eliminado en M13) y el doble obsoleto de `UT-PL-08`; IDs/filas a `retired.md` registrados en `work/M16-2-proposals.md`. ✓
5. **UT-BE-06 / versión / docs.** `test_architecture.py` (4 reglas AST sin exclusiones en imports; `_platform.py`/`init_wizard.py`/`_version_line` son los únicos permitidos para `sys.platform`, documentado). `__version__="3.0.0a9"` + docstring neutro. Pares idénticos: `SKILL.md` y `config.example.toml` byte-idénticos; `README.md`/`README.es.md` en paridad de contenido (EN/ES). Cero `CL-06` en consumidores. `install.ps1` chequea `drivers:`. ✓
6. **Límites.** `src/` ≤800 (runtime 791, apple backend 797, uid_validation 150, attachment_errors 70); NO-CRECEN respetados (test_outlook 7767, test_cli 4220, test_search 3873, test_integration 2922, test_body_sources 1047; cli/search/engine decrecen); `test_architecture.py` 204; sin citas de planes/IDs en comentarios de `src/`. ✓

## Observaciones (no blocking)

1. `docs/INTERFACES.md` conserva prosa de arquitectura anterior fuera de CL-06 (módulos `backends/`, `versions(platform=None)`): deuda documental ya propuesta al scribe (`work/M16-2-proposals.md`).
2. `test_packaging.py` omite con `skipTest` condicional la comparación con metadatos editables desfasados solo en worktree; requiere re-ejecución en el checkout principal tras refresh del editable (protocolo M16).

## Paths

- Evidencia: `docs/plan/plugins-agnosticos-y-telemetria/evidencia/M16-1a.md`, `M16-1b.md`, `M16-1c.md`, `M16-2.md`
- Proposals: `docs/plan/plugins-agnosticos-y-telemetria/work/M16-{1a,1b,1c,2}-proposals.md`
- Handoff: `docs/plan/plugins-agnosticos-y-telemetria/work/M16-{1a,1b,1c,2}-handoff.md`
