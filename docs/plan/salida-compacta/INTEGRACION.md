# Fases, lotes y gates — salida-compacta

Solo lo escribe el orquestador. La leyenda de los semáforos es la de `MASTER-PLAN.md`.

## Fases del plan

**Tabla: Fases del plan**

| Fase | Contenido | Estado |
|---|---|---|
| 0 Preparación | Conciliación previa de `show-varios-uid` (D-01), IDs, catálogos y línea base | 🟢 |
| 1 Implementación | Oleadas 1 y 2 (M01 a M04) | 🟢 |
| 2 Integración | Cierre del lote 1, PR único y matriz verde | 🟢 |
| 3 Cierre | Conciliación en el PRD 2.14, IDs renumerados, `KNOWN-DEFECTS` y SMOKE | 🟢 |

### Fase 0

1. Comprobar que `show-varios-uid` está `conciliado` en `develop` (D-01), que `docs/changes/salida-compacta.md` sigue `aprobado` sin cambios desde `cff21c8` y, si cambió o `develop` movió líneas, recolocar los rangos de línea que citan los briefs. Al cumplirse, pasar la fase 0 de 🔴 a 🟡. **Cumplido (2026-11-29):** `show-varios-uid` está `conciliado` en `develop` `c96132a` y la unidad no cambió desde `cff21c8`; los puntos de entrada de código de los briefs se recolocaron a `c96132a`.
2. Comprobar que los IDs de grupo de la sección "Tests" de cada brief siguen libres en `docs/tests/` y en `tests/` (incluida `docs/tests/retired.md`); si otro plan tomó alguno, asignar el siguiente libre en el brief y en `TRAZABILIDAD.md`.
3. Escribir en `docs/tests/` las definiciones `[pendiente]` de los grupos nuevos: `UT-FLD-11` en `output-shape.md`; `UT-GRP-12` en el nuevo `groups.md`; `OL-42` en `outlook-runtime.md`; `UT-MD-12` en `plugin-runtime.md`; `UT-OUT-04` en `log-output.md`; `UT-CLI-19` en `cli-config.md`; `UT-MCP-17` en `mcp-server.md`; `DOC-23` en `docs-packaging.md` (D-08, D-10).
4. Partir por prefijo cada archivo de `docs/tests/` que pase de 300 líneas con los grupos nuevos y actualizar la tabla de prefijos de `TEST-CATALOG.md`. **Cumplido (2026-11-29, D-09):** `UT-GRP` pasa a `groups.md`, `UT-OL-ATT` a `outlook-attachments.md` y `DOC-14`/`DOC-15` a `docs-structure.md`.
5. Añadir a "Documentos consumidores" de la unidad, como `pendiente`, cada archivo nuevo de la tarea 4 si se parte alguno. **Cumplido:** `docs/tests/groups.md`, `docs/tests/outlook-attachments.md` y `docs/tests/docs-structure.md`.
6. Añadir a `docs/tests/acceptance-matrix.md` las filas de `AC-106` a `AC-109` con sus grupos, y actualizar `AC-71`, `AC-72`, `AC-73` y `AC-75` según la unidad.
7. Marcar `[por actualizar]` los casos existentes cuyo esperado cambia al pasar `mailbox` de objeto a cadena y al activar `--compact` en MCP (como mínimo los casos de `UT-FLD-*`, `UT-GRP-*`, `UT-SR-*`, `UT-CW-*`, `OL-*`, `UT-MD-*`, `UT-MCP-03`, `UT-MCP-04`, `UT-MCP-05`, `UT-MCP-06`, `TC-01`, `TC-02`, `DOC-01` y `DOC-04` que leen `mailbox["account"]` o asumen JSON indentado en MCP). Verificar también `docs/tests/doctor.md` y `docs/tests/outlook-data.md`: si ningún caso suyo cambia, anotarlos para pasar a `sin cambio` en la unidad.
8. Tomar la línea base de la suite en `develop` con el intérprete del venv y anotar fallos y saltos conocidos en `REGISTRO.md` y en los briefs de la oleada 1 (M01 y M02).
9. Crear `feature/salida-compacta` desde `develop` y `feature/salida-compacta-lote-1` desde ella.

### Fase 3

