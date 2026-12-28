# Propuestas M03 — catálogo de pruebas, matriz, RC y aclaraciones de especificación

Documento de propuestas para el orquestador; no modifica documentos compartidos.

## 1. `docs/tests/state-backends.md`

**Tabla: Alta propuesta de UT-UID-04**

| Bloque | Contenido propuesto |
|---|---|
| Título | `#### UT-UID-04 — Prefijo <driver>: obligatorio en uid` |
| Requisitos y archivo | `Requisitos: RF-112, RF-115, AC-179, AC-185 · Archivo: tests/test_state_v3.py` |
| Casos | `.01` `parse_uid`/`split_uid` sin prefijo (`83143`, `ABC123`, texto plano, vacío) ⇒ `E_USAGE` (exit 2) con hint `<driver>:<native_id>`; `.02` cualquier `<driver>:<native_id>` válido se acepta (`driver` `[a-z0-9_]{1,64}`, nativo `[A-Za-z0-9._=-]{1,1024}` sin punto inicial ni `..`), `format_uid` y driver no instalado ⇒ `E_DRIVER_UNKNOWN`; `.03` driver inválido o nativo inválido (`/`, espacio, `:`, `..`, >1024, >64) ⇒ `E_USAGE`; `.04` `platform_native_driver` retirado de `uid` y ausencia de `apple_mail`, `outlook`, `native_driver` y `sys.platform` en `uid.py`. |
| Ajuste en UT-UID-01 | Retirar `.05` (entrada legada por SO) y el requisito de fallback; sustituirlo por la regla de `E_USAGE` de UT-UID-04. |
| Ajuste en UT-UID-02 | Retirar `.03` (entrada legada en `show`) y las menciones a `state.json` con uid legado (`.06`); el uid sin prefijo en CLI falla con `E_USAGE` (AC-185). |

**Tabla: Alta propuesta de UT-ST-09**

| Bloque | Contenido propuesto |
|---|---|
| Título | `#### UT-ST-09 — state.json schema 3 con cursores por driver` |
| Requisitos y archivo | `Requisitos: RF-115, AC-179, AC-185 · Archivo: tests/test_state_v3.py` |
| Casos | `.01` sin `state.json`: `AppState()` con `schema: 3`, `cursors == {}`, `load_info` vacío y sin crear el home; `.02` escritura/lectura `schema: 3` con dos cursores por driver y forma exacta en disco (`cursors[<driver>]` con `last_date_received` entero, `last_uid`, `emitted_uids`, `lookback_seconds`, `updated_at`), `updated_at`/`last_run` raíz y modos `0600`/`0700`; `.03` una entrada de driver no declarado o no instalado se conserva intacta al cargar y guardar, sin error ni poda; `.04` `record_new(..., drivers=[...])` avanza solo los drivers sanos (marca, `last_uid`, anillo, `lookback_seconds`, `updated_at`) y conserva intactos los demás; `.05` driver sano sin emisiones conserva marca y anillo; una primera corrida sin emisiones no crea cursor; `.06` agrupación por driver, orden `(date_received, driver, native_order_key)`, `last_uid` más reciente y `last_run.command`; `.07` la marca solo avanza (fecha anterior no mueve; misma fecha con uid distinto avanza; mismo uid se deduplica); `.08` anillo de 1.000 por driver al registrar y recorte a los últimos 1.000 al cargar, independiente por driver; `.09` `schema` 1, 2, 4, booleano, cadena o ausente ⇒ `E_STATE_CORRUPT` (exit 3) con hint `rename or delete ~/.mailquery/state.json`; sin migración `schema: 1`; `.10` claves opcionales/desconocidas y nulos toman valores por defecto; `.11` formas corruptas (JSON inválido, raíz no objeto, `last_run`/`cursors`/cursor mal tipados, fecha negativa/no entera, `lookback` no positivo, uid no prefijado/inválido/de otro driver, anillo no lista o con elemento inválido, clave de driver inválida, UTF-8 inválido, `PermissionError` y otro `OSError` de lectura) ⇒ `E_STATE_CORRUPT`/`E_PERMISSION`; `.12` fallos de escritura (`ENOSPC` ⇒ `E_INTERNAL` exit 1, `EACCES`/`EPERM` ⇒ `E_PERMISSION` exit 3, otros errno se propagan, `mkstemp`/`os.replace`/`os.fsync`/`mkdir`), estado previo intacto, sin temporales, permisos delegados en `_platform`; `.13` lock y `logging_setup` (ver `.14`). |

