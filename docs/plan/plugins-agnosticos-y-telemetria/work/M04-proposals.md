# Propuestas M04 — catálogo de pruebas, matriz, RC y migraciones diferidas

Documento de propuestas para el orquestador; no modifica documentos compartidos.

## 1. `docs/tests/plugins.md`

**Tabla: Alta propuesta de UT-PL-08**

| Bloque | Contenido propuesto |
|---|---|
| Título | `#### UT-PL-08 — Registro dinámico de entry points y migración a _platform.py` |
| Requisitos y archivo | `Requisitos: RF-112, RF-114, RF-117, AC-179, AC-182, AC-188, AC-189 · Archivo: tests/test_registry_dynamic.py` |
| `.01` | Descubrimiento exclusivo por el grupo `mailquery.backends` (`importlib.metadata.entry_points(group=...)`), sin fallback estático de `apple_mail`/`outlook`. |
| `.02` | Driver no instalado ⇒ `E_DRIVER_UNKNOWN` (exit 2), hint con los drivers instalados o `none`, `plugin_code` nulo. |
| `.03` | Listado alfabético (`installed()`, `versions()`, `declared()`, `entries()`) solo con metadata, sin importar plugins (`load_calls == 0`), deduplicando nombres repetidos y sin filtrar por SO (nombres históricos presentes en cualquier plataforma). |
| `.04` | Versión de entry point desde `.version`, `.dist.version` o `package_version()`; `package_version()` con metadata o `__version__`; `installed_entry_points()` tolera errores de metadata. |
| `.05` | Carga perezosa: `info()`/`load()` solo importan el driver solicitado y reutilizan la carga. |
| `.06` | Nombre de driver inválido, entry points duplicados y `driver` declarado distinto del entry point ⇒ `E_PLUGIN_INCOMPATIBLE`. |
| `.07` | `plugin_api` ausente, booleano o distinto de 1 ⇒ `E_PLUGIN_INCOMPATIBLE`. |
| `.08` | Mapa de capacidades: no mapping, clave faltante/desconocida, valores inválidos de `network`, `body_local`, `readonly`, `attachments`, `native_order` y `execution`; `attachments="remote"` o `body_local=false` sin `network=true` ⇒ `E_PLUGIN_INCOMPATIBLE`. |
| `.09` | `Capabilities.execution` válido (`worker_thread`/`direct`) se valida y se devuelve en la metadata; ausente se omite. |
| `.10` | `check_compatibility()` se invoca antes de `cls(context)` (orden `check` → `init`) y el constructor no se invoca si falla. |
| `.11` | `PluginError(Reason.OS_INCOMPATIBLE, plugin_code=...)` ⇒ `E_PLUGIN_INCOMPATIBLE` (exit 3) con `message`, `hint` del plugin o por defecto y `plugin_code` propagado; otras razones conservan su código y `plugin_code`. |
| `.12` | Fallo inesperado de `check_compatibility()` o hook ausente ⇒ `E_PLUGIN_INCOMPATIBLE`; un `MailqueryError` del hook se propaga. |
| `.13` | `PluginContext` se pasa al constructor; instancia existente se reutiliza; fábrica con hook funciona; `open_drivers()` conserva orden y contexto; `apple_mail`/`outlook` son plugins normales (sin reservados ni clave `internal`). |
| `.14` | `PluginError` del constructor se mapea con `plugin_code`; fallo genérico del constructor ⇒ `E_PLUGIN_INCOMPATIBLE`; `MailqueryError` del constructor se propaga; la carga del entry point se cachea. |
| `.15` | Fallos de importación: `ImportError` y excepción genérica ⇒ `E_PLUGIN_INCOMPATIBLE`; `PluginError` ⇒ código mapeado con `plugin_code`; `MailqueryError` se propaga. |
| `.16` | `registry.py` sin `INTERNAL_TARGETS`, `INTERNAL_CAPABILITIES`, `_internal_available`, `RESERVED_DRIVER_NAMES`, `sys.platform`, `platform.system` ni imports de `mailquery.backends`; `paths.py` y `cli_style.py` sin `sys.platform`/`platform.system`. |
| `.17` | Shim `backends/__init__.py` solo importa `__future__` y `typing` a nivel de módulo (AST); sus stubs `get_backend`/`backend_class` lanzan `RuntimeError`. |
| `.18` | `paths.py`: `path_limits()` delega en `_platform`; layout `cache_root`/`message_dir`/`attachment_path`; fallback a `stable_identifier` por componente y por ruta; validación de `sanitized_name`; rechazo de uid vacío/sin driver/sin nativo/no prefijado (`E_USAGE`). |
| `.19` | `cli_style.py`: `supports_color` delega en `_platform`; variantes de `TerminalStyle` (colores, glifos ASCII/Unicode, reglas, pasos, `for_stream`). |

**Tabla: Ajustes propuestos en grupos UT-PL existentes**

