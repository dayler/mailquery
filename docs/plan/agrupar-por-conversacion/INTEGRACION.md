# Fases, lotes y gates — agrupar-por-conversacion

Solo lo escribe el orquestador. La leyenda de los semáforos es la de `MASTER-PLAN.md`.

## Fases del plan

**Tabla: Fases del plan**

| Fase | Contenido | Estado |
|---|---|---|
| 0 Preparación | Tareas de "Fase 0" | 🟢 |
| 1 Implementación | Oleadas 1 a 3 (M01 a M05) | 🟢 |
| 2 Integración | Cierre de los lotes 1 y 2, PR único y matriz verde | 🟢 |
| 3 Cierre | Tareas de "Fase 3" (incluye comprobación real en macOS) | 🟢 |

### Fase 0

1. Comprobar que la unidad sigue `aprobado` en `develop` sin cambios desde `cff21c8` y que su dependencia `campos-documentados` está `conciliado` (D-01). Si la unidad cambió, recolocar los rangos de línea que citan los briefs.
2. Comprobar que los IDs de grupo de la sección "Tests" de cada brief siguen libres en `docs/tests/` y en `tests/` (incluida `docs/tests/retired.md`): `UT-BE-05`, `OL-37`, `UT-FLD-08`, `UT-GRP-11`, `UT-MD-08`, `OL-38`, `UT-CW-14`, `UT-MCP-14`, `DOC-20`. Si otro plan tomó alguno, asignar el siguiente libre en el brief y en `TRAZABILIDAD.md`.
3. Escribir en `docs/tests/` las definiciones `[pendiente]` de los grupos nuevos, desde la sección "Tests" de cada brief: `UT-BE-05` en `state-backends.md`; `OL-37` en `outlook-data.md`; `UT-FLD-08` y `UT-GRP-11` en `output-shape.md`; `UT-MD-08` en `plugins.md`; `OL-38` en `outlook-runtime.md`; `UT-CW-14` en `content-wiring.md`; `UT-MCP-14` en `mcp-server.md`; `DOC-20` en `docs-packaging.md`.
4. Partir por prefijo cada archivo de `docs/tests/` que pase de 300 líneas con los grupos nuevos (previsiblemente `output-shape.md`, `plugins.md`, `outlook-data.md`, `outlook-runtime.md` o `docs-packaging.md`) y actualizar la tabla de prefijos de `TEST-CATALOG.md`.
5. Añadir a `docs/tests/acceptance-matrix.md` las filas de `AC-82`, `AC-83` y `AC-84` con sus grupos.
6. Marcar `[por actualizar]` los casos existentes cuyo esperado cambia: `UT-FLD-03.02`, `UT-FLD-03.04`, `UT-FLD-04.04`, `UT-FLD-04.05`, `UT-GRP-03.01`, `DOC-10.01`, `DOC-10.05`, `DOC-10.06`, `DOC-10.08`, `DOC-11.01`, `DOC-11.02`, `DOC-11.03`, `TC-01` y `TC-02` (goldens de `show`), `UT-SR-11.01` (`MESSAGE_KEYS` / `SHOW_KEYS`) y `OL-20.01` (`_SHOW_FIELDS`).
7. Tomar la línea base de la suite en `develop` con el intérprete del venv y anotar fallos y saltos conocidos en `REGISTRO.md` y en los briefs de M01 y M02.
8. Actualizar `feature/agrupar-por-conversacion` al tip de `develop` (la rama local existe en `0f6c50a` sin nada delante de `develop`) y crear `feature/agrupar-por-conversacion-lote-1` desde ella.

### Fase 3

