# M04 — Propuestas para documentos compartidos

Las rutas de `config.toml` de `docs/tests/` pasan al esquema de 3 raíces: `[search]` → `[commands.search]`,
`[new]` → `[commands.new]`, `[attachments]` → `[commands.attachments]`, `[content].url_display` →
`[commands].url_display`, `[logging]` → `[runtime.logging]` y `[lock]` → `[runtime.lock]`.

## Rutas de `config.toml` por archivo

**Tabla: Reemplazos de rutas en los archivos de área**

| Archivo | Línea | Texto actual | Texto propuesto |
|---|---|---|---|
| `docs/tests/state-backends.md` | 139 | `[lock]` | `[runtime.lock]` |
| `docs/tests/attachments-command.md` | 70 | `[attachments].enabled` | `[commands.attachments].enabled` |
| `docs/tests/attachments-command.md` | 119 | Encabezado `` `[attachments]` y config `` | Encabezado `` `[commands.attachments]` y config `` |
| `docs/tests/attachments-command.md` | 248 | `[attachments].timeout_seconds` | `[commands.attachments].timeout_seconds` |
| `docs/tests/log-output.md` | 73 | `[logging].json` | `[runtime.logging].json` |
| `docs/tests/smoke.md` | 10 | `[attachments]` | `[commands.attachments]` |
| `docs/tests/outlook-data.md` | 222 | `max_scan` (clave suelta) | `[commands.search].max_scan` |
| `docs/tests/plugin-runtime.md` | 114 | `lookback` (clave suelta) | `[commands.new].lookback` |

Nota: en `outlook-data.md` y `plugin-runtime.md` no había rutas heredadas entre corchetes; se propone calificar
las menciones sueltas de `max_scan` y `lookback` con su sección. En `plugin-runtime.md` la fila `.04` de
UT-MD-04 cita `lookback` como ventana del cursor de `new`, no como ruta; el orquestador puede descartar esa fila
si prefiere dejar la mención sin calificar.

## Matriz de aceptación

**Tabla: Reemplazos de rutas en `docs/tests/acceptance-matrix.md`**

| AC | Línea | Reemplazo |
|---|---|---|
| AC-14 | 24 | `[attachments]` → `[commands.attachments]` |
| AC-17 | 27 | `[attachments].timeout_seconds` → `[commands.attachments].timeout_seconds` |
| AC-28 | 38 | `[content].url_display` → `[commands].url_display` |
| AC-34 | 44 | `[content].url_display` → `[commands].url_display` |
| AC-43 | 53 | `[attachments].timeout_seconds` → `[commands.attachments].timeout_seconds` |
| AC-80 | 90 | `[lock]` → `[runtime.lock]` |
| AC-125 | 135 | `[search].max_age` → `[commands.search].max_age` |
| AC-126 | 136 | `[search].max_age` → `[commands.search].max_age` |
| AC-127 | 137 | `[search].max_age` → `[commands.search].max_age` |
| AC-128 | 138 | `[search].max_age` → `[commands.search].max_age`; `[search].max_scan` → `[commands.search].max_scan` |
| AC-132 | 142 | `[search].max_scan` → `[commands.search].max_scan` |

Las filas AC-176 y AC-178 ya usan las rutas nuevas y no requieren cambios de ruta. La suite automatizada de
M04 actualiza las aserciones y fixtures correspondientes; no se proponen cambios de IDs ni de casos en el
catálogo.