| Grupo | Ajuste propuesto |
|---|---|
| UT-PL-01 | Retirar `.02` (fallback de desarrollo), `.04` (nombre reservado ⇒ incompatible) y el filtro por SO de `.09`; `.01` valida el descubrimiento por entry points de los drivers declarados en `pyproject.toml`; añadir que un nombre histórico (`apple_mail`/`outlook`) se acepta como plugin normal si no hay duplicado y que `.03`/`.10` usan entry points falsos con `check_compatibility()`. |
| UT-PL-02 | Añadir caso de `execution` opcional: `worker_thread`/`direct` válidos; valor inválido o de tipo incorrecto ⇒ `E_PLUGIN_INCOMPATIBLE`. |
| UT-PL-03 | `.02` pasa a «todos los entry points descubiertos se listan en cualquier SO, sin filtro de plataforma»; `.05`/`.06` se mantienen; el formato CLI de `--version` sin `backend` se valida en M13. |
| UT-PL-04 | Se conserva sin cambios (`registry.py` solo usa stdlib y `mailquery`). |

## 2. `docs/tests/state-backends.md`

**Tabla: Retiro propuesto de UT-BE-01**

| Grupo | Qué cubría | Lo sustituye |
|---|---|---|
| UT-BE-01 (`tests/test_backends.py`) | Selección del backend por SO (`win32` ⇒ Outlook; cualquier otra plataforma ⇒ Apple Mail) | `UT-PL-08.01–.03` (descubrimiento por entry points y listado alfabético sin filtro por SO) y las pruebas de `--version`/`doctor` sin backend nativo (`UT-PL-03`, `UT-CLI-28` en M13) |

El resto de UT-BE se conserva; UT-BE-01 se retira por completo y pasa a `retired.md`.

## 3. `docs/tests/retired.md`

**Tabla: Retiro propuesto de UT-BE-01**

| ID | Qué cubría | Lo sustituye |
|---|---|---|
| UT-BE-01 (todos los casos) | Selección del backend por sistema operativo (`win32` ⇒ Outlook; otro ⇒ Apple Mail) | `UT-PL-08` (descubrimiento por entry points y listado sin filtro por SO) y M13 (`--version`/`doctor` sin backend nativo) |

## 4. `docs/tests/acceptance-matrix.md`

**Tabla: Cambios propuestos en la matriz de aceptación**

| AC | Cambio propuesto |
|---|---|
| AC-01 | Actualizar la fila: retirar «reservado»; queda «Registro por entry points y `plugin_api = 1`; duplicado o inválido ⇒ `E_PLUGIN_INCOMPATIBLE`»; añadir `UT-PL-08.01`, `.06`, `.07`; conservar `UT-PL-01` y `PKG-01`. |
| AC-02 | Añadir `UT-PL-08.08–.09` (validación de capacidades, incluida `execution`) junto a `UT-PL-02` y `UT-DRV-05`. |
| AC-179 | Añadir fila nueva con cobertura parcial de M04: `UT-PL-08.16` (cero `sys.platform`/referencias a clientes internos en `registry.py`, `paths.py` y `cli_style.py`) y `UT-PL-08.17` (shim sin imports de config ni backends); conservar `UT-OUT-07.08–.14`, `UT-LOG-03`, `UT-UID-04.06`, `UT-BE-06` y los tests AST de M16 para el cierre. |
| AC-182 | Añadir fila nueva con cobertura parcial de M04: descubrimiento por entry points, `check_compatibility()` previa a la instanciación, `OS_INCOMPATIBLE` ⇒ `E_PLUGIN_INCOMPATIBLE` con `plugin_code` y errores estructurados (`UT-PL-08.01–.02`, `.10–.15`); la degradación con `W_PLUGIN_UNAVAILABLE` en `search`/`new`/`mailboxes` y `doctor` se cubre en M11/M13/M15. |
| AC-188 | Añadir fila nueva con cobertura parcial de M04: `versions()` lista alfabéticamente todos los entry points desde metadata sin importarlos ni filtrarlos por SO (`UT-PL-08.03–.04`); la salida CLI de `--version`, `mailboxes` y `show` se cubre en M13/M14a/M15. |
| AC-189 | Añadir fila nueva con cobertura parcial de M04: listar no importa plugins y solo se carga el driver solicitado (`UT-PL-08.03`, `.05`); la ausencia de importación de plugins no declarados en todos los comandos se cubre en M11/M13/M15. |

## 5. `docs/changes/arquitectura-plugins-agnostica.md`

**Tabla: Avance parcial propuesto de RC-06 y RC-24**

| RC | Propuesta |
|---|---|
| RC-06 | Anotar avance parcial en M04: `BackendRegistry` descubre solo entry points `mailquery.backends` (sin fallback estático, nombres reservados ni filtro por SO), valida `plugin_api` y `capabilities` (incluida `execution`), invoca `check_compatibility()` antes de `cls(context)` y mapea `PluginError` a `MailqueryError` con `code`/`plugin_code`/`message`/`hint`; `backends/__init__.py` queda como shim mínimo. Se cierra con entry points en `pyproject.toml` (M09), extracción de plugins (M05–M08), degradación parcial en `search`/`new`/`mailboxes` (M11), `doctor`/CLI (M13) y tests/documentos (M15/M16). |
| RC-24 | Anotar avance parcial en M04: `versions()` lista alfabéticamente todos los entry points desde metadata sin importarlos ni filtrarlos por SO (sin parámetro `platform`). El formato `--version` sin campo `backend`, la impresión de plataforma y la retirada de `backend` en la CLI se cierran en M13; los entry points se declaran en `pyproject.toml` en M09. |

