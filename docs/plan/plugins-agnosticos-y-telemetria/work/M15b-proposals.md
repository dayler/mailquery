# Propuestas M15b — reconciliación de catálogo (`docs/tests/`)

M15b no edita documentos compartidos. La migración mecánica cambió expectativas de tests existentes; se propone reconciliar las filas siguientes en la próxima pasada de `scribe`/M16. No hay tests nuevos ni IDs nuevos.

**Tabla: Propuestas de actualización de `docs/tests/`**

| Documento / fila | Situación actual del catálogo | Contrato verificado por M15b |
|---|---|---|
| `docs/tests/output-shape.md` — UT-MBX-01.01 | Incluye `excluded_stores` en claves de primer nivel | Claves: `ok`, `command`, `generated_at`, `accounts`, `warnings`; `excluded_stores` retirado |
| `docs/tests/output-shape.md` — UT-MBX-06.05 | `mailboxes --text` cierra con bloque de stores excluidos | El texto no muestra bloque de excluidos; el plugin emite `W_STORE_EXCLUDED` en `warnings` del JSON |
| `docs/tests/output-shape.md` — UT-MBX-04.06 | Error diferido de contadores ⇒ `E_INTERNAL` exit 1 | Ahora `E_PLUGIN_FAILED` exit 3, `errors` menciona al driver |
| `docs/tests/output-shape.md` — UT-MBX-06.02 / 06.04 | Cuentas sin prefijo de driver | `--account` exige `<driver>:<cuenta>`; sin prefijo ⇒ `E_USAGE` |
| `docs/tests/cli-config.md` — UT-CLI-25.04 | `E_OUTLOOK_NOT_RUNNING` mantiene exit 6 | `E_CLIENT_NOT_RUNNING` mantiene exit 6 |
| `docs/tests/cli-config.md` — UT-CLI-25.05 | Lista `(native)`, sin warnings de excluidos; excluido se muestra informativo | Lista `(outlook)`; excluidos se omiten y se reportan por `W_STORE_EXCLUDED`; `config add` de excluido ⇒ `E_CONFIG_INVALID` |
| `docs/tests/cli-config.md` — UT-DRV-01.02 | Bloque sin prefijo usa el driver nativo de la plataforma | Bloque `[scope."<cuenta>"]` sin `<driver>:` ⇒ `E_CONFIG_INVALID` exit 2; el caso `test_ut_drv_01_02_prefixed_fixture_config_resolves_the_native_driver` cubre la resolución prefijada |
| `docs/tests/cli-config.md` — UT-DRV-02.04 | Store excluido de Outlook ⇒ entrada `excluded`/`W_STORE_EXCLUDED` desde `resolve_scope` | Cuenta con `excluded_reason` se omite sin abortar; el `W_STORE_EXCLUDED` lo emite el plugin por `context.emit_warning` (sin lista `excluded` en `resolve_scope`) |
| `docs/tests/search.md` / catálogo de campos — UT-FLD | `new` devuelve clave `cursor` | `new` devuelve `cursors` por driver (schema 3); también `errors`/`hint` planos |
| `docs/tests/output-shape.md` / `cli-config.md` — cuentas solo-labels | Se documentaba que una etiqueta/UUID sin carpetas en el store era desconocida | En Apple Mail las cuentas presentes solo en la base de etiquetas son cuentas visibles sin carpetas; los dos tests de `FixtureScopeResolutionTests` se renombraron en consecuencia |

**Notas para el orquestador:** no hay cambio de contrato en `src/`; todo deriva de M01–M14b ya integrados. `docs/tests/output-shape.md` es el catálogo con más filas afectadas. Los logs de evidencia están en `/tmp/mplan-plugins-agnosticos-y-telemetria/` (`m15b-*.log`).
