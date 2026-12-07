---
aliases: ["Inicializador interactivo y gestión de configuración por CLI"]
tags: [cambio]
---

# Inicializador `mailquery init`, comando `mailquery config` y vista legible de `mailboxes`

**Tipo:** funcionalidad
**Base:** PRD 2.20
**Fecha:** 2026-12-06
**Aprobación:** Ariel Salazar Hinojosa, 2026-12-06
**Paquete:** 3.0.0 (menor)

## Estado

conciliado (2026-12-06)

## Contexto

Configurar `mailquery` tras instalar el paquete exige hoy editar `~/.mailquery/config.toml` a mano, consultar `mailquery mailboxes` en JSON para extraer etiquetas o rutas exactas de carpetas y repetir el ciclo con `mailquery doctor` para validar permisos y configuración. Este flujo introduce fricción innecesaria en el primer arranque y al añadir o quitar carpetas con el tiempo.

Alternativas descartadas:

- **Listar y seleccionar carpetas dentro de `mailquery init`.** Una cuenta de correo puede tener cientos de carpetas, lo que vuelve inmanejable el asistente interactivo. Por ello `init` selecciona únicamente cuentas (con `INBOX` por defecto) y guía al usuario a descubrir carpetas puntuales con `mailquery mailboxes --text --account "<account>"` y añadirlas con `mailquery config add`.
- **Añadir una librería TUI externa para el asistente interactivo.** `init` solo requiere un número reducido de preguntas secuenciales, por lo que se implementa íntegramente con la biblioteca estándar de Python sin añadir dependencias de runtime.
- **Ampliar `PLUGIN_API = 1` con un gancho interactivo para configurar plugins.** Las interfaces actuales de `BackendRegistry` y `MailBackend` (`doctor_checks()`, `accounts()`, `mailboxes()`, `resolve_mailbox()`) ya bastan para que `init` y `config add` integren plugins instalados sin cambiar `PLUGIN_API = 1`. Cada plugin sigue siendo dueño exclusivo de `~/.mailquery/<driver>.toml` (RF-37).
- **Incluir autocompletado de shell (`mailquery completion`).** Queda fuera del alcance de esta unidad.

## Requerimiento

Esta unidad añade una vista legible y filtro por cuenta en `mailquery mailboxes`, incorpora el comando `mailquery config` para consultar y editar `~/.mailquery/config.toml` de forma validada y atómica, e introduce el asistente `mailquery init` para la configuración inicial y re-configuración segura.

### 1. Vista legible y filtro por cuenta en `mailquery mailboxes`

`mailquery mailboxes` conserva su salida JSON por defecto (RF-77, RF-78) y añade dos opciones:

- `--account <account>`: filtra la salida (tanto en JSON como con `--text`) a una única cuenta, resuelta con las mismas reglas y orden de §15.2 (`[<driver>:]<etiqueta | email | uuid | prefijo>=8>`). Si la cuenta no existe, es ambigua o el driver no existe, devuelve el error estándar de §15.3 / §12.6 (`E_CONFIG_ACCOUNT_UNKNOWN`, `E_ACCOUNT_AMBIGUOUS`, `E_DRIVER_UNKNOWN`, exit `2`).
- `--text`: emite una vista tabular/agrupada en texto plano en inglés pensada para humanos (excepción de RF-16), ordenada según RF-77, indicando por cada cuenta su identificador visible (`label` / `driver`), si está declarada, y cada carpeta con su `path` exacto (marcando con `*` las carpetas incluidas en el alcance actual). Cuando existen `excluded_stores`, se muestran en un bloque final con su motivo.
- En el servidor MCP (`mailquery mcp serve`), la herramienta `mailboxes` puede exponer el filtro `account`, pero **nunca** expone `text` (MCP entrega siempre JSON compacto, RF-93).

### 2. Comando `mailquery config`

Se añade el comando de primer nivel `mailquery config` para inspeccionar y modificar `~/.mailquery/config.toml` de forma controlada. Soporta `-h`/`--help` en la raíz (`mailquery config --help`) y en cada subcomando (`mailquery config <subcommand> --help`), en inglés y siguiendo §12.7. Nunca se expone como herramienta del servidor MCP.

**Tabla: Subcomandos de `mailquery config`**

