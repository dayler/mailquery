# M04 — Propuestas para documentos compartidos

## `docs/changes/empaquetado-e-instaladores-harness.md`

- **RC-01 a RC-10:** marcar como `implementado` una vez integrado M03. M02 cubrió los comandos y M04 la documentación consumidora y la promoción de `skill`; M03 cierra la deprecación de scripts y AC-151.
- **Documentos consumidores:** pasar a `actualizado` los cinco:
  - `README.md`: actualizado
  - `README.es.md`: actualizado
  - `skills/mailquery/SKILL.md`: actualizado
  - `skills/README.md`: actualizado
  - `docs/INTERFACES.md`: actualizado
- **Estado de la unidad:** proponer `implementado` cuando M03 esté integrado.
- **Checklist de conciliación:** `CL-05` puede pasar a `cumplido` (ningún documento consumidor queda `pendiente`); `CL-06` requiere la búsqueda final del orquestador sobre el PRD y los documentos consumidores.

## `docs/tests/docs-packaging.md`

Añadir al final:

```markdown
#### DOC-30 — Documentación de empaquetado y de los comandos de instalación

Requisitos: RF-101, RF-102, RF-103, AC-151 · Archivo: `tests/test_harness_docs.py`

**Tabla: Casos de DOC-30**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `README.md` y `README.es.md` documentan la instalación desde PyPI (`pipx install mailquery` / `uv tool install mailquery`), `pipx install .` como desarrollo, `mailquery mcp install`, `mailquery skill install` (`--json`, `--print`) y la deprecación de `scripts/install.*` y `skills/install.*`. |
| .02 | P | `skills/mailquery/SKILL.md` y `skills/README.md` documentan `mailquery mcp install`, `mailquery skill install` y la regla explícita de no modificar `~/.mailquery/config.toml` ni ejecutar comandos de configuración de operador. |
| .03 | P | `docs/INTERFACES.md` documenta `mcp install`, `skill install`, `--json`, `--print` y las excepciones no-JSON. |
| .04 | N | Ningún documento consumidor contiene `preflight`, `standard library only`, `solo biblioteca estándar`, «seven commands» ni «siete comandos». |
```

## `docs/tests/acceptance-matrix.md`

Añadir después de AC-150:

```markdown
| AC-151 | Los scripts de instalación muestran un aviso de deprecación hacia PyPI y la CLI; `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` documentan la instalación desde PyPI, `mailquery mcp install` y `mailquery skill install` | DOC-30.01–.04 | — |
```

## Briefs de M07 y M08 (plan)

`src/mailquery/cli.py` ya no declara `_ALL_COMMANDS` tras M04. Los briefs de M07 y M08 todavía indican añadir `"config"` / `"init"` a `_ALL_COMMANDS`; deben actualizarse para añadir el comando directamente a `COMMANDS` (o reintroducir el alias de forma temporal) antes de lanzarlos.