**Tabla: Ajustes propuestos en grupos UT-ST existentes**

| Grupo | Ajuste propuesto |
|---|---|
| UT-ST-01 (lock) | Se conserva; añadir que `_lock_fd`/`_unlock_fd` delegan en `_platform.lock_fd`/`unlock_fd` y que el modo `0600`/`0700` se aplica vía `_platform`. |
| UT-ST-02, UT-ST-04 | Se conservan con `schema: 3` y el hint de renombrar o eliminar `~/.mailquery/state.json`. |
| UT-ST-05 | Se conserva; el mensaje de `E_STATE_CORRUPT` y la escritura atómica no cambian. |
| UT-ST-06 | **Retirar** por completo (migración `schema: 1 → 2` eliminada). Pasar a `retired.md`. |
| UT-ST-07 | Renombrar a «Validación schema 3 y conservación de drivers»: `last_uid` y elementos de `emitted_uids` deben ser uids prefijados del mismo driver que la clave del cursor; `cursor.last_uid` de un driver no instalado ya **no** es corrupto y los elementos de drivers no instalados **no** se podan; `schema` ausente/booleano/distinto de 3 ⇒ `E_STATE_CORRUPT`; anillo > 1.000 se recorta a los últimos 1.000. |
| UT-ST-08 | Se conserva sin cambios (reintentos del lock). |
| UT-ST-09 | Alta nueva (tabla anterior); `.14` cubre `logging_setup` (permisos vía `_platform`, `close_logging`/`_close_handlers` restablecen `_current_run_id = "-"`, formatos texto/JSON y cero `sys.platform` en `uid.py`, `state.py`, `logging_setup.py`). |

## 2. `docs/tests/retired.md`

**Tabla: Retiro propuesto de UT-ST-06**

| ID | Qué cubría | Lo sustituye |
|---|---|---|
| UT-ST-06 (todos los casos) | Migración automática `schema: 1 → 2` de `state.json` | `UT-ST-07` y `UT-ST-09.09–.11` (validación `schema: 3`; cualquier otro `schema` falla con `E_STATE_CORRUPT`) |

## 3. `docs/tests/acceptance-matrix.md`

**Tabla: Cambios propuestos en la matriz de aceptación**

| AC | Cambio propuesto |
|---|---|
| AC-05 | Retirar «uid legado aceptado»; el uid sin prefijo falla con `E_USAGE`. Cobertura: `UT-UID-04`, `UT-UID-01`/`UT-UID-02` migrados en M15a y `UT-SR-11`/`UT-MD-07` (M15). |
| AC-06 | Reescribir como «Persistencia atómica de `state.json` `schema: 3`, cursores por driver y rechazo de cualquier otro `schema`»; sustituir `UT-ST-06` por `UT-ST-07` y `UT-ST-09`; conservar `UT-ST-05`. |
| AC-179 | Añadir fila nueva con cobertura parcial de M03: `UT-UID-04.04`, `UT-ST-09.13` y `UT-ST-09.14` (cero `sys.platform`/referencias a clientes en `uid.py`, `state.py`, `logging_setup.py`); conservar `UT-OUT-07.08–.14` (M01), `UT-LOG-03` (M13/M15e), `UT-BE-06` (M16) y los tests AST de M16 para el cierre. |
| AC-185 | Añadir fila nueva con cobertura parcial de M03: `UT-UID-04.01–.03`, `UT-ST-09.01–.13` (uid prefijado obligatorio, `schema: 3`, `cursors[<driver>]`, conservación de drivers no declarados, anillo de 1.000, `schema != 3` ⇒ `E_STATE_CORRUPT` con hint); conservar M09 (config), M10 (cuentas CLI), M11 (`new` con `cursors` e `W_FIRST_RUN`) y M15a/M15e para el cierre. |

