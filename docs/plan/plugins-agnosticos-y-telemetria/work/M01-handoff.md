# Handoff M01 — Primitivas de plataforma, errores planos y warnings extensibles

- **Estado propuesto:** done (implementación, tests, evidencia y propuestas commiteados en la rama del milestone).
- **Commit base:** `ea957b99f32e06293860566e4faacb04a88b57ae`.
- **Rama:** `feature/plugins-agnosticos-y-telemetria-m01`.

## Hecho

- `src/mailquery/_platform.py` (266 líneas): bloqueo de descriptores (`fcntl`/`msvcrt`), permisos privados `0600`/`0700`/`fchmod`, `supports_posix_permissions()`, límites de ruta (`path_limits`), límites de `argv` (`command_line_limit`, `command_line_length`, `command_line_fits`), soporte ANSI (`stream_isatty`, `console_supports_ansi`) y flags de `subprocess` (`subprocess_window_kwargs`).
- `src/mailquery/errors.py`: sobre plano `{ok, command, code, errors, hint}`, `format_error_line`, `build_error_payload`, `E_CLIENT_NOT_RUNNING` (exit 6), `E_CLIENT_BUSY` (exit 5), retirada de `E_OUTLOOK_NOT_RUNNING`, `E_DB_BUSY` y `E_ACCOUNT_LABELS_UNAVAILABLE`, y validación de `plugin_code`.
- `src/mailquery/warnings.py`: retirada de códigos y helpers de cliente, validación `W_[A-Z0-9_]{1,62}`, `W_PLUGIN_UNAVAILABLE` con `plugin_unavailable_warning(...)` y agrupación genérica de cualquier `W_*`.
- `tests/test_platform_errors.py` (nuevo, 577 líneas) con UT-OUT-07 (`.01`–`.14`); `tests/test_warnings.py` actualizado sin códigos de cliente.
- Evidencia y propuestas comprometidas en `evidencia/M01.md` y `work/M01-proposals.md`.

## Puertas (todas en verde)

- `python3 scripts/run-test.py one tests/test_platform_errors.py tests/test_warnings.py` ⇒ `Ran 53 tests`, `OK`.
- `python3 scripts/run-test.py cov /tmp/mplan-plugins-agnosticos-y-telemetria/m01-cov.log --include="src/mailquery/_platform.py,src/mailquery/errors.py,src/mailquery/warnings.py" -- tests/test_platform_errors.py tests/test_warnings.py` ⇒ total 95.5 % (umbral 85 %), exit 0.
- `verify-milestone.py` + `git status --short` + `git diff --check` ⇒ `status: PASS`, `clean: True`.

## Pendiente (fuera del ámbito de M01)

- Consumidores del sobre antiguo y de códigos retirados: `cli.py` (sobre plano, M13), `mcp_server.py` (sobre plano y `_platform`, M14a), `store.py`/`backends/apple_mail.py` (`E_DB_BUSY` ⇒ `E_CLIENT_BUSY`, M05/M06), `backends/outlook_com.py` (`E_OUTLOOK_NOT_RUNNING` ⇒ `E_CLIENT_NOT_RUNNING`, M08), `init_wizard.py` (M10), `config.py` (`E_ACCOUNT_LABELS_UNAVAILABLE`, M09), `search.py` (`W_STORE_EXCLUDED`, M11), tests legados (M15a–M15e) y documentos (M16). Detalle en `work/M01-proposals.md`.
- Hasta esas migraciones, los módulos fuera de alcance que construyen códigos retirados obtienen `E_INTERNAL` (exit 1) y `cli.py`/`mcp_server.py` fallan al indexar `payload["error"]`; el paquete importa correctamente y los tests de M01 pasan.
- Aplicar las propuestas de documentos compartidos (`docs/tests/log-output.md`, `acceptance-matrix.md`, `arquitectura-plugins-agnostica.md`, `TRAZABILIDAD.md`, `MASTER-PLAN.md`, `BITACORA.md`).

## Siguiente comando

```sh
python3 scripts/run-test.py one tests/test_platform_errors.py tests/test_warnings.py
```

## Fallos abiertos

Ninguno en el ámbito de M01. La suite completa no se ejecutó (reservada a M16/M18).
