# Propuestas M14b — bugs de `apple_mail` y documentos compartidos

M14b no modifica `src/` ni documentos compartidos fuera de `docs/plan/`. Estas
propuestas se enrutan a M16 (y a los documentos que corresponda en la conciliación).

## 1. Bugs preexistentes del plugin `apple_mail`

Los tres se reproducen con el `src/` sin cambios de M14b (base `5c3ba6f`).

### 1.1 Bug SQLite: afinidad de hilo con `execution="worker_thread"`

**Evidencia.** En la ruta real en subproceso (`test_smoke.py`) y en la sonda
`/tmp/m14b_probe_worker.py` (log `m14b-probe-worker.log`), con el backend real y
`capabilities["execution"]="worker_thread"` sobre el fixture:

- `search --since 1y` ⇒ exit 3, `E_PLUGIN_FAILED`:
  `is corrupt or unreadable: the Envelope Index query failed: SQLite objects created in a thread can only be used in that same thread.`
- `mailboxes` ⇒ exit 3, `E_PLUGIN_FAILED`: `driver 'apple_mail' failed`.

Causa: la conexión SQLite se abre en el hilo llamador y se usa en el worker. No es
una regresión de M14b; M14a ya lo registró en `evidencia/M14a.md`.

- **Opción A (preferida, coherente con la arquitectura):** diferir la apertura de la
  conexión SQLite al hilo worker (mismo patrón diferido de `native_ids`, RF-118
  L170), manteniendo `execution="worker_thread"` y `UT-PL-09.01` en verde.
- **Opción B:** declarar `execution="direct"` en `apple_mail/backend.py` (L59) por
  afinidad de hilo (como COM STA, RF-118 L175). **Consecuencia contractual:** cambia
  la capacidad declarada del plugin; rompe `UT-PL-09.01`
  (`tests/test_apple_mail_plugin.py:121–136` afirma `worker_thread`), que debe
  actualizarse, y requiere aprobar el cambio de capacidad bajo D-09.

Alcance del fix: `src/mailquery_plugins/apple_mail/**` y
`tests/test_apple_mail_plugin.py`. Enrutado a M16.

### 1.2 Bug validador `parse_native_id` (`int` frente a `str`)

**Evidencia.** Cualquier `mailquery attachment <uid>` falla antes de extraer:
exit 3, `E_PLUGIN_FAILED`,
`core [E_PLUGIN_FAILED]: driver 'apple_mail' returned an invalid result for parse_native_id`.
`tests/test_integration.py` (19 fallos) y `tests/test_content_wiring.py`
(`UT-CW-06.02`) quedan bloqueados por este error.

Causa: `AppleMailBackend.parse_native_id` (`apple_mail/backend.py:317`) devuelve
`int`, el contrato base lo admite (`backends/base.py:277`, `int | str`) y el
validador del runtime solo acepta `str` (`plugins/runtime.py:591`,
`"parse_native_id": _valid_str`).

- **Opción A (preferida, bug-fix sin cambio de contrato):** cambiar el validador de
  `runtime.py:591` a uno que acepte `int | str` (según `base.py:277`), conservando
  que cualquier otro tipo sea `E_PLUGIN_FAILED`.
- **Opción B:** el plugin devuelve `str` en `parse_native_id`. **Consecuencia
  contractual:** cambia el tipo del id nativo que el plugin expone a la core y puede
  afectar a otros consumidores de `parse_native_id` (por ejemplo `attachments/engine.py`);
  exige revisar el contrato del plugin y añadir pruebas de ambos tipos.

Alcance del fix: `src/mailquery_plugins/apple_mail/**` +
`src/mailquery/plugins/runtime.py` + tests de `apple_mail`/plugins. Enrutado a M16.

### 1.3 Bug de claves en `recipients()` de `apple_mail` (`show` sin `to`/`cc`)

**Hallazgo adicional de M14b, no listado en el brief original.** En `show` de
Apple Mail, `to` y `cc` salen vacíos aunque el mensaje tenga destinatarios; `search`
sí los devuelve. Reproducido con el `src/` de la base sin cambios (sonda
`/tmp/m14b_probe4.py`): `show apple_mail:2714 --fields all` ⇒ `to: []`, `cc: []`.
Bloquea 3 casos de `test_integration.py` (`TC-01.07`, `TC-01.10` golden y
`TC-05.01`).