| Subcomando | Opciones | Comportamiento |
|---|---|---|
| `path` | `-h`, `--help` | Imprime la ruta de `~/.mailquery/config.toml` e indica si el archivo existe. |
| `list` | `-h`, `--help`, `--json` | Muestra las cuentas declaradas en `[scope]` (con sus `mailbox_list`) y las opciones activas frente a los valores por defecto de §15.1. Por defecto texto legible en inglés; con `--json` un único objeto JSON (respeta `--compact`). |
| `get <key>` | `-h`, `--help`, `--json` | Devuelve el valor efectivo de una clave documentada de §15.1 (p. ej. `search.max_age`, `attachments.enabled`, `content.url_display`, `logging.level`, `lock.retries`). Clave desconocida ⇒ `E_CONFIG_INVALID` (exit `2`). |
| `set <key> <value>` | `-h`, `--help`, `--dry-run` | Actualiza una clave escalar documentada de §15.1. Valida clave, tipo y rango con las mismas reglas que el cargador de `config.toml` (§15.1–§15.3); valor o clave inválidos ⇒ `E_CONFIG_INVALID` (exit `2`) sin escribir. |
| `add <account> [<folder> ...]` | `-h`, `--help`, `--dry-run` | Sin carpetas: declara `[scope."<account>"]` (solo `INBOX` por defecto); si ya estaba declarada, no hace cambios. Con carpetas: asegura el bloque de la cuenta y añade las carpetas indicadas a `mailbox_list` sin duplicados (comparación case-insensitive). Valida la cuenta contra el driver (nativo o `<driver>:`) y cada carpeta mediante `resolve_mailbox(account_uuid, ref)` antes de guardar. |
| `remove <account> [<folder> ...]` | `-h`, `--help`, `--dry-run` | Sin carpetas: elimina el bloque `[scope."<account>"]`. Con carpetas: elimina esas carpetas de `mailbox_list` (si queda vacío, elimina la clave `mailbox_list` y conserva la cuenta con solo `INBOX`). Si la cuenta no está declarada o alguna carpeta indicada no está en `mailbox_list`, falla con `E_USAGE` (exit `2`) sin modificar el archivo. |

**Reglas de escritura segura (compartidas por `mailquery config set/add/remove` y `mailquery init`):**

- **Validación previa en memoria:** el documento TOML resultante se valida en memoria contra el cargador y las reglas de §15 antes de tocar el disco.
- **Sin cambios:** si el contenido resultante no difiere del actual, imprime `No changes.`, no crea respaldo y no escribe en disco (exit `0`).
- **Previsualización con `--dry-run`:** muestra el contenido nuevo (si el archivo no existe) o el diff unificado (`difflib.unified_diff`) y termina con exit `0` sin crear respaldo ni modificar el disco.
- **Respaldo y escritura atómica:** si `~/.mailquery/config.toml` ya existe y hay cambios, crea una copia de respaldo `~/.mailquery/config.toml.bak-<YYYYMMDDHHMMSS>` con permisos `0600` (RNF-05) antes de escribir. Asegura `~/.mailquery/` con permisos `0700` y escribe mediante archivo temporal en el mismo directorio + reemplazo atómico (`os.replace`) con permisos `0600`.
- **Aislamiento de plugins:** nunca lee ni escribe `~/.mailquery/<driver>.toml` (RF-37).

### 3. Asistente `mailquery init`

Se añade el comando de primer nivel `mailquery init`, implementado exclusivamente con la biblioteca estándar de Python (`stdlib`, cero nuevas dependencias de runtime). Nunca modifica ningún store de correo, nunca toca `~/.mailquery/<driver>.toml` y nunca se expone como herramienta del servidor MCP.

**Opciones:**

- `-h`, `--help`: muestra la ayuda en inglés con `Options`, `Examples` y `Notes` (§12.7) y sale con exit `0`.
- `--dry-run`: ejecuta el flujo y muestra el archivo completo (primera vez) o el diff unificado (re-ejecución) sin crear respaldo ni escribir `config.toml`.
- `--yes`: modo no interactivo; omite confirmaciones y requiere al menos un `--account "<account>"`.
- `--account "<account>"` (repetible): selecciona una o más cuentas (`[<driver>:]<etiqueta | email | uuid>`).
- `--advanced`: en modo interactivo, habilita el paso opcional para configurar `search.max_age`, `attachments.enabled` y `content.url_display`.
- **Sin TTY y sin modo no interactivo (`--yes` + `--account`):** falla con `E_USAGE` (exit `2`) explicando cómo invocarlo sin terminal interactiva.

