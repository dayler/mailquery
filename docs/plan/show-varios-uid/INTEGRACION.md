# Fases, lotes y gates — show-varios-uid

Solo lo escribe el orquestador. La leyenda de los semáforos es la de `MASTER-PLAN.md`.

## Fases del plan

**Tabla: Fases del plan**

| Fase | Contenido | Estado |
|---|---|---|
| 0 Preparación | Tareas de "Fase 0" | 🟢 |
| 1 Implementación | Oleadas 1 a 5 (M01 a M07) | 🟢 |
| 2 Integración | Cierre de los lotes 1 y 2, PR único y matriz verde | 🟢 |
| 3 Cierre | Tareas de "Fase 3" | 🟢 |

### Fase 0

1. Comprobar que la unidad sigue `aprobado` en `develop` sin cambios desde `6273c1a` y que su dependencia `campos-documentados` está `conciliado` (D-01). Si la unidad cambió, recolocar los rangos de línea que citan los briefs.
2. Comprobar que los IDs de grupo de la sección "Tests" de cada brief siguen libres en `docs/tests/` y en `tests/` (incluida `docs/tests/retired.md`); si otro plan tomó alguno, asignar el siguiente libre en el brief y en `TRAZABILIDAD.md`.
3. Escribir en `docs/tests/` las definiciones `[pendiente]` de los grupos nuevos, desde la sección "Tests" de cada brief: UT-SR-18 en `search.md`; OL-39 y OL-40 en `outlook-runtime.md`; UT-MD-09 y UT-MD-10 en `plugins.md`; UT-SNI-02 en `log-output.md`; UT-FLD-09 en `output-shape.md`; UT-CLI-16 en `cli-config.md`; UT-MCP-15 en `mcp-server.md`; DOC-21 en `docs-packaging.md`.
4. Partir por prefijo cada archivo de `docs/tests/` que pase de 300 líneas con los grupos nuevos (previsiblemente `plugins.md`) y actualizar la tabla de prefijos de `TEST-CATALOG.md`.
5. Añadir a "Documentos consumidores" de la unidad, como `pendiente`, cada archivo de `docs/tests/` que recibe grupos o casos y no está en la lista: `docs/tests/cli-config.md`, `docs/tests/TEST-CATALOG.md` si cambia su tabla de prefijos y el archivo nuevo de la tarea 4, si lo hay.
6. Añadir a `docs/tests/acceptance-matrix.md` las filas de AC-85 a AC-92 con sus grupos, y actualizar las de AC-35, AC-48, AC-68, AC-72 y AC-73 según la unidad.
7. Marcar `[por actualizar]` los casos existentes cuyo esperado cambia. Como mínimo: UT-SR-11.08; UT-CW-06.01 y UT-CW-08.04; UT-FLD-04; UT-FLD-07 (AC-35); UT-SNI-01.01 y .02; OL-36.01; UT-MD-07.02; UT-MCP-04 y UT-MCP-06.03 en sus casos de `show`; TC-01 y TC-02 en sus goldens de `show` y de los warnings de mensaje; TC-03.01; los casos de UT-ATC que nombran `show.attachments` o `message.attachments`; DOC-01.05 y DOC-04.01. Además, los que aparezcan al buscar en `docs/tests/` `show`, `message.`, `"message"`, `W_BODY_TRUNCATED`, `for uid`, `of uid`, `S/MIME`, `W_HTML_NO_TEXT`, `W_ATTACHMENTS_UNAVAILABLE`, `W_EMLX_`, `W_BODY_NOT_LOCAL` y `W_BODY_UNREADABLE`.
8. Tomar la línea base de la suite en `develop` con el intérprete del venv y anotar fallos y saltos conocidos en `REGISTRO.md` y en el brief de M01.
9. Crear `feature/show-varios-uid` desde `develop` y `feature/show-varios-uid-lote-1` desde ella.

### Fase 3