1. Ejecutar la lectura de solo lectura en un `Envelope Index` real de macOS (criterio sin ID de la unidad, D-08) para comprobar que los mensajes recibidos y enviados de un mismo hilo comparten `messages.conversation_id` y qué valores centinela marcan un mensaje sin conversación. Si el resultado difiere de la unidad, detener el cierre y solicitar al dueño una desviación aprobada antes de seguir.
2. Ejecutar los grupos SMOKE en cada equipo con un cliente de correo real disponible; donde no lo haya, anotar en `REGISTRO.md` que se saltan y por qué (D-09).
3. Aplicar a la unidad las transiciones propuestas: filas de conciliación (`RC-01` a `RC-21`) a `implementado`; documentos consumidores a `actualizado` (`docs/config.example.toml`, `docs/recipes/` y `docs/security/threat-model.md` siguen `sin cambio`; revisar `docs/tests/content.md` según D-10 y anotar las actualizaciones de `docs/tests/content-wiring.md`, `docs/tests/outlook-runtime.md` y `docs/tests/end-to-end.md`); desviaciones aprobadas, si las hay; unidad a `implementado`.
4. Conciliación según `docs/changes/PROTOCOLO.md`, como último commit de la rama de la unidad, con la búsqueda de textos obsoletos de `CL-06` en el PRD y en los documentos consumidores, y verificación con `-k doc_14` y `-k doc_15`.
5. Merge a `develop` por orden del dueño.

## Lotes e integración

**Tabla: Lotes de integración**

| Lote | Milestones | Rama de integración | Corridas de CI previstas |
|---|---|---|---|
| 1 | M01, M02, M03 | `feature/agrupar-por-conversacion-lote-1` | 1 al cerrar el lote (abre el PR): corrida 46232087791, matriz verde 15/15 |
| 2 | M04, M05 | `feature/agrupar-por-conversacion-lote-2` | 1 al cerrar el lote (corrida 46234568664), 1 tras la conciliación (corrida 46235138753) y 1 de margen para correcciones; las tres verdes |

**Tabla: Presupuesto de integración**

| Escenario | PRs | Corridas de matriz | Jobs (15 por corrida: 12 de suite + 3 de instaladores) |
|---|---|---|---|
| Este plan | 1 | 4 en el PR + 1 por el push a `develop` del merge | 75 |
| Un PR por milestone | 6 (5 milestones + conciliación) | 6 en PR + 6 por push a `develop` | 180 |

- **Milestone → lote.** Con el gate local verde, el orquestador integra la rama del milestone en la del lote con `--no-ff`. Sin PR por milestone y sin esperar CI. Un milestone no cierra con la suite local roja, con deuda de documentación o sin su evidencia.
- **Lote → unidad.** Al cerrar el lote, su rama se integra en `feature/agrupar-por-conversacion` con `--no-ff`. El lote 2 se abre, desde el tip de `feature/agrupar-por-conversacion`, cuando el lote 1 está integrado y la matriz del PR está verde.
- **PR único.** De `feature/agrupar-por-conversacion` a `develop`, abierto al cerrar el lote 1 y actualizado al cerrar el lote 2. Las correcciones se empujan al mismo PR. Solo se integra con la matriz completa verde.
- **CI.** `.github/workflows/tests.yml` ya corre solo en PR a `develop` y en push a `develop`, con cancelación de corridas (`cancel-in-progress`) y tiempos límite de 20 y 15 minutos: no cambia (D-03). Los push a ramas de milestone o de lote no disparan la matriz.
- **Versión.** `src/mailquery/__init__.py` no cambia (D-02).
- **Restricciones.** Sin tags, sin release y sin merge a `main` salvo orden del dueño.

## Gates

- **Milestone:** suite local sin fallos nuevos frente a la línea base; grupos del milestone verdes solos; evidencia escrita; semáforos, tabla de conciliación y documentos consumidores de la unidad actualizados y coincidentes.
- **Lote:** matriz completa verde en el PR; diff acumulado dentro de los alcances de escritura; integración `--no-ff`; URL de la corrida en `REGISTRO.md`.
- **Fase:** todos los AC con evidencia; comprobación de `Envelope Index` real de macOS realizada y conforme (o desviación aprobada); documentación sin los textos obsoletos que lista `CL-06` de la unidad; `-k test_tc_03` verde; SMOKE verdes o saltadas con motivo; tabla de conciliación de la unidad actualizada.
