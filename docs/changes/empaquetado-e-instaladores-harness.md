---
aliases: ["Empaquetado de recursos e instaladores de harness"]
tags: [cambio]
---

# Empaquetado de recursos e instaladores de harness (`mcp install`, `skill install`)

**Tipo:** funcionalidad
**Base:** PRD 2.20
**Fecha:** 2026-12-06
**Aprobación:** Ariel Salazar Hinojosa, 2026-12-06
**Paquete:** 3.0.0 (menor)

## Estado

conciliado (2026-12-06)

## Contexto

Hoy `mailquery` asume que el usuario clona el repositorio para instalar el paquete (`pipx install .`), copiar `docs/config.example.toml` y registrar el servidor MCP o la skill mediante scripts externos (`scripts/install.sh`, `scripts/install.ps1`, `scripts/install.bat`, `skills/install.sh`, `skills/install.ps1`). Cuando `mailquery` se instala directamente desde PyPI (por ejemplo con `pipx install mailquery` o `uv tool install mailquery`), el usuario no tiene el repositorio clonado en disco, por lo que no dispone de `docs/config.example.toml`, de `skills/mailquery/SKILL.md` ni de instrucciones portables para configurar su harness de agentes.

Alternativas descartadas:

- **Editar automáticamente archivos de configuración de terceros (Claude Code, Codex, Cursor, etc.).** Cada harness cambia de ruta y formato con frecuencia, añade fragilidad multiplataforma y contradice el principio de no tocar archivos fuera de `~/.mailquery`. En su lugar, `mailquery mcp install` y `mailquery skill install` son estrictamente de solo lectura: por defecto imprimen un prompt conciso listo para copiar y pegar en cualquier harness, y con `--json` (y `--print` en `skill`) entregan la definición estructurada y el contenido íntegro.
- **Publicar canales adicionales (Homebrew, Scoop, WinGet) en esta unidad.** Queda fuera de alcance; PyPI (`pipx` / `uv`) es el único canal de distribución cubierto y su publicación o verificación en el índice queda fuera de alcance (se asume `mailquery` ya instalado).
- **Eliminar de inmediato los scripts de instalación del repositorio.** Se conservan actualizados para compatibilidad de quienes clonan el repositorio, pero marcados como deprecados con aviso hacia el flujo desde el paquete.

## Requerimiento

Esta unidad empaqueta los recursos necesarios dentro del wheel de `mailquery`, añade los comandos de solo lectura `mailquery mcp install` y `mailquery skill install`, y marca como deprecados los scripts de instalación del repositorio.

### 1. Recursos embebidos en el paquete y deprecación de scripts

- El paquete Python (`src/mailquery/`) incluye como recursos embebidos accesibles en ejecución mediante `importlib.resources`:
  - La plantilla de configuración (`config.example.toml`), con una única fuente de verdad sincronizada con `docs/config.example.toml` (o referenciada en el empaquetado sin duplicar contenido divergente).
  - La skill del harness (`SKILL.md`), sincronizada con `skills/mailquery/SKILL.md`.
- La instalación desde PyPI (`pipx install mailquery` o `uv tool install mailquery`) es el canal principal documentado en §13.2; la instalación desde el repositorio clonado (`pipx install .`) queda como opción de desarrollo.
- Los scripts `scripts/install.sh`, `scripts/install.ps1`, `scripts/install.bat`, `skills/install.sh` y `skills/install.ps1` se mantienen funcionales y actualizados en el repositorio, pero quedan **deprecados**: muestran un aviso en su salida indicando que el método recomendado es instalar desde PyPI y usar `mailquery init`, `mailquery mcp install` y `mailquery skill install`.

### 2. Subcomando `mailquery mcp install`

`mailquery mcp` incorpora el subcomando `install` junto al existente `serve`. Es un comando informativo de **solo lectura**: nunca crea, modifica ni elimina archivos de configuración de harnesses de terceros ni `~/.mailquery/config.toml`, no toma el lock de ejecución, no abre ningún backend de correo y no se expone como herramienta del servidor MCP (`mailquery mcp serve`).

**Opciones:**

