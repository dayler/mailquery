# M03 — Propuestas para documentos compartidos

## `docs/changes/empaquetado-e-instaladores-harness.md`

- **RC-07 (parte de M03):** la fila de `13-despliegue.md` puede cerrarse cuando M04 aplique su parte documental. El texto de §13.2 debe indicar que `scripts/install.*` y `skills/install.*` siguen disponibles pero están deprecados, muestran un aviso y que el canal recomendado es `pipx install mailquery` / `uv tool install mailquery`, seguido de `mailquery init`, `mailquery mcp install` y `mailquery skill install`.
- **RC-10 (parte de M03):** añadir a la tabla de cambios visibles de 3.0.0 una fila `Deprecación de los scripts de instalación` cuya descripción remita al mismo aviso y a los comandos anteriores.
- **RC-02 (parcial):** RF-101 queda cubierto por M01 (recursos embebidos) y M03 (deprecación de scripts) una vez aplicados ambos; AC-151 se cierra con M03 y M04.

## `docs/tests/cli-config.md`

Añadir después de `UT-INS-01`:

```markdown
#### UT-INS-02 — Aviso de deprecación de los instaladores

Requisitos: RF-101, AC-151 · Archivo: `tests/test_install_scripts.py`

**Tabla: Casos de UT-INS-02**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `scripts/install.sh` contiene el aviso de deprecación con `pipx install mailquery`, `uv tool install mailquery`, `mailquery init`, `mailquery mcp install` y `mailquery skill install`; `sh -n`, `--help` y `--dry-run --no-config` siguen funcionando y el aviso aparece en la salida del dry-run. |
| .02 | P | `scripts/install.ps1` contiene el mismo aviso y el parser de PowerShell no reporta errores cuando `pwsh` está disponible. |
| .03 | P | `scripts/install.bat` contiene el mismo aviso y sigue delegando en `install.ps1`. |
| .04 | P | `skills/install.sh` contiene el mismo aviso; `sh -n`, `--help` y `--dry-run --path DIR` siguen funcionando y el aviso aparece en la salida del dry-run. |
| .05 | P | `skills/install.ps1` contiene el mismo aviso y el parser de PowerShell no reporta errores cuando `pwsh` está disponible. |
```

## `docs/tests/acceptance-matrix.md`

Añadir después de AC-150:

```markdown
| AC-151 | Los cinco instaladores (`scripts/install.sh`, `scripts/install.ps1`, `scripts/install.bat`, `skills/install.sh`, `skills/install.ps1`) muestran un aviso de deprecación en inglés que apunta a `pipx install mailquery` / `uv tool install mailquery` y a `mailquery init`, `mailquery mcp install` y `mailquery skill install`, sin cambiar sus opciones ni su flujo; `README.md`, `README.es.md` y `skills/mailquery/SKILL.md` documentan esa instalación (parte documental en M04) | UT-INS-02.01–.05 | — |
```

## `docs/tests/infrastructure.md`

- Añadir a la lista de omisiones condicionales: `UT-INS-02.01` y `UT-INS-02.04` sin `sh`; `UT-INS-02.02` y `UT-INS-02.05` solo validan el parser de PowerShell cuando `pwsh` está disponible (la comprobación del contenido del aviso corre siempre).