**Flujo de ejecución:**

1. **Preflight (`doctor`):** ejecuta las comprobaciones de entorno y permisos del backend nativo. En modo interactivo, ante falta de FDA en macOS (con opción de abrir Ajustes del Sistema) o ante Outlook cerrado / Object Model Guard en Windows, permite reintentar antes de abortar. Si el entorno no es utilizable, termina con el código de salida correspondiente sin escribir `config.toml`.
2. **Selección de cuentas (nativo + plugins instalados):**
   - Consulta `accounts()` en el backend nativo y en cada plugin instalado en `mailquery.backends` (usando el contrato vigente `PLUGIN_API = 1`).
   - Si un plugin falla en `accounts()` (por ejemplo por ausencia de `~/.mailquery/<driver>.toml`, `AUTH`, `PERMISSION` o `NETWORK`), muestra su `hint` y continúa con el resto de drivers sin abortar el asistente.
   - **No lista carpetas en `init`:** toda cuenta seleccionada se declara con **solo `INBOX` por defecto** (`[scope."<account>"]`, sin `mailbox_list`). Si la cuenta no tiene `INBOX` (p. ej. un PST de archivo), muestra un aviso indicando que deberá añadir al menos una carpeta mediante `mailquery mailboxes --text --account "<account>"` y `mailquery config add "<account>" "<folder path>"`.
   - **Re-ejecución sobre un `config.toml` existente:** preselecciona las cuentas ya declaradas y **preserva** intactos sus `mailbox_list` existentes y el resto de secciones configuradas (`[search]`, `[attachments]`, `[content]`, `[logging]`, `[lock]`).
3. **Opciones avanzadas (solo con `--advanced`):** pregunta opcionalmente por `search.max_age`, `attachments.enabled` y `content.url_display`, validando cada entrada contra §15.1.
4. **Previsualización, confirmación, escritura segura y verificación:**
   - Primera ejecución: muestra el contenido completo de `config.toml` que se va a crear.
   - Re-ejecución: muestra el diff unificado (`difflib.unified_diff`) o `No changes.` si no hay cambios (saliendo con `0` sin tocar el disco).
   - Pide confirmación (omitida con `--yes`; en `--dry-run` sale con `0` sin escribir).
   - Aplica las reglas de escritura segura (validación en memoria, respaldo con marca de tiempo si existía, escritura atómica `0600`) y ejecuta la verificación con `doctor`.
5. **Cierre con próximos pasos opcionales (en inglés):**
   - **Carpetas adicionales:** muestra el recordatorio explícito con los dos comandos:
     - `mailquery mailboxes --text --account "<account>"`
     - `mailquery config add "<account>" "<folder path>"`
   - **Próximo paso opcional — Servidor MCP:** recordatorio de `mailquery mcp install` seguido inmediatamente del prompt listo para copiar y pegar del servidor MCP.
   - **Próximo paso opcional — Skill del harness:** recordatorio de `mailquery skill install` seguido inmediatamente del prompt listo para copiar y pegar de la skill.

### 4. Actualización de reglas del PRD

- **§15 (`15-configuracion.md`):** la regla "La aplicación nunca modifica este archivo" pasa a precisar que los comandos de datos (`search`, `new`, `show`, `attachment`, `mailboxes`), `doctor`, `mcp` y `skill` nunca modifican `config.toml`; únicamente los comandos explícitos de operador `mailquery init` y `mailquery config set/add/remove` pueden crearlo o modificarlo, siempre con validación previa, respaldo con marca de tiempo y escritura atómica `0600`.
- **RF-16 (`06-requisitos-funcionales.md`) y §12.7 (`12.07-ayuda.md`):** se añaden a las excepciones documentadas de salida no-JSON `mailboxes --text`, `init` y `config` sin `--json`.
- **§12 (`12-cli.md`), §12.7 (`12.07-ayuda.md`) y §21 (`21-harness.md`):** se incorporan `init` y `config`, se actualizan `mailboxes` y la ayuda raíz, y se documenta que `init` y `config` son comandos exclusivos del operador humano, excluidos de `tools/list` en `mailquery mcp serve` y prohibidos para el agente en `SKILL.md`.
- **Versión de pre-release (`mailquery.__version__`):** la implementación de esta unidad incrementa el sufijo alpha en `src/mailquery/__init__.py` (de `3.0.0a6` a `3.0.0a7`), sin repetir el número de pre-release en el PRD (§22.3).