- `-h`, `--help`: muestra la ayuda en inglés con `Options`, `Examples` y `Notes` y sale con código `0`.
- `--json`: emite un único objeto JSON en `stdout` (respeta `--compact` global).

**Salida por defecto (sin `--json`, texto humano en inglés, excepción de RF-16):**

```text
mailquery MCP server — installation instructions
(mailquery does not edit third-party client configs; use the prompt below.)

Prompt for any AI harness (COPY & PASTE):
  Register the `mailquery` stdio MCP server in your user-level MCP configuration
  using the JSON specification returned by `mailquery mcp install --json`.
  Do not modify ~/.mailquery/config.toml.

Run `mailquery mcp install --json` for the machine-readable specification and client examples.
```

**Salida con `--json` (objeto JSON en `stdout`, exit `0`):**

- `ok`: `true`
- `command`: `"mcp install"`
- `server`:
  - `name`: `"mailquery"`
  - `transport`: `"stdio"`
  - `command`: `"mailquery"`
  - `resolved_command`: ruta absoluta resuelta del ejecutable `mailquery` en el entorno actual (o `null` si no se resuelve en `PATH`)
  - `args`: `["mcp", "serve"]`
- `mcp_servers`: `{"mailquery": {"command": "mailquery", "args": ["mcp", "serve"]}}`
- `examples`: objeto con comandos o fragmentos de registro habituales (al menos `claude_code`: `"claude mcp add --scope user mailquery -- mailquery mcp serve"` y `generic_json`: la entrada `mcpServers` estándar).
- `notes`: lista de strings breves en inglés indicando que no se editan archivos de terceros, que el servidor se lanza bajo demanda con stdin vacío y que en macOS el permiso FDA corresponde a la app que lanza el servidor.

### 3. Comando `mailquery skill install`

Se añade el comando de primer nivel `mailquery skill` con el subcomando `install`. Es un comando informativo de **solo lectura**: nunca crea, modifica ni elimina archivos en directorios de skills de terceros ni `~/.mailquery/config.toml`, no toma el lock de ejecución, no abre ningún backend de correo y no se expone como herramienta del servidor MCP.

**Opciones de `mailquery skill install`:**

- `-h`, `--help`: muestra la ayuda en inglés con `Options`, `Examples` y `Notes` y sale con código `0`.
- `--json`: emite un único objeto JSON en `stdout` (respeta `--compact` global).
- `--print`: imprime el contenido íntegro del `SKILL.md` embebido en el paquete tal cual en `stdout` (UTF-8, sin envoltorio adicional) y sale con código `0`.
- `--json` y `--print` son mutuamente excluyentes: pasarlas juntas falla con `E_USAGE` (exit `2`).

**Salida por defecto (sin `--json` ni `--print`, texto humano en inglés, excepción de RF-16):**

```text
mailquery skill — installation instructions
(mailquery does not edit third-party client configs; use the prompt below.)

Prompt for any AI harness (COPY & PASTE):
  Run `mailquery skill install --print` and save its output as the `mailquery`
  skill (`mailquery/SKILL.md`) in your user-level skills directory. Do not modify
  ~/.mailquery/config.toml.

Run `mailquery skill install --json` for structured metadata or `--print` for raw SKILL.md.
```

**Salida con `--json` (objeto JSON en `stdout`, exit `0`):**

- `ok`: `true`
- `command`: `"skill install"`
- `skill`:
  - `name`: `"mailquery"`
  - `version`: versión actual del paquete `mailquery`
  - `filename`: `"SKILL.md"`
  - `source_path`: ruta del recurso embebido resuelta en el paquete instalado (o indicador de recurso del paquete)
  - `print_command`: `"mailquery skill install --print"`
- `common_targets`: lista de rutas habituales de referencia por harness (por ejemplo `~/.claude/skills/mailquery/SKILL.md`, `~/.codex/skills/mailquery/SKILL.md`, `~/.agents/skills/mailquery/SKILL.md`), claramente documentadas como referencia informativa.
- `notes`: lista de strings breves en inglés indicando que no se editan archivos de terceros y que la skill es de solo lectura.

### 4. Actualización de ayuda, contratos y documentación