Causa: `_show_target`/`run_show` (`src/mailquery/search.py:1045`, `1062–1072`)
pasan el id nativo como `str` a `_show_command`; allí
`target_backend.recipients([uid])` y `_recipient_lists(recipients, uid)`
(`search.py:1128–1129`) buscan por `str`. `AppleMailBackend.recipients`
(`backend.py:225`) delega en `_fetch_recipients` (`backend.py:590–596`), que
devuelve un dict con claves `int` (`int(uid)`). En `search` las filas llevan el uid
nativo `int` (`search.py:2072`) y por eso coincide; en `show` no.

- **Opción A (preferida, fix local del plugin):** que `AppleMailBackend.recipients`
  devuelva las claves en la misma forma en que recibe los uids (eco del uid pedido,
  consultando internamente con `int`). **Consecuencia contractual:** el plugin
  cumple «recipients per uid» para cualquier representación solicitada; no cambia
  la core; añadir caso de regresión en `test_apple_mail_plugin.py`/`test_backends.py`.
- **Opción B:** en `_show_command` convertir el uid con
  `target_backend.parse_native_id(uid)` antes de `recipients()` y `_recipient_lists()`.
  **Consecuencia contractual:** la core pasa al plugin el uid nativo tipado (`int`
  para `numeric`, `str` para `text`) y el golden de `show` funciona; depende del fix
  1.2 y hace que `show` falle en voz alta (`E_PLUGIN_FAILED`) si `parse_native_id`
  falla, en lugar de devolver destinatarios vacíos.

Alcance del fix: `src/mailquery_plugins/apple_mail/**` (opción A) o
`src/mailquery/search.py` + tests de integración (opción B). Enrutado a M16; se
propone añadirlo al brief de M16 y a la unidad de fix del plugin.

## 2. Tests fuera de ámbito afectados por el contrato nuevo

- **`tests/test_packaging.py::PKG-02.03`** (M16, no M14b): construye una línea
  sintética con el formato antiguo `(backend {backend}; ...)` y reutiliza
  `version_line_regex` de `test_smoke.py`. Al retirar `backend` de `--version`
  (RC-24), el test falla con la regex nueva (log `m14b-packaging-pkg0203.log`).
  Propuesta: actualizar la línea sintética al formato
  `mailquery {v} (Python ...; ...; drivers: ...)` y añadir un caso de dos drivers;
  lo hará M16, que ya tiene `tests/test_packaging.py` en su alcance.
- **Fallos conocidos de los 5 módulos M14b:** los 23 fallos del gate son
  exclusivamente los bugs 1.2 (20) y 1.3 (3); no se skipean ni se cambian
  aserciones para ocultarlos. Deben quedar verdes al aplicar los fixes de M16.
- **Consumidores legados de `tests/fixtures` (`DEFAULT_CONFIG`):** los módulos
  M15a–M15e siguen fuera de ámbito y ya estaban rojos por APIs retiradas; el cambio
  de fixtures (scopes con prefijo `apple_mail:`) no introduce fallos nuevos en
  módulos verdes y es el patrón que M15/M16 deben conservar.

## 3. Documentos compartidos (propuestas de conciliación)

- **`docs/changes/arquitectura-plugins-agnostica.md`:** registrar el bug 1.3 en la
  unidad de fix de `apple_mail` (M16) y confirmar que el fix del validador
  `parse_native_id` es bug-fix sin cambio de contrato (opción A); si se elige la
  opción B en 1.1 o 1.3, actualizar la capacidad/contrato correspondiente (D-09).
- **`docs/tests/acceptance-matrix.md`:** AC-183, AC-186 y AC-188 avanzan con M14b
  al quedar sincronizados los 5 módulos; mantener el estado `parcial` hasta que M16
  cierre los fixes y la suite global. No se proponen IDs nuevos (`UT-PL-12` sigue
  libre para la unidad de fix de `apple_mail`).
- **`docs/tests/` (catálogo de integración/humo):** si la conciliación de M16 lo
  requiere, anotar en la cabecera de los grupos de integración/humo el arnés
  sincronizado: configs con `[scope."<driver>:..."]`, plugin real inyectado con
  `execution="direct"` en proceso, uids `apple_mail:<id>`/`outlook:<part>`, sobre
  plano `{ok, command, code, errors, hint}`, `cursors`, `source.location`, retirada
  de `excluded_stores` y `--version` sin `backend`. M14b no añadió ni renombró casos.
- **`docs/tests/UT-PL` / `UT-CW` / `TC`:** no hay altas de IDs; las descripciones de
  `TC-05.01`, `TC-08.*`, `TC-01.07/10` y `UT-CW-06.02` deben seguir exigiendo
  `to`/`cc` y extracción de adjuntos: sus fallos actuales son bugs de producto, no
  cambios de expectativa.