### Requerimientos

**RF-104. Vista legible (`--text`) y filtro `--account` en `mailquery mailboxes`.** Prioridad M.

**Como** usuario humano que quiere descubrir carpetas para añadir a su alcance, **quiero** listar las carpetas en formato legible y filtradas por una cuenta concreta con `mailquery mailboxes --text --account "<account>"`, **para** copiar el `path` exacto sin leer JSON extenso.

Condiciones:

- **Compatibilidad JSON por defecto.** Sin `--text`, `mailquery mailboxes` mantiene intacto su contrato JSON (RF-77, RF-78).
- **Filtro `--account`.** Aplica tanto a JSON como a `--text`, resuelve la cuenta según §15.2 y devuelve los errores estándar de §15.3 / §12.6 ante cuenta inexistente, ambigua o driver desconocido (exit `2`).
- **Salida `--text`.** Texto en inglés agrupado por cuenta con el `path` exacto de cada carpeta, marcador `*` en las incluidas y bloque de `excluded_stores` si existen.
- **Exclusión en MCP.** La herramienta `mailboxes` de `mailquery mcp serve` nunca expone `text`.

Se comprueba con AC-152 y AC-161.

**RF-105. Comando `mailquery config` para consultar y editar `~/.mailquery/config.toml`.** Prioridad M.

**Como** usuario operador de `mailquery`, **quiero** consultar y modificar `config.toml` desde la CLI con `mailquery config`, **para** gestionar cuentas, carpetas adicionales y opciones sin editar TOML manualmente ni arriesgar errores de sintaxis.

Condiciones:

- **Subcomandos y ayuda.** Soporta `path`, `list [--json]`, `get <key> [--json]`, `set <key> <value> [--dry-run]`, `add <account> [<folder> ...] [--dry-run]` y `remove <account> [<folder> ...] [--dry-run]`, todos con `-h`/`--help` según §12.7.
- **Validación estricta.** `get` y `set` solo aceptan claves documentadas en §15.1 y validan tipo y rango; `add` valida la cuenta contra el driver (nativo o plugin) y cada carpeta con `resolve_mailbox(account_uuid, ref)` antes de escribir; `remove` falla con `E_USAGE` (exit `2`) si la cuenta o carpeta no está declarada.
- **Escritura atómica y respaldo.** Toda escritura valida en memoria el TOML resultante, omite escribir si no hay cambios, crea respaldo `config.toml.bak-<YYYYMMDDHHMMSS>` (`0600`) cuando el archivo ya existe y reemplaza atómicamente con permisos `0600` (directorio `0700`). `--dry-run` muestra la previsualización o diff sin escribir.
- **Aislamiento.** Nunca lee ni escribe `~/.mailquery/<driver>.toml` y nunca se expone como herramienta de `mailquery mcp serve`.

Se comprueba con AC-153, AC-154, AC-155 y AC-161.

**RF-106. Asistente `mailquery init` para configuración inicial y re-configuración.** Prioridad M.

**Como** usuario que acaba de instalar `mailquery` o quiere añadir cuentas, **quiero** ejecutar `mailquery init`, **para** validar permisos, seleccionar cuentas y generar `~/.mailquery/config.toml` de forma guiada o no interactiva.

Condiciones:

