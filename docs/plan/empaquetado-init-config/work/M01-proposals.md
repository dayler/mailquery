# M01 — Propuestas para documentos compartidos

## `docs/changes/empaquetado-e-instaladores-harness.md`

- **RC-02 (parcial):** RF-101 ya está redactado en la unidad; la parte de recursos embebidos queda implementada por M01. No marcar la fila como completa: la deprecación de scripts se implementa en M03.
- **RC-07 (parcial):** añadir al texto de §13.2 la frase de que el paquete instalado incluye `config.example.toml` y `SKILL.md` y los expone mediante `importlib.resources`; la instalación desde PyPI y la deprecación de scripts se cierran en M03/M04.
- **RC-08 (parcial):** AC-146 puede añadirse ya; AC-147 a AC-151 se completan en M02/M03.

## `docs/tests/packaging.md`

Añadir al final:

```markdown
#### PKG-04 — Recursos embebidos

Requisitos: AC-146, RF-101 · Archivo: `tests/test_packaging.py`

**Tabla: Casos de PKG-04**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `read_config_example()` y `read_skill_markdown()` devuelven byte a byte `docs/config.example.toml` y `skills/mailquery/SKILL.md`; `skill_resource_path()` devuelve una ruta de archivo existente. |
| .02 | P | `[tool.setuptools.package-data]` declara ambos recursos para `mailquery.data`; un árbol temporal con solo `.py` y los archivos declarados, importado desde fuera del repositorio, lee los mismos bytes; si `setuptools.build_meta` y `wheel` están disponibles, el wheel generado contiene `mailquery/data/config.example.toml` y `mailquery/data/SKILL.md` con los mismos bytes. |
```

## `docs/tests/acceptance-matrix.md`

Añadir bajo AC-145:

```markdown
| AC-146 | Al instalar el wheel en un entorno aislado, `config.example.toml` y `SKILL.md` se leen vía `importlib.resources` y coinciden byte a byte con `docs/config.example.toml` y `skills/mailquery/SKILL.md` | PKG-04.01–.02 | — |
```