- **RF-16 (`06-requisitos-funcionales.md`) y §12.7 (`12.07-ayuda.md`):** se añaden a las excepciones documentadas de salida no-JSON la salida por defecto de `mailquery mcp install` (sin `--json`), la salida por defecto de `mailquery skill install` (sin `--json`) y `mailquery skill install --print`.
- **§12 (`12-cli.md`) y §12.7 (`12.07-ayuda.md`):** la tabla de comandos y la ayuda raíz incluyen `skill` y actualizan la descripción de `mcp` para reflejar `serve` e `install`. `mailquery mcp --help`, `mailquery mcp install --help`, `mailquery skill --help` y `mailquery skill install --help` siguen el formato de §12.7.
- **§21.4 (`21-harness.md`):** el registro del servidor MCP y la instalación de la skill documentan `mailquery mcp install` y `mailquery skill install` (y aclaran que ninguno de los dos se expone como herramienta MCP ni autoriza al agente a editar `~/.mailquery/config.toml`).
- **SKILL.md:** incluye la regla explícita de que el agente nunca debe modificar `~/.mailquery/config.toml` ni ejecutar comandos de configuración de operador.

### Requerimientos

**RF-101. Recursos embebidos en el paquete y scripts de instalación deprecados.** Prioridad M.

**Como** usuario que instala `mailquery` desde PyPI sin clonar el repositorio, **quiero** que el paquete incluya la plantilla de configuración y la skill `SKILL.md` como recursos embebidos, **para** que la CLI sea autocontenida en cualquier entorno.

Condiciones:

- **Recursos accesibles vía `importlib.resources`.** El paquete instalado incluye `config.example.toml` y `SKILL.md` y los lee sin depender del directorio de trabajo ni de un clon del repositorio.
- **Fuente única de verdad.** El contenido embebido coincide con `docs/config.example.toml` y `skills/mailquery/SKILL.md` (verificable por test).
- **Deprecación de scripts.** `scripts/install.sh`, `scripts/install.ps1`, `scripts/install.bat`, `skills/install.sh` y `skills/install.ps1` se mantienen actualizados y muestran un aviso de deprecación recomendando la instalación del paquete y los comandos de la CLI.

Se comprueba con AC-146 y AC-151.

**RF-102. Subcomando `mailquery mcp install`.** Prioridad M.

**Como** usuario que conecta `mailquery` a un harness de agentes, **quiero** obtener las instrucciones y la especificación JSON del servidor MCP con `mailquery mcp install`, **para** registrarlo en cualquier harness sin buscar archivos del repositorio ni permitir que la CLI edite configuraciones de terceros.

Condiciones:

- **Solo lectura y sin dependencias de correo.** No escribe ningún archivo en disco, no toma el lock de ejecución, no abre ningún cliente de correo ni requiere `config.toml` válido.
- **Salida por defecto concisa.** Sin `--json`, imprime en inglés el encabezado, la nota de no edición de configuraciones de terceros, el prompt listo para copiar y pegar en cualquier harness y el pie con referencia a `--json`.
- **Salida estructurada con `--json`.** Con `--json` imprime un único objeto JSON válido en `stdout` con `ok`, `command`, `server` (`name`, `transport`, `command`, `resolved_command`, `args`), `mcp_servers`, `examples` y `notes`; respeta `--compact`.
- **Ayuda y exclusión de MCP.** Soporta `-h`/`--help` según §12.7 y nunca se expone como herramienta de `mailquery mcp serve`.

Se comprueba con AC-147 y AC-150.

**RF-103. Comando `mailquery skill install`.** Prioridad M.

**Como** usuario que quiere instalar la skill de `mailquery` en su harness de agentes, **quiero** obtener las instrucciones, los metadatos JSON y el contenido íntegro de `SKILL.md` con `mailquery skill install`, **para** instalarla en cualquier harness sin clonar el repositorio.

Condiciones:

