# Propuestas M03 — documentos compartidos

Solo el orquestador aplica estos cambios.

## `docs/tests/search.md`

El archivo tiene 397 líneas antes de esta propuesta (tope 300). Aplicar la regla
de partición del `TEST-CATALOG.md` antes de añadir el grupo; sin partir, el
archivo quedaría en ~412 líneas. Partición sugerida: mover `UT-SR-25` a
`UT-SR-29` (filtros y opciones de coincidencia) a un archivo de área propio y
dejar `search.md` para los grupos base; después añadir el grupo siguiente.

**Grupo propuesto (al final del área de `UT-SR`):**

```markdown
#### UT-SR-30 — Aviso `W_COSTLY_SCAN` en las variantes de `search`

Requisitos: RF-99, AC-140, AC-141 · Archivo: `tests/test_warnings_search.py`

**Tabla: Casos de UT-SR-30**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | B | `search --text` plano con 150 cuerpos leídos emite `W_COSTLY_SCAN` con el texto exacto; con 149 lecturas y menos de 3000 ms no lo emite. |
| .02 | B | `duration_ms >= 3000` emite el aviso con los segundos redondeados a un decimal; con 2999 ms no lo emite. |
| .03 | P | `--group-by` y `--count` emiten el aviso al superar cualquiera de los dos umbrales. |
| .04 | B | Orden `scope_warnings` → `W_RESULTS_TRUNCATED` → `W_COSTLY_SCAN` → warnings de cuerpo, también con `--fields snippet` y `--max-bytes`. |
| .05 | N | `scan.mode == "metadata"` con duración sobre el umbral no emite el aviso. |
| .06 | N | `new`, `show`, `attachment`, `mailboxes` y `doctor` no emiten el aviso. |
| .07 | P | Paridad con Outlook en `search --text` sobre el umbral. |
| .08 | P | Paridad con un plugin externo en `search --text` sobre el umbral. |
| .09 | P | Dos invocaciones consecutivas emiten el aviso en ambas y no crean ni modifican estado ni historial en `~/.mailquery/`. |
| .10 | N | Añadir `[search.hints]` a `config.toml` falla con `E_CONFIG_INVALID` (exit 2). |
```

## `docs/tests/TEST-CATALOG.md`

En la tabla de prefijos, fila `UT-SR`, añadir `tests/test_warnings_search.py` a
la columna **Archivo**.

## `docs/tests/acceptance-matrix.md`

- Fila `AC-140`: completar la referencia de pruebas a
  `UT-OUT-05.09, UT-SR-30.01–.08`.
- Añadir la fila que falta:

```markdown
| AC-141 | Dos invocaciones consecutivas de `search --text` sobre umbral emiten `W_COSTLY_SCAN` en ambas (sin cooldown) y no crean ni modifican `state.json` ni historial en `~/.mailquery/`; no existe clave nueva en `config.toml` (`[search.hints]` ⇒ `E_CONFIG_INVALID`) | UT-SR-30.09–.10 | — |
```

## Estado de `RC-01`, `RC-02`, `RC-05`, `RC-06`, `RC-07`, `RC-08` (parte `W_COSTLY_SCAN`)

M03 completa la parte de `RF-99`/`AC-140`/`AC-141` en código y pruebas. La tabla
de conciliación sigue en `pendiente`: el estado `implementado` se aplica en el
cierre (M05) al conciliar la unidad. Contenido que queda respaldado:

- **RC-01:** punto de `W_COSTLY_SCAN` en el resumen de F3.
- **RC-02:** fila de `RF-99` (la fila de `RF-100` ya está cubierta por M01/M02).
- **RC-05:** fila de `W_COSTLY_SCAN` en el catálogo de warnings.
- **RC-06:** posición del aviso después de alcance/truncado y antes de
  cuerpo/contenido.
- **RC-07:** `AC-140` y `AC-141` (los demás criterios corresponden a M01/M02/M05).
- **RC-08:** fila de `W_COSTLY_SCAN` en `search` para 3.0.0.

## Pendiente para el orquestador

- Partir `docs/tests/search.md` antes de añadir `UT-SR-30` (supera el tope de
  300 líneas desde antes de M03).
- Aplicar las marcas de estado de las RC en M05, no ahora.