## 6. `TRAZABILIDAD.md`, `MASTER-PLAN.md` y `BITACORA.md`

- Marcar M04 como completado tras el merge del lote 1 y registrar los commits `8fe4f41`, `067afcc` y el commit de evidencia.
- Anotar que AC-179, AC-182, AC-188 y AC-189 reciben cobertura parcial en M04 (`UT-PL-08`) y se cierran en M09/M11/M13/M14a/M15/M16.
- Registrar que UT-BE-01 se retira y que UT-PL-08 se da de alta; UT-PL-01/02/03 se ajustan al contrato sin nombres reservados, sin filtro SO y con `Capabilities.execution`.

## 7. Migraciones diferidas de consumidores y tests (fuera de M04)

La tabla completa con rutas, referencias y cambio requerido está en `work/M04-handoff.md` §3. Resumen por milestone:

**Tabla: Responsables de las migraciones diferidas de M04**

| Milestone | Archivos | Cambio |
|---|---|---|
| M09 | `src/mailquery/config.py`; `tests/fakes/plugin.py`; `tests/test_packaging.py` | Restaurar `config.py` (retirando `platform_native_driver`); añadir `check_compatibility()` a los dobles; retirar `platform=` de `BackendRegistry` en packaging; declarar entry points en `pyproject.toml`. |
| M10 | `src/mailquery/config_cli.py`, `src/mailquery/init_wizard.py` | Abrir plugins vía registro (sin `get_backend`, sin `internal`) y construir `PluginContext` completo. |
| M11 | `src/mailquery/search.py` (y `new`/`mailboxes`) | Capturar `MailqueryError` estructurado de `open()` por driver (con `plugin_code`) para la degradación parcial y `W_PLUGIN_UNAVAILABLE`; formato `<driver> [<CODE>|<PLUGIN_CODE>]: <message>`. |
| M13 | `src/mailquery/cli.py` (y `cli_help.py`) | Retirar stubs `get_backend`/`backend_class`, `versions(platform=...)`, `RESERVED_DRIVER_NAMES` e `internal`; `--version` con `versions()`; `doctor` uniforme; eliminar el shim `backends/__init__.py`. |
| M14a | `src/mailquery/mcp_server.py` | Consumir el error mapeado con `plugin_code` si aplica al sobre de error MCP. |
| M15a–M15e | `tests/test_plugins.py`, `test_backends.py`, `test_multidriver.py`, `test_search_cursor.py`, `test_group_count.py`, `test_content_wiring.py`, `test_warnings_integration.py`, `test_search.py`, `test_mailboxes_cli.py`, `test_config_writer.py`, `test_doctor.py`, `test_fields.py`, `test_uid.py`, `test_remote_attachments.py`, `test_body_sources.py`, etc. | Retirar `platform=`/`internal`/nombres reservados/fallback de desarrollo; migrar a entry points falsos con `check_compatibility()`; retirar UT-BE-01; usar `BackendRegistry` en lugar de `get_backend`. |
| M16 | `docs/prd/*`, `docs/tests/*` | Conciliar catálogo, matriz, `retired.md` y PRD con el registro dinámico y `--version` sin `backend`. |

## 8. Notas para el orquestador

- **`tests/test_cli_style.py`:** además de los parches de plataforma, se añadió un guard de importación para `harness_install`/`init_view` (dependen transitoriamente de `mailquery.config`, roto por M03) con `@unittest.skipIf`; los 4 tests de vistas se omiten hasta M09 y se reanudan solos. El archivo pasa de 121 a 126 líneas (lejos del límite de 1050); no se tocó ningún otro test legado.
- **`check_compatibility()` obligatorio en `open()`:** los dobles de `tests/fakes/plugin.py` aún no lo definen; M09 debe añadirlo a `FakePluginBackend` y `plugin_factory` para que `registry.open()` los acepte. M04 define sus propios dobles compatibles en `tests/test_registry_dynamic.py` (dentro del ámbito).
- **`RESERVED_DRIVER_NAMES`:** M04 eliminó su uso e import de `registry.py`; el alias de `mailquery.plugins.api` permanece fuera de `__all__` para `cli.py` y tests legados hasta M09/M11/M13/M15.
- **`DriverMetadata.capabilities`:** `execution` solo aparece si el plugin lo declara; el runtime aplica `worker_thread` por defecto. Si el orquestador prefiere exponer siempre el modo efectivo, es un cambio de una línea en `_validated_capabilities` y del caso `.09`.
- No hay contradicciones bloqueantes en el ámbito de M04.
- La evidencia y las propuestas no contienen datos reales de correo ni variables de entorno privadas.
