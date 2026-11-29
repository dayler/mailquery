# Fases, lotes y gates — cuerpo-sin-citas

Solo lo escribe el orquestador. La leyenda de los semáforos es la de `MASTER-PLAN.md`.

## Fases del plan

**Tabla: Fases del plan**

| Fase | Contenido | Estado |
|---|---|---|
| 0 Preparación | `show-varios-uid` ya está `conciliado` en `develop` (`c96132a`); D-01 deja de aplicar | 🟢 |
| 1 Implementación | Oleadas 1 a 4 (M01 a M06), todas cerradas | 🟢 |
| 2 Integración | Lotes 1 y 2 integrados, PR único con la matriz verde | 🟢 |
| 3 Cierre | Conciliación de la unidad en el PRD y en `docs/tests/` | 🟢 |

### Fase 0

Comprobaciones hechas el 2026-11-29 sobre `develop` en `c96132a`: `show-varios-uid` está
`conciliado (2026-11-29)` y la unidad sigue `aprobado` con los IDs `RF-91`, `ADR-52` y
`AC-93`…`AC-105`. Los rangos de línea de los briefs se recolocaron por encabezado y
función; los IDs tomados desde el commit `cff21c8` son `OL-40` (lo tomó
`show-varios-uid`), `UT-SR-18` (ídem), `UT-SR-19` (reservado por el plan abierto
`tope-de-bytes`), `UT-CLI-17`, `UT-FLD-09`, `UT-MD-10`, `UT-MCP-15`, `DOC-21`
(`salida-compacta`), así que el grupo de Outlook pasa a **OL-41** y el de `search` a
**UT-SR-20** en el brief de M03 y en `TRAZABILIDAD.md`. El resto de los IDs sigue libre.

1. Comprobar que `show-varios-uid` está `conciliado` en `develop` (D-01; `campos-documentados` ya está `conciliado`), que `docs/changes/cuerpo-sin-citas.md` sigue `aprobado` sin cambios desde `cff21c8` y, si cambió o `develop` movió líneas, recolocar los rangos de línea que citan los briefs. Al cumplirse, pasar la fase 0 de 🔴 a 🟡.
2. Comprobar que los IDs de grupo de la sección "Tests" de cada brief siguen libres en `docs/tests/`, en `tests/` (incluida `docs/tests/retired.md`) y en otros planes abiertos de `docs/plan/`; si otro plan tomó alguno, asignar el siguiente libre en el brief y en `TRAZABILIDAD.md`.
3. Escribir en `docs/tests/` las definiciones `[pendiente]` de los grupos nuevos: `UT-CNT-10`, `UT-CNT-11`, `UT-CNT-12` y `UT-BOD-06` en `content.md`; `OL-40` en `outlook-runtime.md`; `UT-SR-19` en `search.md`; `UT-FLD-10` en `output-shape.md`; `UT-CW-15` en `content-wiring.md`; `UT-CLI-18` en `cli-config.md`; `UT-MD-11` en `plugins.md`; `UT-MCP-16` en `mcp-server.md`; `DOC-22` en `docs-packaging.md`.
4. Partir por prefijo cada archivo de `docs/tests/` que pase de 300 líneas con los grupos nuevos (previsiblemente `content.md`, `outlook-runtime.md`, `output-shape.md`, `plugins.md` y `docs-packaging.md`) y actualizar la tabla de prefijos de `TEST-CATALOG.md`.
5. Añadir a "Documentos consumidores" de la unidad, como `pendiente`, cada archivo de `docs/tests/` nuevo de la tarea 4 y `docs/tests/cli-config.md` (por `UT-CLI-18`).
6. Añadir a `docs/tests/acceptance-matrix.md` las filas de `AC-93` a `AC-105` con sus grupos, y actualizar `AC-89` y `AC-92` según la unidad.
7. Marcar `[por actualizar]` los casos existentes cuyo esperado cambia al añadir `quoted_chars` en `show` y `body.quoted_chars` en `search`/`new`, y el corte por defecto (como mínimo los casos de `UT-FLD-04`, `UT-FLD-08`, `UT-SR-11`, `UT-CW-06`, `UT-CLI-16`, `OL-20` en `docs/tests/outlook-data.md`, `TC-01`, `TC-02`, `DOC-01` y `DOC-04` que verifican la fila mínima de `show`, `body` o la ayuda de `--fields`), y revisar `docs/tests/smoke.md` y `docs/tests/state-backends.md` para marcarlos `actualizado` o `sin cambio` en fase 3.
8. Tomar la línea base de la suite en `develop` con el intérprete del venv y anotar fallos y saltos conocidos en `REGISTRO.md` y en el brief de M01.
9. Crear o rebasar `feature/cuerpo-sin-citas` desde `develop` (sin eliminar el worktree antiguo `../mailquery-cuerpo-sin-citas` salvo orden del dueño, D-04) y crear `feature/cuerpo-sin-citas-lote-1` desde ella.