- **Solo lectura y sin dependencias de correo.** No escribe ningún archivo en disco, no toma el lock de ejecución, no abre ningún cliente de correo ni requiere `config.toml` válido.
- **Salida por defecto concisa.** Sin `--json` ni `--print`, imprime en inglés el encabezado, la nota de no edición de configuraciones de terceros, el prompt listo para copiar y pegar (que invoca `mailquery skill install --print`) y el pie con referencia a `--json` y `--print`.
- **Salida estructurada con `--json`.** Con `--json` imprime un único objeto JSON válido en `stdout` con `ok`, `command`, `skill` (`name`, `version`, `filename`, `source_path`, `print_command`), `common_targets` y `notes`; respeta `--compact`.
- **Impresión íntegra con `--print`.** Con `--print` imprime exactamente el contenido UTF-8 del `SKILL.md` embebido en `stdout`.
- **Exclusión mutua y ayuda.** `--json` y `--print` juntos fallan con `E_USAGE` (exit `2`). `mailquery skill --help` y `mailquery skill install --help` siguen §12.7. Nunca se expone como herramienta de `mailquery mcp serve`.

Se comprueba con AC-148, AC-149 y AC-150.

### Decisión de arquitectura

**ADR-54. Instalación de MCP y skill mediante salida informativa y JSON estructurado, sin editar archivos de terceros.** `mailquery mcp install` y `mailquery skill install` entregan un prompt portable para cualquier harness y una especificación JSON (más `--print` para `SKILL.md`), leyendo recursos embebidos en el paquete mediante `importlib.resources`. Se descarta editar automáticamente configuraciones de harnesses de terceros porque sus rutas y esquemas cambian entre versiones y clientes, y porque mantiene el principio de que `mailquery` nunca escribe fuera de `~/.mailquery`.

## Criterios de aceptación

**AC-146.** Al instalar el wheel de `mailquery` en un entorno aislado (sin el repositorio en el directorio de trabajo), los recursos embebidos `config.example.toml` y `SKILL.md` se leen correctamente vía `importlib.resources` y su contenido coincide byte a byte con `docs/config.example.toml` y `skills/mailquery/SKILL.md`.

**AC-147.** `mailquery mcp install` sin flags termina con exit `0`, imprime en inglés las instrucciones concisas con el prompt de copiar y pegar y la referencia a `--json`, y no crea ni modifica ningún archivo en disco (ni en `HOME` ni en `~/.mailquery`). `mailquery mcp install --json` (con y sin `--compact`) termina con exit `0` y emite un único objeto JSON con `ok: true`, `command: "mcp install"`, `server` (`name`, `transport: "stdio"`, `command`, `resolved_command`, `args: ["mcp", "serve"]`), `mcp_servers`, `examples` y `notes`, incluso sin `config.toml` y sin acceso al cliente de correo.

**AC-148.** `mailquery skill install` sin flags termina con exit `0`, imprime en inglés las instrucciones concisas con el prompt de copiar y pegar que invoca `mailquery skill install --print`, y no escribe en disco. `mailquery skill install --json` (con y sin `--compact`) emite un único objeto JSON con `ok: true`, `command: "skill install"`, `skill` (`name`, `version`, `filename`, `source_path`, `print_command`), `common_targets` y `notes`.

**AC-149.** `mailquery skill install --print` termina con exit `0` y escribe en `stdout` exactamente el contenido UTF-8 de `skills/mailquery/SKILL.md` sin cabeceras ni adornos extra. `mailquery skill install --json --print` falla con `E_USAGE` (exit `2`).

**AC-150.** `mailquery mcp --help`, `mailquery mcp install --help`, `mailquery skill --help` y `mailquery skill install --help` terminan con exit `0` y siguen §12.7. La lista de herramientas devuelta por `tools/list` en `mailquery mcp serve` sigue conteniendo exactamente las 6 herramientas de lectura (`search`, `new`, `show`, `attachment`, `mailboxes`, `doctor`) y nunca incluye `mcp install` ni `skill install`.

**AC-151.** `scripts/install.sh`, `scripts/install.ps1`, `scripts/install.bat`, `skills/install.sh` y `skills/install.ps1` muestran un aviso de deprecación apuntando a la instalación desde PyPI y a los comandos de la CLI. `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` documentan la instalación desde PyPI, `mailquery mcp install` y `mailquery skill install`.

## IDs

- Crea: RF-101, RF-102, RF-103, ADR-54, AC-146, AC-147, AC-148, AC-149, AC-150, AC-151
- Elimina: —

## Dependencias

Ninguna

## Decisiones