- **Solo biblioteca estándar.** No introduce dependencias de runtime adicionales.
- **Preflight y selección de solo cuentas.** Ejecuta `doctor`, lista cuentas del backend nativo y de plugins sanos (`PLUGIN_API = 1`), tolera fallos de plugins mostrando su `hint` sin abortar, y nunca lista carpetas dentro de `init`: cada cuenta seleccionada se declara con solo `INBOX` por defecto (con aviso si carece de `INBOX`).
- **Re-ejecución segura y `--advanced`.** En re-ejecución preserva `mailbox_list` y secciones existentes; `--advanced` permite ajustar `search.max_age`, `attachments.enabled` y `content.url_display`.
- **Previsualización, modo no interactivo y escritura segura.** Muestra el archivo completo la primera vez y diff unificado en re-ejecución; soporta `--dry-run` y `--yes --account "<account>"` (repetible); falla con `E_USAGE` (exit `2`) si no hay TTY ni flags no interactivas; usa el mismo mecanismo de validación, respaldo y escritura atómica `0600`, seguido de verificación con `doctor`.
- **Cierre con próximos pasos.** Al finalizar muestra el hint para añadir carpetas extra (`mailquery mailboxes --text --account ...` y `mailquery config add ...`) y bloques separados para `mailquery mcp install` y `mailquery skill install`, cada uno con su prompt de copiar y pegar debajo.
- **Garantía read-only y exclusión de MCP.** Nunca modifica ningún store de correo ni `~/.mailquery/<driver>.toml` y nunca se expone como herramienta de `mailquery mcp serve`.

Se comprueba con AC-156, AC-157, AC-158, AC-159, AC-160 y AC-161.

### Decisión de arquitectura

**ADR-55. Asistente `mailquery init` y comando `mailquery config` con biblioteca estándar, escritura atómica con respaldo y exclusión estricta de MCP.** La gestión de `~/.mailquery/config.toml` se concentra en `init` y `config` usando exclusivamente la biblioteca estándar de Python (sin librerías TUI externas), compartiendo un escritor atómico con validación en memoria, respaldo con marca de tiempo y permisos `0600`. `init` selecciona únicamente cuentas (sin listar carpetas) y delega las carpetas adicionales a `mailboxes --text` + `config add`, manteniendo intacta `PLUGIN_API = 1` y excluyendo ambos comandos del servidor MCP para preservar la frontera entre operador humano y harness de agentes.

## Criterios de aceptación

**AC-152.** `mailquery mailboxes --account "<account>"` filtra la salida JSON a esa única cuenta; `mailquery mailboxes --text` y `mailquery mailboxes --text --account "<account>"` terminan con exit `0` e imprimen texto legible en inglés con los `path` exactos y marcador `*` en las carpetas incluidas. Pasar una cuenta inexistente o ambigua en `--account` falla con `E_CONFIG_ACCOUNT_UNKNOWN` o `E_ACCOUNT_AMBIGUOUS` (exit `2`).

**AC-153.** `mailquery config path`, `mailquery config list` (texto y `--json`) y `mailquery config get <key>` (texto y `--json`) devuelven la ruta, el resumen y el valor efectivo de las claves de §15.1. Pedir una clave desconocida en `get` o `set` falla con `E_CONFIG_INVALID` (exit `2`).

**AC-154.** `mailquery config set <key> <value>` valida tipo y rango contra §15.1; `mailquery config add "<account>"` declara `[scope."<account>"]` sin `mailbox_list` (idempotente si ya existe) y `mailquery config add "<account>" "<folder>"` valida la carpeta con `resolve_mailbox` y la añade sin duplicados; `mailquery config remove "<account>" ["<folder>"]` elimina la carpeta o el bloque, y falla con `E_USAGE` (exit `2`) si no estaban declarados sin tocar `config.toml`.

**AC-155.** `mailquery config set/add/remove --dry-run` muestra la previsualización o diff unificado sin crear respaldo ni modificar el disco. Cuando una escritura de `config` o `init` modifica un `config.toml` existente, crea `~/.mailquery/config.toml.bak-<YYYYMMDDHHMMSS>` con permisos `0600`, escribe atómicamente el nuevo archivo con permisos `0600` (directorio `0700`) y, si no hay cambios efectivos, imprime `No changes.` sin crear respaldo ni modificar la fecha del archivo.

**AC-156.** En primera ejecución (sin `config.toml`), `mailquery init --yes --account "<account>"` ejecuta el preflight, genera `~/.mailquery/config.toml` con `[scope."<account>"]` (sin `mailbox_list`), valida con `doctor` y termina con exit `0`. Con `--dry-run`, muestra el archivo completo sin escribirlo. Sin TTY y sin `--yes`/`--account`, `mailquery init` falla con `E_USAGE` (exit `2`).