### Fase 3

1. Aplicar a la unidad las transiciones propuestas: filas de conciliación (`RC-01` a `RC-39`) a `implementado`; documentos consumidores a `actualizado` (`docs/config.example.toml` sigue `sin cambio`); desviaciones aprobadas, si las hay; unidad a `implementado`.
2. Ejecutar los grupos `SMOKE` en cada equipo con un cliente de correo real disponible; donde no lo haya, anotar en `REGISTRO.md` que se saltan y por qué (D-09).
3. Comprobar el orden de IDs con el resto de unidades abiertas en `develop`; si alguna unidad abierta tiene IDs anteriores, aplicar el intercambio de `docs/changes/PROTOCOLO.md` antes de conciliar.
4. Conciliación según `docs/changes/PROTOCOLO.md`, como último commit de la rama de la unidad, con la búsqueda de textos obsoletos de `CL-06` en el PRD y en los documentos consumidores.
5. Merge a `develop` por orden del dueño.

## Lotes e integración

**Tabla: Lotes de integración**

| Lote | Milestones | Rama de integración | Corridas de CI previstas |
|---|---|---|---|
| 1 | M01, M02, M03 | `feature/cuerpo-sin-citas-lote-1` | 1 al cerrar el lote (abre el PR) |
| 2 | M04, M05, M06 | `feature/cuerpo-sin-citas-lote-2` | 1 al cerrar el lote, 1 tras el commit de conciliación, 1 de margen para correcciones |

**Tabla: Presupuesto de integración**

| Escenario | PRs | Corridas de matriz | Jobs (15 por corrida: 12 de suite + 3 de instaladores) |
|---|---|---|---|
| Este plan | 1 | 4 en el PR + 1 por el push a `develop` del merge | 75 |
| Un PR por milestone | 7 (6 milestones + conciliación) | 7 en PR + 7 por push a `develop` | 210 |

- **Milestone → lote.** Con el gate local verde, el orquestador integra la rama del milestone en la del lote con `--no-ff`. Sin PR por milestone y sin esperar CI. Un milestone no cierra con la suite local roja, con deuda de documentación o sin su evidencia; la única deuda admitida es la de README, skill, `docs/INTERFACES.md`, recetas y `threat-model.md` que deja M04 (incluidos los dos fallos temporales esperados `test_doc_10_06_skill_lists_the_fields_of_each_command` y `test_doc_10_08_readmes_list_the_show_fields_and_the_parameter_descriptions` en M04 y M05), que es de M06 y se cierra con el lote 2 (D-08).
- **Lote → unidad.** Al cerrar el lote, su rama se integra en `feature/cuerpo-sin-citas` con `--no-ff`. El lote 2 se abre, desde el tip de `feature/cuerpo-sin-citas`, cuando el lote 1 está integrado y la matriz del PR está verde.
- **PR único.** De `feature/cuerpo-sin-citas` a `develop`, abierto al cerrar el lote 1 y actualizado al cerrar el lote 2. Las correcciones se empujan al mismo PR. Solo se integra con la matriz completa verde.
- **CI.** `.github/workflows/tests.yml` ya corre solo en PR a `develop` y en push a `develop`, con `cancel-in-progress: true` y límites de 20 y 15 minutos: no cambia (D-03).
- **Versión.** `src/mailquery/__init__.py` no cambia (D-02).
- **Restricciones.** Sin tags, sin release y sin merge a `main` salvo orden del dueño.

## Gates

- **Milestone:** suite local sin fallos nuevos frente a la línea base (salvo `DOC-10.06` y `DOC-10.08` en M04 y M05 según D-08); grupos del milestone verdes solos; evidencia escrita; semáforos, tabla de conciliación y documentos consumidores de la unidad actualizados y coincidentes, salvo la deuda de M06 que admite D-08.
- **Lote:** matriz completa verde en el PR; diff acumulado dentro de los alcances de escritura; integración `--no-ff`; URL de la corrida en `REGISTRO.md`.
- **Fase:** todos los AC (`AC-93`…`AC-105`, `AC-89`, `AC-92`) con evidencia; documentación sin los textos obsoletos de `CL-06`; `-k test_tc_03` verde; `SMOKE` verdes o saltadas con motivo; tabla de conciliación de la unidad actualizada.