- **¿Cómo deben instalar el servidor MCP y la skill los comandos `mailquery mcp install` y `mailquery skill install`?** (2026-12-06): Ambos son de solo lectura y nunca editan archivos de configuración de terceros; por defecto imprimen un prompt conciso listo para copiar y pegar en cualquier harness, con `--json` devuelven la especificación estructurada y `skill install --print` imprime el `SKILL.md` íntegro.
- **¿Qué canales de distribución y scripts cubre esta evolución?** (2026-12-06): PyPI (`pipx` / `uv`) es el único canal cubierto (su publicación no forma parte del alcance); los scripts `scripts/install.*` y `skills/install.*` se mantienen actualizados en el repositorio pero deprecados.

## Glosario

Sin cambios

## Conciliación con el PRD

**Tabla: Conciliación con el PRD**

| ID | Contrato | Archivo | Ancla | Qué cambia | Estado |
|---|---|---|---|---|---|
| RC-01 | Excepciones de salida no-JSON | `06-requisitos-funcionales.md` | RF-16 | Añadir `mcp install` sin `--json`, `skill install` sin `--json` y `skill install --print` a las excepciones documentadas de RF-16 | conciliado |
| RC-02 | Nuevos requisitos funcionales | `06-requisitos-funcionales.md` | después de RF-100 | Añadir subsección con RF-101, RF-102 y RF-103 | conciliado |
| RC-03 | Despliegue con paquete desde PyPI | `08-adr.md` | ADR-08 | Actualizar ADR-08 para reflejar la instalación desde PyPI (`pipx` / `uv`) además de `pipx install .` en desarrollo | conciliado |
| RC-04 | Nueva decisión de arquitectura | `08-adr.md` | después de ADR-53 | Añadir fila de ADR-54 | conciliado |
| RC-05 | Tabla de comandos de la CLI | `12-cli.md` | `` `mcp serve` `` | Actualizar `mcp` para incluir `mcp install` y añadir la fila de `skill install` | conciliado |
| RC-06 | Ayuda raíz y de `mcp` / `skill` | `12.07-ayuda.md` | `La ayuda es texto para humanos` ; `` `mailquery mcp --help` `` | Actualizar el conteo de comandos, la ayuda raíz (comandos, salida no-JSON), la ayuda de `mcp` (`serve` e `install`) y añadir la ayuda de `skill` | conciliado |
| RC-07 | Instalación y scripts deprecados | `13-despliegue.md` | `### 13.2 Instalación` | Documentar la instalación desde PyPI (`pipx` / `uv`), los recursos embebidos en el paquete y la deprecación de `scripts/install.*` y `skills/install.*` | conciliado |
| RC-08 | Nuevos criterios de aceptación | `20-2-criterios-aceptacion.md` | después de AC-145 | Añadir AC-146, AC-147, AC-148, AC-149, AC-150 y AC-151 | conciliado |
| RC-09 | Registro MCP e instalación de la skill | `21-harness.md` | `### 21.4 Servidor MCP` | Documentar `mailquery mcp install` y `mailquery skill install`, su exclusión de `tools/list` y la regla de no modificar `config.toml` | conciliado |
| RC-10 | Cambios visibles de 3.0.0 | `22-versiones.md` | `**Tabla: Cambios visibles de 3.0.0 en ambas plataformas**` | Añadir filas de recursos embebidos, `mcp install`, `skill install` y deprecación de scripts | conciliado |

## Documentos consumidores

- `README.md`: actualizado
- `README.es.md`: actualizado
- `skills/mailquery/SKILL.md`: actualizado
- `skills/README.md`: actualizado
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
| CL-06 | No quedan textos obsoletos en el PRD ni en los documentos consumidores: "de los siete comandos"; "son la única salida no-JSON" sin incluir `mcp install` ni `skill install` | Búsqueda de cada texto | cumplido |
| CL-07 | El defecto registrado está cerrado | Su entrada de `docs/KNOWN-DEFECTS.md` | no aplica |
| CL-08 | La versión del documento, el historial y los próximos IDs libres están al día | Portada e `HISTORIAL.md` | cumplido |
| CL-09 | La suite pasa | Suite completa, con `doc_14` y `doc_15` | cumplido |

## Desviaciones aprobadas

Ninguna