**AC-157.** En re-ejecución sobre un `config.toml` existente que ya tiene `mailbox_list` y secciones configuradas (`[search]`, `[content]`, etc.), `mailquery init` muestra el diff unificado (o `No changes.`), preserva intactos los `mailbox_list` de las cuentas ya declaradas y las demás secciones, y con `--advanced` permite modificar `search.max_age`, `attachments.enabled` y `content.url_display`.

**AC-158.** Cuando hay un plugin instalado cuyo `accounts()` devuelve error (p. ej. falta `<driver>.toml`, `AUTH` o `NETWORK`), `mailquery init` muestra su `hint`, no modifica `~/.mailquery/<driver>.toml` y continúa con el backend nativo y los demás plugins sanos. Para una cuenta seleccionada sin `INBOX`, `init` muestra el aviso para añadir carpetas con `mailquery mailboxes --text --account` y `mailquery config add`.

**AC-159.** Al completar `mailquery init`, la salida de cierre muestra: (1) el hint de carpetas adicionales con `mailquery mailboxes --text --account` y `mailquery config add`, (2) el bloque opcional del servidor MCP con `mailquery mcp install` y su prompt de copiar y pegar debajo, y (3) el bloque opcional de la skill con `mailquery skill install` y su prompt de copiar y pegar debajo.

**AC-160.** `mailquery init --help`, `mailquery config --help` y `mailquery config <subcommand> --help` para todos los subcomandos (`path`, `list`, `get`, `set`, `add`, `remove`) terminan con exit `0` y siguen §12.7.

**AC-161.** `tools/list` de `mailquery mcp serve` sigue exponiendo únicamente las 6 herramientas de lectura (`search`, `new`, `show`, `attachment`, `mailboxes`, `doctor`), nunca expone `init` ni `config`, y el esquema de la herramienta `mailboxes` no incluye el parámetro `text`. `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` documentan `init`, `config` y `mailboxes --text`/`--account` (y `SKILL.md` prohíbe al agente ejecutar `init` o `config` de escritura). `mailquery.__version__` en `src/mailquery/__init__.py` refleja el incremento de la versión alpha (`3.0.0a7`, visible en `mailquery --version`).

## IDs

- Crea: RF-104, RF-105, RF-106, ADR-55, AC-152, AC-153, AC-154, AC-155, AC-156, AC-157, AC-158, AC-159, AC-160, AC-161
- Elimina: —

## Dependencias

- empaquetado-e-instaladores-harness

## Decisiones

- **¿Cómo debe gestionar carpetas `mailquery init`?** (2026-12-06): `init` nunca lista carpetas (una cuenta puede tener cientos); solo selecciona cuentas y las declara con `INBOX` por defecto, mostrando al final el hint para descubrir carpetas con `mailquery mailboxes --text --account` y añadirlas con `mailquery config add`.
- **¿Qué queda dentro y fuera del alcance entre `config`, `completion` y dependencias TUI?** (2026-12-06): `mailquery config` (con `-h`/`--help` en raíz y subcomandos) entra en el alcance; `mailquery completion` queda fuera; `mailquery init` se implementa con la biblioteca estándar de Python sin nuevas dependencias de runtime.
- **¿Cómo interactúan `init` y `config` con plugins externos?** (2026-12-06): Sin cambios en `PLUGIN_API = 1`; usan `accounts()`, `mailboxes()` y `resolve_mailbox()` de `MailBackend`, toleran fallos de plugins en `init` mostrando su `hint` y nunca leen ni escriben `~/.mailquery/<driver>.toml`.

## Glosario

Sin cambios

## Conciliación con el PRD

**Tabla: Conciliación con el PRD**