1. Aplicar a la unidad las transiciones propuestas: filas de conciliación a `implementado`; documentos consumidores a `actualizado` (`docs/config.example.toml` y `docs/security/threat-model.md` siguen `sin cambio`); desviaciones aprobadas, si las hay; unidad a `implementado`.
2. Ejecutar los grupos SMOKE en cada equipo con un cliente de correo real disponible; donde no lo haya, anotar en `REGISTRO.md` que se saltan y por qué (D-15).
3. Si alguna unidad abierta tiene IDs anteriores a los de esta (hoy, `agrupar-por-conversacion` con AC-82…AC-84), aplicar el intercambio de D-22: sustituir los AC de esta unidad en su archivo, en `tests/`, en `docs/tests/` y en este plan, en un commit de la rama de la unidad, y correr la suite completa.
4. Conciliación según `docs/changes/PROTOCOLO.md`, como último commit de la rama de la unidad, con la búsqueda de textos obsoletos de CL-06 en el PRD y en los documentos consumidores.
5. Merge a `develop` por orden del dueño.

## Lotes e integración

**Tabla: Lotes de integración**

| Lote | Milestones | Rama de integración | Corridas de CI previstas |
|---|---|---|---|
| 1 | M01, M02, M03 | `feature/show-varios-uid-lote-1` | 1 al cerrar el lote (abre el PR) |
| 2 | M04, M05, M06, M07 | `feature/show-varios-uid-lote-2` | 1 al cerrar el lote, 1 tras el commit de conciliación, 1 de margen para correcciones |

**Tabla: Presupuesto de integración**

| Escenario | PRs | Corridas de matriz | Jobs (15 por corrida: 12 de suite + 3 de instaladores) |
|---|---|---|---|
| Este plan | 1 | 4 en el PR + 1 por el push a `develop` del merge | 75 |
| Un PR por milestone | 8 (7 milestones + conciliación) | 8 en PR + 8 por push a `develop` | 240 |

- **Milestone → lote.** Con el gate local verde, el orquestador integra la rama del milestone en la del lote con `--no-ff`. Sin PR por milestone y sin esperar CI. Un milestone no cierra con la suite local roja, con deuda de documentación o sin su evidencia; la única deuda admitida es la de README, skill, `docs/INTERFACES.md` y recetas que dejan M02, M03 y M04, que es de M07 y se cierra con el lote 2 (D-21).
- **Lote → unidad.** Al cerrar el lote, su rama se integra en `feature/show-varios-uid` con `--no-ff`. El lote 2 se abre, desde el tip de `feature/show-varios-uid`, cuando el lote 1 está integrado y la matriz del PR está verde.
- **PR único.** De `feature/show-varios-uid` a `develop`, abierto al cerrar el lote 1 y actualizado al cerrar el lote 2. Las correcciones se empujan al mismo PR. Solo se integra con la matriz completa verde.
- **CI.** `.github/workflows/tests.yml` ya corre solo en PR a `develop` y en push a `develop`, con cancelación de corridas (`cancel-in-progress`) y tiempos límite de 20 y 15 minutos: no cambia (D-03). Los push a ramas de milestone o de lote no disparan la matriz.
- **Versión.** `src/mailquery/__init__.py` no cambia (D-02).
- **Restricciones.** Sin tags, sin release y sin merge a `main` salvo orden del dueño.

## Gates

- **Milestone:** suite local sin fallos nuevos frente a la línea base; grupos del milestone verdes solos; evidencia escrita; semáforos, tabla de conciliación y documentos consumidores de la unidad actualizados y coincidentes, salvo la deuda de M07 que admite D-21.
- **Lote:** matriz completa verde en el PR; diff acumulado dentro de los alcances de escritura; integración `--no-ff`; URL de la corrida en `REGISTRO.md`.
- **Fase:** todos los AC con evidencia; documentación sin los textos obsoletos que lista CL-06 de la unidad; `-k test_tc_03` verde; SMOKE verdes o saltadas con motivo; tabla de conciliación de la unidad actualizada.
