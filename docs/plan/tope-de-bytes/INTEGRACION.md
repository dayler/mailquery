# Fases, lotes y gates — tope-de-bytes

Solo lo escribe el orquestador. La leyenda de los semáforos es la de `MASTER-PLAN.md`.

## Fases del plan

**Tabla: Fases del plan**

| Fase | Contenido | Estado |
|---|---|---|
| 0 Preparación | Tareas de "Fase 0" (D-01 resuelta: `show-varios-uid` y `salida-compacta` están `conciliado` en `develop` `e2b87e5`) | 🟢 |
| 1 Implementación | Oleadas 1 y 2 (M01 a M04) | 🟢 |
| 2 Integración | Cierre del lote 1, PR único y matriz verde | 🟢 |
| 3 Cierre | Tareas de "Fase 3" | 🟢 |

### Fase 0

1. ✅ Unidad `aprobado` en `develop` `e2b87e5`; sus dos dependencias están `conciliado` (2026-11-29), así que D-01 deja de aplicar. El único cambio de la unidad desde `cff21c8` es el ancla de RC-11 (`docs/changes/tope-de-bytes.md:226`, desviación equivalente aprobada); sus rangos de línea no cambian. Los rangos de línea de los puntos de entrada de los briefs sí se movieron con las dependencias: recolocados sobre `e2b87e5` en M01–M04.
2. ✅ Los siete IDs provisionales (`UT-SR-18`, `UT-SR-19`, `UT-GRP-11`, `UT-CLI-16`, `OL-37`, `UT-MCP-14`, `DOC-20`) ya estaban tomados por las unidades conciliadas (`R-02` materializado). Reasignados al siguiente libre de cada prefijo (D-11): `UT-SR-21`, `UT-SR-22`, `UT-GRP-13`, `UT-CLI-20`, `OL-43`, `UT-MCP-18`, `DOC-24`; verificado que no aparecen en `docs/tests/`, `tests/` ni `retired.md`.
3. ✅ Definiciones `[pendiente]` escritas: `UT-SR-21` y `UT-SR-22` en `docs/tests/search.md`; `UT-GRP-13` en `docs/tests/groups.md` (el prefijo `UT-GRP` vive en `groups.md`, no en `output-shape.md`; corrección D-12); `UT-CLI-20` en `docs/tests/cli-config.md`; `OL-43` en `docs/tests/outlook-data.md`; `UT-MCP-18` en `docs/tests/mcp-server.md`; `DOC-24` en `docs/tests/docs-packaging.md`.
4. ✅ Ningún archivo de `docs/tests/` pasa de 300 líneas con los grupos nuevos: el mayor es `docs/tests/outlook-data.md` con 282; no hace falta partir ni tocar la tabla de prefijos de `TEST-CATALOG.md`.
5. ✅ Filas AC-110 a AC-116 añadidas a `docs/tests/acceptance-matrix.md` y fila de AC-52 actualizada con `--max-bytes`.
6. ✅ `UT-GRP-05.04` marcado `[por actualizar]` en `docs/tests/groups.md` (donde vive el caso, no en `output-shape.md`; corrección D-12).
7. ✅ Línea base en `develop` `e2b87e5`: **1922 tests, `OK (skipped=8)`**, 181,8 s, sin fallos (log `/tmp/mailquery-logs/tope-de-bytes/fase0/suite-baseline.log`); anotada en `REGISTRO.md` y en el brief de M01.
8. ✅ `feature/tope-de-bytes` creada desde `develop` `e2b87e5` y `feature/tope-de-bytes-lote-1` desde ella; worktrees en `/tmp/mailquery-wt/tope-de-bytes-*`.

### Fase 3

1. Aplicar a la unidad las transiciones propuestas: filas de conciliación a `implementado`; documentos consumidores a `actualizado` (añadiendo `docs/tests/outlook-data.md` por `OL-43` y `docs/tests/groups.md` por `UT-GRP-13`, `docs/INTERFACES.md` por DV-01, y dejando `docs/config.example.toml`, `docs/recipes/`, `docs/security/threat-model.md`, `docs/tests/TEST-CATALOG.md` y `docs/tests/output-shape.md` `sin cambio`); desviaciones aprobadas, si las hay; unidad a `implementado`.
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

- **Estado del lote 1.** Abierto el 2026-11-29 sobre `feature/tope-de-bytes`: M01 integrado con `--no-ff` (`52d06e4`), oleada 2 (M02, M03 y M04) integrada con `--no-ff` (`873e39c`, `508f621`, `ddcfab3`), gate del lote verde (1957 tests, `OK (skipped=8)`) y lote integrado en la rama de la unidad con `--no-ff` (`3eced97`). PR #26 abierto contra `develop` con la matriz completa verde (corrida [46286473335](https://github.com/dayler/mailquery/actions/runs/46286473335), 15 jobs).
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