1. Aplicar a la unidad las transiciones propuestas: filas de conciliación (`RC-01` a `RC-27`) a `implementado`; documentos consumidores a `actualizado` (o `sin cambio` en `docs/tests/doctor.md` y `docs/tests/outlook-data.md` si la revisión de fase 0 confirmó que ningún caso suyo cambió; `docs/config.example.toml`, `docs/recipes/`, `docs/security/threat-model.md`, `docs/tests/content.md` y `docs/tests/smoke.md` siguen `sin cambio`); desviaciones aprobadas, si las hay; unidad a `implementado`.
2. Ejecutar los grupos `SMOKE` en cada equipo con un cliente de correo real disponible; donde no lo haya, anotar en `REGISTRO.md` que se saltan y por qué (D-06).
3. Comprobar el orden de IDs con el resto de unidades abiertas en `develop`; si alguna unidad abierta tiene IDs anteriores, aplicar el intercambio de `docs/changes/PROTOCOLO.md` antes de conciliar.
4. Conciliación según `docs/changes/PROTOCOLO.md`, como último commit de la rama de la unidad, incluyendo el cierre de `BUG-04` y la actualización de `OBS-02` (hallazgos #1 y #4) en `docs/KNOWN-DEFECTS.md` (`CL-07`), y la búsqueda de textos obsoletos de `CL-06`. **Cumplido (2026-11-29):** `develop` `a68ebd8` integrado, IDs renumerados (D-08, D-11) y conciliación aplicada sobre el PRD 2.14: `RF-92`, `RF-93` y `AC-106`…`AC-109`, fila 2.14 de `HISTORIAL.md`, `RC-01`…`RC-27`, `BUG-04` cerrado y `OBS-02` actualizado. El ancla de `tope-de-bytes` que quedó obsoleta se corrigió como desviación aprobada (D-12, H-06).
5. Merge a `develop` por orden del dueño.

## Lotes e integración

**Tabla: Lotes de integración**

| Lote | Milestones | Rama de integración | Corridas de CI previstas |
|---|---|---|---|
| 1 | M01, M02, M03, M04 | `feature/salida-compacta-lote-1` | 1 al cerrar el lote (abre el PR), 1 tras el commit de conciliación, 1 de margen para correcciones |

**Tabla: Presupuesto de integración**

| Escenario | PRs | Corridas de matriz | Jobs (15 por corrida: 12 de suite + 3 de instaladores) |
|---|---|---|---|
| Este plan | 1 | 3 en el PR + 1 por el push a `develop` del merge | 60 |
| Un PR por milestone | 5 (4 milestones + conciliación) | 5 en PR + 5 por push a `develop` | 150 |

- **Milestone → lote.** Con el gate local verde, el orquestador integra la rama del milestone en la del lote con `--no-ff`. Sin PR por milestone y sin esperar CI. Un milestone no cierra con la suite local roja, con deuda de documentación o sin su evidencia; la única deuda admitida es la de README, skill y `docs/INTERFACES.md` que dejan M01, M02 y M03, que es de M04 y se cierra con el lote 1 (D-05).
- **Lote → unidad.** Al cerrar el lote 1, su rama se integra en `feature/salida-compacta` con `--no-ff`.
- **PR único.** De `feature/salida-compacta` a `develop`, abierto al cerrar el lote 1. Las correcciones se empujan al mismo PR. Solo se integra con la matriz completa verde.
- **CI.** `.github/workflows/tests.yml` ya corre solo en PR a `develop` y en push a `develop`, con `cancel-in-progress: true` y límites de 20 y 15 minutos: no cambia (D-03).
- **Versión.** `src/mailquery/__init__.py` no cambia (D-02).
- **Restricciones.** Sin tags, sin release y sin merge a `main` salvo orden del dueño.

## Gates

- **Milestone:** suite local sin fallos nuevos frente a la línea base; grupos del milestone verdes solos; evidencia escrita; semáforos, tabla de conciliación y documentos consumidores de la unidad actualizados y coincidentes, salvo la deuda de M04 que admite D-05.
- **Lote:** matriz completa verde en el PR; diff acumulado dentro de los alcances de escritura; integración `--no-ff`; URL de la corrida en `REGISTRO.md`.
- **Fase:** todos los AC (`AC-106`…`AC-109`, `AC-71`, `AC-72`, `AC-73`, `AC-75`) con evidencia; documentación sin los textos obsoletos de `CL-06`; `-k test_tc_03` verde; `BUG-04` cerrado y `OBS-02` actualizado en `docs/KNOWN-DEFECTS.md`; `SMOKE` verdes o saltadas con motivo; tabla de conciliación actualizada.
