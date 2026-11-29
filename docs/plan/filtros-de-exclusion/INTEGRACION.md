# Fases, lotes y gates — filtros-de-exclusion

Solo lo escribe el orquestador. La leyenda de los semáforos es la de `MASTER-PLAN.md`.

## Fases del plan

**Tabla: Fases del plan**

| Fase | Contenido | Estado |
|---|---|---|
| 0 Preparación | Tareas de "Fase 0" (bloqueada por D-01: las 5 dependencias declaradas siguen `aprobado` y no están `conciliado` en `develop`) | 🔴 |
| 1 Implementación | Oleadas 1 y 2 (M01 a M04) | ⚪ |
| 2 Integración | Cierre del lote 1, PR único y matriz verde | ⚪ |
| 3 Cierre | Tareas de "Fase 3" | ⚪ |

### Fase 0

1. Comprobar que la unidad sigue `aprobado` en `develop` sin cambios desde `cff21c8` y que sus cinco dependencias declaradas (`show-varios-uid`, `cuerpo-sin-citas`, `salida-compacta`, `tope-de-bytes`, `agrupar-por-conversacion`) están `conciliado` en `develop` (D-01). Mientras alguna no lo esté, esta fase permanece 🔴. Si la unidad o los puntos de entrada cambiaron tras integrar las dependencias, recolocar los rangos de línea que citan los briefs.
2. Comprobar que los IDs de grupo de la sección "Tests" de cada brief (`UT-SR-18`, `UT-CLI-16`, `OL-37`, `UT-MD-08`, `UT-MCP-14`, `DOC-20`) siguen libres en `docs/tests/` y en `tests/` (incluida `docs/tests/retired.md`); si alguna unidad previa tomó alguno, asignar el siguiente libre en el brief, en `TRAZABILIDAD.md` y en este paso.
3. Escribir en `docs/tests/` las definiciones `[pendiente]` de los grupos nuevos, desde la sección "Tests" de cada brief: `UT-SR-18` en `search.md`; `UT-CLI-16` en `cli-config.md`; `OL-37` en `outlook-data.md`; `UT-MD-08` en `plugins.md`; `UT-MCP-14` en `mcp-server.md`; `DOC-20` en `docs-packaging.md`.
4. Partir por prefijo cada archivo de `docs/tests/` que pase de 300 líneas con los grupos nuevos (previsiblemente `plugins.md` o `docs-packaging.md`) y actualizar la tabla de prefijos de `TEST-CATALOG.md`.
5. Añadir a `docs/tests/acceptance-matrix.md` las filas de AC-117 a AC-122 con sus grupos.
6. Marcar `[por actualizar]` en `docs/tests/attachments-command.md` el caso `UT-ATC-09.04` (ayuda de `search`, D-05) si el epílogo de `search --help` cambia la frase `"Repeating a flag is AND"`.
7. Tomar la línea base de la suite en `develop` con el intérprete del venv y anotar fallos y saltos conocidos en `REGISTRO.md` y en el brief de M01.
8. Crear `feature/filtros-de-exclusion` desde `develop` y `feature/filtros-de-exclusion-lote-1` desde ella.

### Fase 3

1. Aplicar a la unidad las transiciones propuestas: filas de conciliación a `implementado`; documentos consumidores a `actualizado` (`docs/config.example.toml`, `docs/recipes/` y `docs/security/threat-model.md` siguen `sin cambio`; comprobar si conviene listar también `docs/tests/cli-config.md`, `docs/tests/plugins.md` y `docs/tests/attachments-command.md` si se modificaron en la fase 0); desviaciones aprobadas, si las hay; unidad a `implementado`.
2. Ejecutar los grupos SMOKE en cada equipo con un cliente de correo real disponible; donde no lo haya, anotar en `REGISTRO.md` que se saltan y por qué (D-07).
3. Conciliación según `docs/changes/PROTOCOLO.md`, como último commit de la rama de la unidad, con la búsqueda normalizando espacios (p. ej. regex `Repetir\s+un\s+flag\s+también\s+es\s+AND` y `repeatable\s+flags\s+are\s+AND`, porque en `skills/mailquery/SKILL.md` el texto se parte en dos líneas) de los textos obsoletos de CL-06 en el PRD y en los documentos consumidores.
4. Merge a `develop` por orden del dueño.

## Lotes e integración

**Tabla: Lotes de integración**

| Lote | Milestones | Rama de integración | Corridas de CI previstas |
|---|---|---|---|
| 1 | M01, M02, M03, M04 | `feature/filtros-de-exclusion-lote-1` | 1 al cerrar el lote (abre el PR), 1 tras el commit de conciliación, 1 de margen para correcciones |

**Tabla: Presupuesto de integración**

| Escenario | PRs | Corridas de matriz | Jobs (15 por corrida: 12 de suite + 3 de instaladores) |
|---|---|---|---|
| Este plan | 1 | 3 en el PR + 1 por el push a `develop` del merge | 60 |
| Un PR por milestone | 5 (4 milestones + conciliación) | 5 en PR + 5 por push a `develop` | 150 |

- **Milestone → lote.** Con el gate local verde, el orquestador integra la rama del milestone en la del lote con `--no-ff`. Sin PR por milestone y sin esperar CI. Un milestone no cierra con la suite local roja, con deuda de documentación o sin su evidencia.
- **Lote → unidad.** Al cerrar el lote 1, su rama se integra en `feature/filtros-de-exclusion` con `--no-ff`.
- **PR único.** De `feature/filtros-de-exclusion` a `develop`, abierto al cerrar el lote 1. Las correcciones y el commit de conciliación se empujan al mismo PR. Solo se integra con la matriz completa verde.
- **CI.** `.github/workflows/tests.yml` ya corre solo en PR a `develop` y en push a `develop`, con cancelación de corridas (`cancel-in-progress: true`) y tiempos límite de 20 y 15 minutos: no cambia (D-03). Los push a ramas de milestone o de lote no disparan la matriz.
- **Versión.** `src/mailquery/__init__.py` no cambia (D-02).
- **Restricciones.** Sin tags, sin release y sin merge a `main` salvo orden del dueño.

## Gates

- **Milestone:** suite local sin fallos nuevos frente a la línea base; grupos del milestone verdes solos; evidencia escrita; semáforos, tabla de conciliación y documentos consumidores de la unidad actualizados y coincidentes.
- **Lote:** matriz completa verde en el PR; diff acumulado dentro de los alcances de escritura; integración `--no-ff`; URL de la corrida en `REGISTRO.md`.
- **Fase:** todos los AC (AC-117 a AC-122) con evidencia; documentación sin los textos obsoletos que lista CL-06 de la unidad; `-k test_tc_03`, `-k doc_14` y `-k doc_15` verdes; SMOKE verdes o saltadas con motivo; tabla de conciliación de la unidad actualizada.