| ID | Contrato | Archivo | Ancla | Qué cambia | Estado |
|---|---|---|---|---|---|
| RC-01 | Excepciones de salida no-JSON | `06-requisitos-funcionales.md` | RF-16 | Añadir `mailboxes --text`, `init` y `config` sin `--json` a las excepciones documentadas de RF-16 | conciliado |
| RC-02 | Salida de `mailboxes` con `--account` y `--text` | `06-requisitos-funcionales.md` | RF-77 | Referenciar el filtro `--account` y la vista legible `--text` de RF-104 manteniendo JSON por defecto | conciliado |
| RC-03 | Nuevos requisitos funcionales | `06-requisitos-funcionales.md` | después de RF-103 | Añadir subsección con RF-104, RF-105 y RF-106 | conciliado |
| RC-04 | Nueva decisión de arquitectura | `08-adr.md` | después de ADR-54 | Añadir fila de ADR-55 | conciliado |
| RC-05 | Tabla de comandos de la CLI | `12-cli.md` | `` `mailboxes` `` ; `` `mcp serve` `` | Actualizar `mailboxes` con `--text`/`--account` y añadir las filas de `init` y `config` | conciliado |
| RC-06 | Ayuda raíz y de nuevos comandos | `12.07-ayuda.md` | `La ayuda es texto para humanos` | Actualizar el conteo de comandos, la ayuda raíz (comandos, ejemplos y excepciones no-JSON) y añadir la ayuda de `init`, `config` y `mailboxes --text`/`--account` | conciliado |
| RC-07 | Paso posterior a la instalación | `13-despliegue.md` | `Después de instalar, declara al menos una cuenta` | Indicar `mailquery init` como vía guiada para crear `~/.mailquery/config.toml` y `mailquery config` para gestionarlo | conciliado |
| RC-08 | Excepción controlada para modificar `config.toml` | `15-configuracion.md` | `- La aplicación **nunca** modifica este archivo.` | Precisar que los comandos de datos, `doctor`, `mcp` y `skill` nunca modifican `config.toml`, y que solo `mailquery init` y `mailquery config set/add/remove` pueden crearlo o editarlo con validación, respaldo y escritura atómica `0600` | conciliado |
| RC-09 | Nuevos criterios de aceptación | `20-2-criterios-aceptacion.md` | después de AC-151 | Añadir AC-152 a AC-161 | conciliado |
| RC-10 | Frontera operador vs. harness | `21-harness.md` | `### 21.4 Servidor MCP` | Precisar que `init` y `config` no se exponen en `tools/list`, que `mailboxes` en MCP no expone `text` y que el agente nunca ejecuta comandos de escritura de configuración | conciliado |
| RC-11 | Cambios visibles de 3.0.0 | `22-versiones.md` | `**Tabla: Cambios visibles de 3.0.0 en ambas plataformas**` | Añadir filas de `mailquery init`, `mailquery config` y `mailquery mailboxes --text`/`--account` | conciliado |

## Documentos consumidores

- `README.md`: actualizado
- `README.es.md`: actualizado
- `skills/mailquery/SKILL.md`: actualizado
- `docs/INTERFACES.md`: actualizado

## Checklist de conciliación

**Tabla: Checklist de conciliación**

| ID | Ítem | Cómo se verifica | Estado |
|---|---|---|---|
| CL-01 | Cada fila de "Conciliación con el PRD" está aplicada en su archivo | Revisión fila por fila | cumplido |
| CL-02 | El resto del PRD no cambia | Diff del PRD limitado a los archivos de la tabla, el glosario, el Anexo D, la portada y el historial | cumplido |
| CL-03 | Los IDs de la unidad están creados y eliminados en el PRD, sin huecos ni referencias rotas | `doc_14` | cumplido |
| CL-04 | Las decisiones están en el Anexo D y el glosario está aplicado | Revisión de "Decisiones" y "Glosario" | cumplido |
| CL-05 | Los documentos consumidores están actualizados | Ninguno está `pendiente` | cumplido |
| CL-06 | No quedan textos obsoletos en el PRD ni en los documentos consumidores: "La aplicación **nunca** modifica este archivo" sin la excepción de `init`/`config` | Búsqueda de cada texto | cumplido |
| CL-07 | El defecto registrado está cerrado | Su entrada de `docs/KNOWN-DEFECTS.md` | no aplica |
| CL-08 | La versión del documento, el historial y los próximos IDs libres están al día | Portada e `HISTORIAL.md` | cumplido |
| CL-09 | La suite pasa | Suite completa, con `doc_14` y `doc_15` | cumplido |

## Desviaciones aprobadas

Ninguna
