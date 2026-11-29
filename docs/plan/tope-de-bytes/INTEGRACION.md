# Fases, lotes y gates — tope-de-bytes

Solo lo escribe el orquestador. La leyenda de los semáforos es la de `MASTER-PLAN.md`.

## Fases del plan

**Tabla: Fases del plan**

| Fase | Contenido | Estado |
|---|---|---|
| 0 Preparación | Tareas de "Fase 0" (bloqueada por D-01: las 2 dependencias declaradas siguen `aprobado` y no están `conciliado` en `develop`) | 🔴 |
| 1 Implementación | Oleadas 1 y 2 (M01 a M04) | ⚪ |
| 2 Integración | Cierre del lote 1, PR único y matriz verde | ⚪ |
| 3 Cierre | Tareas de "Fase 3" | ⚪ |

### Fase 0

1. Comprobar que la unidad sigue `aprobado` en `develop` sin cambios desde `cff21c8` y que sus dos dependencias declaradas (`show-varios-uid` y `salida-compacta`) están `conciliado` en `develop` (D-01). Mientras alguna no lo esté, esta fase permanece 🔴. Si la unidad o los puntos de entrada cambiaron tras integrar las dependencias, recolocar los rangos de línea que citan los briefs.
2. Comprobar que los IDs de grupo de la sección "Tests" de cada brief (`UT-SR-18`, `UT-SR-19`, `UT-GRP-11`, `UT-CLI-16`, `OL-37`, `UT-MCP-14`, `DOC-20`) siguen libres en `docs/tests/` y en `tests/` (incluida `docs/tests/retired.md`); si alguna unidad previa tomó alguno, asignar el siguiente libre en el brief, en `TRAZABILIDAD.md` y en este paso.
3. Escribir en `docs/tests/` las definiciones `[pendiente]` de los grupos nuevos, desde la sección "Tests" de cada brief: `UT-SR-18` y `UT-SR-19` en `search.md`; `UT-GRP-11` en `output-shape.md`; `UT-CLI-16` en `cli-config.md`; `OL-37` en `outlook-data.md`; `UT-MCP-14` en `mcp-server.md`; `DOC-20` en `docs-packaging.md`.
4. Partir por prefijo cada archivo de `docs/tests/` que pase de 300 líneas con los grupos nuevos (previsiblemente `docs-packaging.md` o `output-shape.md`) y actualizar la tabla de prefijos de `TEST-CATALOG.md`.
5. Añadir a `docs/tests/acceptance-matrix.md` las filas de AC-110 a AC-116 con sus grupos y actualizar la fila de AC-52.
6. Marcar `[por actualizar]` en `docs/tests/output-shape.md` el caso `UT-GRP-05.04` (exclusiones de `--count`, que añade `--max-bytes`).
7. Tomar la línea base de la suite en `develop` con el intérprete del venv y anotar fallos y saltos conocidos en `REGISTRO.md` y en el brief de M01.
8. Crear `feature/tope-de-bytes` desde `develop` y `feature/tope-de-bytes-lote-1` desde ella.

### Fase 3

1. Aplicar a la unidad las transiciones propuestas: filas de conciliación a `implementado`; documentos consumidores a `actualizado` (añadiendo `- docs/tests/outlook-data.md: actualizado` por `OL-37`; `docs/INTERFACES.md`, `docs/config.example.toml`, `docs/recipes/` y `docs/security/threat-model.md` siguen `sin cambio`); desviaciones aprobadas, si las hay; unidad a `implementado`.
2. Ejecutar los grupos SMOKE en cada equipo con un cliente de correo real disponible; donde no lo haya, anotar en `REGISTRO.md` que se saltan y por qué (D-08).
3. Conciliación según `docs/changes/PROTOCOLO.md`, como último commit de la unidad antes del incremento de pre-release, con la búsqueda de textos obsoletos de CL-06 en el PRD y en los documentos consumidores (`--count cannot be combined with --fields, --group-by or --limit`; `it cannot be combined with --fields, --group-by or --limit`; `` con `--fields`, `--group-by` o `--limit` `` en AC-52).
4. Incrementar `__version__` en `src/mailquery/__init__.py` a `"3.0.0a5"` (D-02, regla de pre-release de `docs/changes/PROTOCOLO.md`: solo cambia `src/mailquery/__init__.py`, sin tocar el PRD ni los documentos consumidores) y verificar la suite (`-k pkg` y suite completa).
5. Merge a `develop` por orden del dueño.

## Lotes e integración

**Tabla: Lotes de integración**

| Lote | Milestones | Rama de integración | Corridas de CI previstas |
|---|---|---|---|
| 1 | M01, M02, M03, M04 | `feature/tope-de-bytes-lote-1` | 1 al cerrar el lote (abre el PR), 1 tras el commit de conciliación, 1 de margen para correcciones |

**Tabla: Presupuesto de integración**

| Escenario | PRs | Corridas de matriz | Jobs (15 por corrida: 12 de suite + 3 de instaladores) |
|---|---|---|---|
| Este plan | 1 | 3 en el PR + 1 por el push a `develop` del merge | 60 |
| Un PR por milestone | 5 (4 milestones + conciliación) | 5 en PR + 5 por push a `develop` | 150 |

- **Milestone → lote.** Con el gate local verde, el orquestador integra la rama del milestone en la del lote con `--no-ff`. Sin PR por milestone y sin esperar CI. Un milestone no cierra con la suite local roja, con deuda de documentación o sin su evidencia.
- **Lote → unidad.** Al cerrar el lote 1, su rama se integra en `feature/tope-de-bytes` con `--no-ff`.
- **PR único.** De `feature/tope-de-bytes` a `develop`, abierto al cerrar el lote 1. Las correcciones y el commit de conciliación se empujan al mismo PR. Solo se integra con la matriz completa verde.
- **CI.** `.github/workflows/tests.yml` ya corre solo en PR a `develop` y en push a `develop`, con cancelación de corridas (`cancel-in-progress: true`) y tiempos límite de 20 y 15 minutos: no cambia (D-03). Los push a ramas de milestone o de lote no disparan la matriz.
- **Versión.** `src/mailquery/__init__.py` sube a `3.0.0a5` como última tarea de la fase 3 (D-02; solo cambia `__version__`, según la regla de pre-release de `docs/changes/PROTOCOLO.md`).
- **Restricciones.** Sin tags, sin release y sin merge a `main` salvo orden del dueño.

## Gates

- **Milestone:** suite local sin fallos nuevos frente a la línea base; grupos del milestone verdes solos; evidencia escrita; semáforos, tabla de conciliación y documentos consumidores de la unidad actualizados y coincidentes.
- **Lote:** matriz completa verde en el PR; diff acumulado dentro de los alcances de escritura; integración `--no-ff`; URL de la corrida en `REGISTRO.md`.
- **Fase:** todos los AC (AC-110 a AC-116 y AC-52) con evidencia; documentación sin los textos obsoletos que lista CL-06 de la unidad; `-k test_tc_03`, `-k doc_14` y `-k doc_15` verdes; SMOKE verdes o saltadas con motivo; tabla de conciliación de la unidad actualizada.
