# M02 — Propuestas para documentos compartidos

## `docs/changes/empaquetado-e-instaladores-harness.md`

- **RC-01 (completa para M02):** añadir a las excepciones de salida no-JSON de RF-16 la salida por defecto de `mailquery mcp install` (sin `--json`), la de `mailquery skill install` (sin `--json` ni `--print`) y `mailquery skill install --print`.
- **RC-02 (parcial):** RF-102 y RF-103 quedan implementados por M02 y pueden marcarse como cubiertos en la subsección nueva; RF-101 sigue parcial porque la deprecación de scripts corresponde a M03.
- **RC-05 (completa para M02):** en la tabla de comandos, actualizar la fila de `mcp` para incluir `serve` e `install` y añadir la fila de `skill install` con `--json` y `--print`.
- **RC-06 (completa para M02):** la ayuda raíz pasa de 7 a 8 comandos de primer nivel (`skill`), la descripción de `mcp` nombra `serve` e `install`, `Output:` incluye las nuevas salidas no-JSON y §12.7 documenta `mailquery mcp --help`, `mailquery mcp install --help`, `mailquery skill --help` y `mailquery skill install --help`.
- **RC-08 (parcial):** AC-147, AC-148, AC-149 y AC-150 pueden añadirse ya; AC-146 llega de M01 y AC-151 corresponde a M03.
- **RC-09 (completa para M02):** en §21.4 documentar `mailquery mcp install` y `mailquery skill install`, aclarar que ninguno se expone en `tools/list` y que ninguno autoriza a modificar `~/.mailquery/config.toml`.
- **RC-10 (parcial):** añadir a la tabla de cambios visibles de 3.0.0 las filas de `mailquery mcp install` y `mailquery skill install`; las de recursos embebidos y deprecación de scripts se cierran en M01/M03.

## `docs/tests/cli-config.md`

Añadir al final:

```markdown
#### UT-CLI-23 — Instaladores informativos `mcp install` y `skill install`

Requisitos: RF-102, RF-103, AC-147, AC-148, AC-149 · Archivo: `tests/test_harness_install.py`

**Tabla: Casos de UT-CLI-23**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `mcp install` sin flags: exit `0`, texto inglés exacto con encabezado, nota de no edición, prompt de copiar y pegar y pie con `--json`; no crea archivos en `HOME` ni `~/.mailquery`. |
| .02 | P | `mcp install --json` y `--compact`: JSON válido con `ok: true`, `command`, `server` (`name`, `transport: "stdio"`, `command`, `resolved_command` resuelto o `null`, `args: ["mcp", "serve"]`), `mcp_servers`, `examples` (`claude_code`, `generic_json`) y `notes`; funciona sin `config.toml`. |
| .03 | N | `mcp install` con `HOME` inexistente o no escribible no falla ni crea directorios. |
| .04 | P | `skill install` sin flags: exit `0`, texto inglés exacto con el prompt que invoca `mailquery skill install --print`; no escribe en disco. |
| .05 | P | `skill install --json` y `--compact`: JSON válido con `ok: true`, `command`, `skill` (`name`, `version`, `filename`, `source_path`, `print_command`), `common_targets` y `notes`. |
| .06 | P | `skill install --print`: exit `0`, `stdout` idéntico byte a byte (UTF-8) a `skills/mailquery/SKILL.md`, sin cabeceras. |
| .07 | N | `skill install --json --print`: exit `2`, JSON de error con `code: "E_USAGE"` y `command: "skill"`. |
```

## `docs/tests/mcp-server.md`

Añadir al final, después de `UT-MCP-23`:

```markdown
#### UT-MCP-24 — Ayudas de instalación y superficie de `tools/list`

Requisitos: RF-102, RF-103, AC-150 · Archivo: `tests/test_harness_install.py`

**Tabla: Casos de UT-MCP-24**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `mailquery mcp --help`, `mailquery mcp install --help`, `mailquery skill --help` y `mailquery skill install --help`: exit `0`, texto plano sin ANSI, secciones `Options:`, `Examples:` y `Notes:`, ancho ≤ 100. |
| .02 | P | `tools/list` de `mailquery mcp serve` devuelve exactamente las 6 herramientas (`search`, `new`, `show`, `attachment`, `mailboxes`, `doctor`) y nunca `mcp install` ni `skill install`. |
```

## `docs/tests/acceptance-matrix.md`

Añadir después de AC-146:

```markdown
| AC-147 | `mailquery mcp install` sin flags termina con exit `0`, imprime en inglés las instrucciones concisas con el prompt de copiar y pegar y la referencia a `--json`, y no crea ni modifica archivos; `--json` con y sin `--compact` emite un único objeto con `ok: true`, `command: "mcp install"`, `server` (`name`, `transport: "stdio"`, `command`, `resolved_command`, `args: ["mcp", "serve"]`), `mcp_servers`, `examples` y `notes` | UT-CLI-23.01–.03 | — |
| AC-148 | `mailquery skill install` sin flags termina con exit `0`, imprime las instrucciones con el prompt que invoca `mailquery skill install --print` y no escribe en disco; `--json` con y sin `--compact` emite un único objeto con `ok: true`, `command: "skill install"`, `skill` (`name`, `version`, `filename`, `source_path`, `print_command`), `common_targets` y `notes` | UT-CLI-23.04–.05 | — |
| AC-149 | `mailquery skill install --print` termina con exit `0` y escribe en `stdout` exactamente el contenido UTF-8 de `skills/mailquery/SKILL.md`; `--json --print` falla con `E_USAGE` (exit `2`) | UT-CLI-23.06–.07 | — |
| AC-150 | Las ayudas de `mcp`, `mcp install`, `skill` y `skill install` terminan con exit `0` y siguen §12.7; `tools/list` conserva exactamente las 6 herramientas de lectura y nunca incluye `mcp install` ni `skill install` | UT-MCP-24.01–.02 | — |
```