## 4. `docs/changes/arquitectura-plugins-agnostica.md`

**Tabla: Avance parcial propuesto de RC-13, RC-20, RC-28 y RC-32**

| RC | Propuesta |
|---|---|
| RC-13 | Anotar avance parcial en M03: `state.py` adopta `schema: 3` con `cursors[<driver>]` (marca, `emitted_uids` con anillo de 1.000 por driver, `lookback_seconds`, `updated_at`), conserva intactas las entradas de drivers no declarados/desinstalados y rechaza cualquier `schema != 3` con `E_STATE_CORRUPT` (exit 3) y hint de reinicio; se retira la migración `schema: 1` y el bloqueo/permisos se delegan en `_platform`. El `cursors` de salida de `new` (`search.py`) y la conciliación del PRD §11 se cierran en M11/M16. |
| RC-20 | Anotar que la retirada de la migración `schema: 1` se completa en `state.py` en M03; el diccionario del PRD y los consumidores de error se cierran en M13/M14a/M16. |
| RC-28 | Anotar avance parcial en M03: `logging_setup.py` aplica permisos privados con `_platform.chmod_private_dir`/`chmod_private_file` y restablece `_current_run_id = "-"` al cerrar handlers (`close_logging()` nuevo). El campo `backend=` de `event=start` (`cli.py`) se retira en M13. |
| RC-32 | Anotar avance parcial en M03: `state.py` almacena un cursor independiente por driver y `record_new(..., drivers=...)` avanza solo los drivers sanos; la salida `cursors` de `new` y la degradación parcial se completan en M11. |

## 5. Aclaraciones para M16 / dueño de la especificación

**Tabla: Ambigüedades detectadas y decisión aplicada**

| Punto | Decisión aplicada en M03 | Propuesta documental |
|---|---|---|
| Tipo de `cursors[<driver>].last_date_received` | Entero epoch en segundos (Compatible con PRD §11.2, `search.py` y la comparación de umbrales); `updated_at` por cursor en ISO local. | El ejemplo de `state.json` de la especificación muestra `"last_date_received": "2026-12-27T20:15:00Z"` (ISO). Aclarar en RF-115 / PRD §11.2 si el estado guarda epoch (recomendado) o ISO; la salida `new.cursors.previous/current` sigue siendo ISO-8601 y la resuelve M11. |
| Claves raíz de `state.json` | Se conservan `updated_at` y `last_run` de nivel raíz además de `schema` y `cursors`. | Documentar la forma completa en PRD §11.2 (el ejemplo de la especificación muestra solo `schema` y `cursors`). |
| Consistencia por cursor | `cursors[<driver>]` debe tener clave `[a-z0-9_]{1,64}`, y su `last_uid` y su `emitted_uids` deben llevar el prefijo `<driver>:` del propio cursor. | Documentar la regla de validación en PRD §11.2/UT-ST-07. |
| Drivers no instalados | No hay `is_installed` en `StateStore` ni poda ni error: toda entrada de driver se conserva intacta; `StateLoadInfo` queda en `exists`/`persisted_schema`. | Actualizar PRD §11.2 (validación de `schema: 2`, poda y `doctor state`) y el bloque `state` de `doctor` (M13) para informar los drivers de `state.cursors`. |
| `platform_native_driver` | Retirado de `uid.py` (sin fallback por SO). Consumidores fuera de alcance aún lo referencian hasta M09/M10/M11/M13. | Mantener la retirada; los consumidores la eliminan en sus milestones (ver `work/M03-handoff.md`). |
| Cierre de logging | `logging_setup.close_logging()` nuevo; `_close_handlers` restablece `_current_run_id = "-"`. | En M13, `cli._close_logging_handlers` puede delegar en `logging_setup.close_logging()`; reflejarlo en `docs/prd/14-logs.md` si aplica. |

