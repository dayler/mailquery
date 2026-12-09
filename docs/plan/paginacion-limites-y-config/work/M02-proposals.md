# Propuestas M02 — catálogo de pruebas y matriz de aceptación

Propuestas para que el orquestador aplique en los documentos compartidos. Ninguna se aplicó en la rama del milestone.

## `docs/tests/cli-config.md`

### UT-CFG-09 — Escritor atómico y validador de `config.toml`

- Línea de requisitos: cambiar `Requisitos: RF-105, AC-155` por `Requisitos: RF-105, RF-111, AC-155, AC-177`.
- Fila `.05`: `Validación en memoria: TOML inválido, tipo o rango fuera de §15.1 y clave heredada en lookup_config_key fallan con E_CONFIG_INVALID sin tocar config.toml; las rutas usadas son [commands.search].`
- Fila `.07`: `Catálogo escalar CONFIG_KEYS de 19 claves en [commands]/[runtime] (incluidas commands.url_display y commands.mcp.max_bytes): tipos, rangos y E_CONFIG_INVALID ante clave, tipo o rango inválidos.`
- Fila `.08`: `Serializador determinista: [commands] y [runtime] con sus escalares directos antes de sus subtablas ([commands.search], [commands.new], [commands.attachments], [commands.mcp], [runtime.logging], [runtime.lock]); preserva [scope."..."] y las tablas heredadas, y escapa nombres TOML.`
- Añadir filas:

**Tabla: Casos nuevos propuestos para UT-CFG-09**

| Caso | Tipo | Verifica |
|---|---|---|
| .12 | P | `CONFIG_KEYS` contiene exactamente las 19 claves escalares de las 3 raíces; `commands.url_display` tiene 2 segmentos y `commands.mcp.max_bytes` 3, con default `40000`. |
| .13 | N | `lookup_config_key` y `get_effective_value` rechazan las claves heredadas de 2 segmentos (`search.max_age`, `content.url_display`, `logging.level`, `lock.retries`, `new.lookback`, `attachments.enabled`) con `E_CONFIG_INVALID` y un `hint` que nombra la ruta nueva. |
| .14 | P | `commands.mcp.max_bytes` se escribe en `[commands.mcp]`, se relee con `get_effective_value` y sobrevive a una escritura válida de `config.toml`. |

### UT-CFG-10 — Comando `mailquery config`

- Línea de requisitos: añadir `RF-111, AC-177`.
- Fila `.02`: `config list (texto, --json y --json --compact) muestra las cuentas de [scope] con su mailbox_list y las 19 opciones efectivas con rutas de 2 o 3 segmentos (commands.*, runtime.*).`
- Fila `.03`: `config get <key> (texto y --json) devuelve el valor efectivo de las claves documentadas, incluidas commands.url_display y commands.mcp.max_bytes, usando el default cuando el archivo las omite.`
- Fila `.04`: `Clave desconocida en get o set ⇒ E_CONFIG_INVALID (exit 2) sin escribir; una clave heredada de 2 segmentos (search.max_age, content.url_display, logging.level) ⇒ E_CONFIG_INVALID con hint que nombra la ruta nueva.`
- Fila `.05`: `set válido actualiza el valor en su tabla anidada ([commands.search], [commands.mcp], [commands], [runtime.*]); tipo o rango inválido, o sección no-tabla, ⇒ E_CONFIG_INVALID (exit 2) sin escribir; repetir el valor da No changes.`

### UT-CLI-24 — Ayuda de `mailquery config`

- Línea de requisitos: añadir `RF-111, AC-177`.
- Fila `.01`: añadir al final: `Los ejemplos de config --help usan commands.search.max_age, commands.url_display y runtime.logging.level; config set --help usa commands.mcp.max_bytes.`

### Observación sobre `UT-POL-03`

`UT-POL-03` aparece en `acceptance-matrix.md` y en `tests/test_include_mailbox_policy.py`, pero no tiene fila propia en `docs/tests/cli-config.md` ni en otro archivo de `docs/tests/`. Propuesta: añadir una sección `UT-POL-03 — mailquery config sobre allow_include_mailbox` con una fila que verifique `get`/`list`/`set` de `commands.search.allow_include_mailbox`, o confirmar en el catálogo de su área si ya existe con otro identificador.

## `docs/tests/acceptance-matrix.md`

- Fila `AC-177`: sustituir la evidencia `[pendiente] UT-CFG-09, UT-CFG-10, UT-POL-03, UT-CLI-25, UT-CLI-26` por `UT-CFG-09.12–.14, UT-CFG-10.02–.05, UT-POL-03, UT-CLI-24.01 (parcial; completa con UT-CLI-25.06 y UT-CLI-26 [pendiente])`.
- Mantener el estado de la fila sin marcar como completa: la parte de `mailquery init`/`--advanced` sigue pendiente en M03.
