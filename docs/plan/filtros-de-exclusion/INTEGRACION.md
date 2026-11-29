# Fases, lotes y gates — filtros-de-exclusion

Solo lo escribe el orquestador. La leyenda de los semáforos es la de `MASTER-PLAN.md`.

## Fases del plan

**Tabla: Fases del plan**

| Fase | Contenido | Estado |
|---|---|---|
| 0 Preparación | Tareas de "Fase 0": dependencias conciliadas en `develop` (D-01 resuelta), IDs de grupo reasignados (D-10), catálogo y matriz preparados, línea base tomada y ramas creadas | 🟢 |
| 1 Implementación | Oleadas 1 y 2 (M01 a M04) | 🟢 |
| 2 Integración | Cierre del lote 1, PR único y matriz verde | 🟢 |
| 3 Cierre | Tareas de "Fase 3" | 🟡 |

### Fase 0

1. Comprobar que la unidad sigue `aprobado` en `develop` sin cambios desde `cff21c8` y que sus cinco dependencias declaradas (`show-varios-uid`, `cuerpo-sin-citas`, `salida-compacta`, `tope-de-bytes`, `agrupar-por-conversacion`) están `conciliado` en `develop` (D-01). **Hecho el 2026-11-29:** las cinco están `conciliado (2026-11-29)` en `develop` (`2c68a4c`) y la unidad no cambió desde `cff21c8` (D-01 resuelta). Si la unidad o los puntos de entrada cambiaron tras integrar las dependencias, recolocar los rangos de línea que citan los briefs: los subagentes localizan por nombre.
2. Comprobar que los IDs de grupo de la sección "Tests" de cada brief siguen libres en `docs/tests/` y en `tests/` (incluida `docs/tests/retired.md`). **Hecho el 2026-11-29:** los seis provisionales estaban ocupados (`UT-SR-18` y `UT-CLI-16` por `show-varios-uid`; `OL-37`, `UT-MD-08`, `UT-MCP-14` y `DOC-20` por `agrupar-por-conversacion`). Se asignaron los siguientes libres (D-10): `UT-SR-23`, `UT-CLI-21`, `OL-44`, `UT-MD-13`, `UT-MCP-19` y `DOC-25`; briefs y `TRAZABILIDAD.md` usan esos IDs.
3. Escribir en `docs/tests/` las definiciones `[pendiente]` de los grupos nuevos, desde la sección "Tests" de cada brief: `UT-SR-23` en `search.md`; `UT-CLI-21` en `cli-config.md`; `OL-44` en `outlook-data.md`; `UT-MD-13` en `plugin-runtime.md` (los grupos `UT-MD` pasaron de `plugins.md` a `plugin-runtime.md` al trocear `salida-compacta`, D-11); `UT-MCP-19` en `mcp-server.md`; `DOC-25` en `docs-packaging.md`. **Hecho el 2026-11-29.**
4. Partir por prefijo cada archivo de `docs/tests/` que pase de 300 líneas con los grupos nuevos. **Comprobado:** el mayor queda en 294 líneas (`outlook-data.md` y `docs-packaging.md`); no hizo falta partir ninguno.
5. Añadir a `docs/tests/acceptance-matrix.md` las filas de AC-117 a AC-122 con sus grupos. **Hecho el 2026-11-29.**
6. Marcar `[por actualizar]` en `docs/tests/attachments-command.md` el caso `UT-ATC-09.04` (ayuda de `search`, D-05) si el epílogo de `search --help` cambia la frase `"Repeating a flag is AND"`. **Hecho:** el epílogo cambia, el caso queda marcado.
7. Tomar la línea base de la suite en `develop` con el intérprete del venv y anotar fallos y saltos conocidos en `REGISTRO.md` y en el brief de M01. **Hecho:** 1960 tests, `OK (skipped=8)`, 0 fallos (D-12).
8. Crear `feature/filtros-de-exclusion` desde `develop` y `feature/filtros-de-exclusion-lote-1` desde ella. **Hecho el 2026-11-29.**

### Fase 3

1. Aplicar a la unidad las transiciones propuestas: filas de conciliación a `implementado`; documentos consumidores a `actualizado` (`docs/config.example.toml`, `docs/recipes/` y `docs/security/threat-model.md` siguen `sin cambio`; comprobar si conviene listar también `docs/tests/cli-config.md`, `docs/tests/plugins.md` y `docs/tests/attachments-command.md` si se modificaron en la fase 0); desviaciones aprobadas, si las hay; unidad a `implementado`. **Hecho el 2026-11-29:** filas a `conciliado`, consumidores a `actualizado` (se añaden `cli-config.md` y `plugin-runtime.md`, D-16), DV-01 y DV-02 aprobadas por el lead y unidad a `conciliado`.
2. Ejecutar los grupos SMOKE en cada equipo con un cliente de correo real disponible; donde no lo haya, anotar en `REGISTRO.md` que se saltan y por qué (D-07). **Hecho:** los grupos SMOKE de Apple Mail se ejecutaron dentro de la suite completa de la rama (verde); los de Outlook y PowerShell se saltan en macOS por falta de cliente y shell, como en la línea base.
3. Conciliación según `docs/changes/PROTOCOLO.md`, como último commit de la rama de la unidad, con la búsqueda normalizando espacios (p. ej. regex `Repetir\s+un\s+flag\s+también\s+es\s+AND` y `repeatable\s+flags\s+are\s+AND`, porque en `skills/mailquery/SKILL.md` el texto se parte en dos líneas) de los textos obsoletos de CL-06 en el PRD y en los documentos consumidores. **Hecho el 2026-11-29:** RC-01…RC-13 aplicadas, PRD 2.16, `doc_14` y `doc_15` verdes, CL-06 sin resultados en el PRD ni en los consumidores.
4. Merge a `develop` por orden del dueño. **Pendiente:** `--merge off`; lo hace el lead tras su revisión.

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

- **Lote 1 abierto el 2026-11-29** con M01 integrado (`e5e4962`); cerrado el 2026-11-29 con M01–M04 integrados (`e5e4962` M01, `c65ff20` M03, `4932ef0` M02, `6a69c1c` M04) y se integra en la rama de la unidad con `--no-ff`.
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
