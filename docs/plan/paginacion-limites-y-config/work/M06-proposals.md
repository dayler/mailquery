# Propuestas — M06

Cambios para los documentos compartidos. El orquestador los aplica al integrar; este archivo no modifica `docs/tests/`.

## `docs/tests/cli-config.md`

**Tabla: Reemplazos propuestos en cli-config**

| Ubicación | Texto actual | Texto propuesto |
|---|---|---|
| `UT-CFG-02` `.01` | `[logging].retention_days = 7` | `[runtime.logging].retention_days = 7` |
| `UT-CFG-03` título | ``#### UT-CFG-03 — `[content]` `` | ``#### UT-CFG-03 — `[commands].url_display` `` |
| `UT-CFG-03` `.03` | `Una clave desconocida en `[content]`` | `Una clave desconocida en `[commands]`` |
| `UT-CFG-03` `.04` | `` `content = 1` (valor que no es una tabla) `` | `` `commands = 1` (valor que no es una tabla) `` |
| `UT-CFG-04` título | ``#### UT-CFG-04 — `[attachments].timeout_seconds` `` | ``#### UT-CFG-04 — `[commands.attachments].timeout_seconds` `` |
| `UT-CFG-06` `.01` | `de `[logging]` aunque el resto` | `de `[runtime.logging]` aunque el resto` |
| `UT-CFG-06` `.02` | `o `[logging]` inválida` | `o `[runtime.logging]` inválida` |
| `UT-CFG-07` título | ``#### UT-CFG-07 — `[lock]` `` | ``#### UT-CFG-07 — `[runtime.lock]` `` |
| `UT-CFG-07` `.01` | `Sin `[lock]`:` | `Sin `[runtime.lock]`:` |
| `UT-CFG-07` `.06` | `La clave `max_delay_ms` en `[lock]`` | `La clave `max_delay_ms` en `[runtime.lock]`` |
| `UT-CFG-07` `.07` | `Los `hint` de sección desconocida y de clave de primer nivel desconocida nombran `[lock]`, después de `[content]`.` | `Los `hint` de sección desconocida y de clave de primer nivel desconocida nombran `[scope]`, `[commands]` y `[runtime]`.` |
| `UT-CFG-07` `.08` | `con `[lock] retries = 11`` | `con `[runtime.lock] retries = 11`` |
| `UT-CFG-08` título | ``#### UT-CFG-08 — `[search].max_age` `` | ``#### UT-CFG-08 — `[commands.search].max_age` `` |
| `UT-CFG-08` `.01` | `o de `[search].max_age`` | `o de `[commands.search].max_age`` |
| `UT-CFG-08` `.05` | `Clave desconocida en `[search]`` | `Clave desconocida en `[commands.search]`` |
| `UT-CFG-11` `.08` | `El adaptador temporal mantiene la compatibilidad con `tests/test_config.py` y sigue leyendo las seis secciones heredadas.` | `Un archivo con las seis secciones heredadas (`[search]`, `[new]`, `[attachments]`, `[content]`, `[logging]` y `[lock]`) ⇒ `E_CONFIG_INVALID`. ` |
| `UT-CFG-11` `.09`–`.14` | prefijo `[pendiente]` | quitar `[pendiente]` |
| `UT-CFG-11` `.15` | prefijo `[pendiente]` | quitar `[pendiente]` |

## `docs/tests/plugins.md`

**Tabla: Reemplazos propuestos en plugins**

| Ubicación | Texto actual | Texto propuesto |
|---|---|---|
| `UT-DRV-04` título | ``#### UT-DRV-04 — `[attachments]` `` | ``#### UT-DRV-04 — `[commands.attachments]` `` |
| `UT-DRV-04` `.05` | `Clave desconocida en `[attachments]` o sección desconocida` | `Clave desconocida en `[commands.attachments]` o sección desconocida` |

## `docs/tests/acceptance-matrix.md`

**Tabla: Cambios propuestos en la matriz de aceptación**

| Fila | Cambio |
|---|---|
| `AC-176` | Sustituir `UT-CFG-11.01–.08 (parcial; completa con UT-CFG-11.09–.15 [pendiente])` por `UT-CFG-11.01–.15`. |

Las filas de `UT-CFG-01` y `UT-CFG-05` no cambian: ya nombran `max_size_mb` y `[runtime.logging].json`, sin rutas heredadas.
