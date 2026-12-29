# Empaquetado y metadatos

#### PKG-01 — Empaquetado y entry points

Requisitos: AC-01 · Archivo: `tests/test_packaging.py`

**Tabla: Casos de PKG-01**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `pyproject.toml` declara el grupo `mailquery.backends` con `apple_mail` y `outlook`. |
| .02 | P | Entry points leídos de `pyproject.toml` y resueltos con `BackendRegistry(entry_points=…)` inyectado (cada driver declara `plugin_api: 1`); la comparación con `importlib.metadata.entry_points(group=…)` se omite (`skipTest`) si la distribución instalada no expone el grupo (editable obsoleto/CI) o si difiere en un worktree; sin fallback estático. |
| .03 | P | `pyproject.toml` toma la versión de `mailquery.__version__` y el console script `mailquery` no cambia. |


#### PKG-02 — Empaquetado

Requisitos: AC-18, RF-33, PRD §22.3 · Archivo: `tests/test_install_scripts.py`, `tests/test_packaging.py`

**Tabla: Casos de PKG-02**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `pyproject.toml` toma la versión de `__version__`, que lleva el mayor en desarrollo; grupo `mailquery.backends` con `apple_mail` y `outlook`; console script intacto. |
| .02 | P | Los tests de instaladores construyen `GOOD_VERSION` con `mailquery.__version__` como línea completa de `-v` (`mailquery <v> (Python 3.14.0; Windows 10.0.26200 AMD64; drivers: ...)`) y admiten un caso de dos drivers, no solo la versión. |
| .03 | P | `SMOKE-INSTALL.02` acepta la salida de `-v` de la versión actual sin fijar un literal (se deriva de `__version__`). |


#### PKG-03 — Dependencia `css-inline`

Requisitos: AC-36 · Archivo: `tests/test_packaging.py`

**Tabla: Casos de PKG-03**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | La entrada de `css-inline` es literalmente `css-inline~=0.23.1`: rango de parches `0.23.x` desde `0.23.1`, sin `==`, sin `>=` abierto y sin marcador de plataforma. |
| .02 | N | `pywin32` es la única dependencia con marcador `sys_platform == "win32"`. |
| .03 | P | `[tool.coverage.report].fail_under = 85`, `[tool.coverage.run].branch = true` y `[tool.coverage.run].source == ["src/mailquery", "src/mailquery_plugins"]`; `coverage` no está en `[project].dependencies`. |


#### PKG-04 — Recursos embebidos

Requisitos: AC-146, RF-101 · Archivo: `tests/test_packaging.py`

**Tabla: Casos de PKG-04**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `read_config_example()` y `read_skill_markdown()` devuelven byte a byte `docs/config.example.toml` y `skills/mailquery/SKILL.md`; `skill_resource_path()` devuelve una ruta de archivo existente. |
| .02 | P | `[tool.setuptools.package-data]` declara ambos recursos para `mailquery.data`; un árbol temporal con solo `.py` y los archivos declarados, importado desde fuera del repositorio, lee los mismos bytes; si `setuptools.build_meta` y `wheel` están disponibles, el wheel generado contiene `mailquery/data/config.example.toml` y `mailquery/data/SKILL.md` con los mismos bytes. |