## 6. `TRAZABILIDAD.md`, `MASTER-PLAN.md` y `BITACORA.md`

- Marcar M03 como completado tras el merge del lote 1 y registrar los commits `6d68649`, `f722d00` y el commit de evidencia.
- Anotar que AC-179 y AC-185 reciben cobertura parcial en M03 (`UT-UID-04`, `UT-ST-09`) y se cierran en M09/M10/M11/M13/M15/M16.
- Registrar que UT-ST-06 se retira y que UT-UID-04/UT-ST-09 se dan de alta.

## 7. Migraciones diferidas de consumidores y tests (fuera de M03)

La tabla completa con rutas, líneas y cambio requerido está en `work/M03-handoff.md` §3. Resumen por milestone:

**Tabla: Responsables de las migraciones diferidas de M03**

| Milestone | Archivos | Cambio |
|---|---|---|
| M09 | `src/mailquery/config.py` | Retirar import/uso de `platform_native_driver` e inferencia por SO; exigir `<driver>:`. |
| M10 | `src/mailquery/config_cli.py`, `src/mailquery/init_wizard.py` | Retirar `platform_native_driver` y defaults por SO; exigir `<driver>:`. |
| M11 | `src/mailquery/search.py` | Consumir `AppState.cursors`/`Cursor.emitted_uids`/`record_new(..., drivers=)`; emitir `new.cursors` por driver; retirar `platform_native_driver`. |
| M13 | `src/mailquery/cli.py` (y `cli_help.py` si queda) | Quitar `native_driver=` de `parse_uid`, `StateStore(home)`, bloque `state` de `doctor` con `schema: 3`/cursores, `close_logging()` y `event=start` sin `backend=`. |
| M15a | `tests/test_uid.py` | Retirar `native_driver=`, fallback por SO y expectativas de uid legado; `E_USAGE` sin prefijo. |
| M15e | `tests/test_state.py`, `tests/test_logging.py` | Retirar UT-ST-06/`migrate_uid`, `StateStore(home)`, `schema: 3`, `AppState.cursors`, sin poda; `UT-LOG-03` sin `backend=`. |
| M15b–M15d | `tests/test_fields.py`, `test_integration.py`, `test_mailboxes.py`, `test_multidriver.py`, `test_cli.py` | `StateStore(home)` y contrato `schema: 3`/`cursors` al migrarlos. |
| M16 | `docs/prd/11-modelo-de-datos.md`, `12.05-1-contrato-json.md`, `docs/tests/*` | Conciliar las aclaraciones de §5 y las propuestas de catálogo/matriz. |

## 8. Notas para el orquestador

- M03 no tiene contradicciones bloqueantes en su ámbito; la única deuda relevante
  es la retirada de `platform_native_driver` de `uid.py` antes de que los
  consumidores de M09/M10/M11/M13 lo hayan dejado de importar. Si el orquestador
  prefiere evitar el `ImportError` temporal de `mailquery.config`/`cli` entre
  oleadas, la alternativa sería adelantar la primera fase de M09
  (`config.py`) antes de cerrar el lote 1; no se hizo porque `config.py` está
  fuera del ámbito de M03 y el plan asigna la supresión a M09.
- `tests/test_state.py` y `tests/test_uid.py` fallan hasta M15e/M15a por diseño
  (D-05); no se editaron.
- La evidencia y el handoff no contienen datos reales de correo ni variables de
  entorno privadas.
