# Fases, lotes y gates — remitente-exchange

Solo lo escribe el orquestador. La leyenda de los semáforos es la de `MASTER-PLAN.md`.

## Fases del plan

**Tabla: Fases del plan**

| Fase | Contenido | Estado |
|---|---|---|
| 0 Preparación | Tareas de "Fase 0" | 🟢 |
| 1 Implementación | Oleadas 1 a 3 (M01 a M03) | 🟢 |
| 2 Integración | Cierre del lote 1, PR único y matriz verde | 🟢 |
| 3 Cierre | Tareas de "Fase 3" | 🟢 |

### Fase 0

1. Comprobar que la unidad `docs/changes/remitente-exchange.md` sigue `aprobado` en `develop` sin cambios desde `f10218a`. Si cambió, recolocar los rangos de línea que citan los briefs.
2. Comprobar que los casos nuevos `OL-01.05` (en `docs/tests/outlook-runtime.md`) y `OL-16.04` a `OL-16.11` (en `docs/tests/outlook-data.md`) siguen libres en `docs/tests/` y en `docs/tests/retired.md`.
3. Añadir en `docs/tests/outlook-runtime.md` el caso `[pendiente]` `OL-01.05`, marcar `[por actualizar]` `OL-01.04` (añade `Account.CurrentUser`) y `OL-30.01` (barrido ampliado con la regla 2), y en `docs/tests/outlook-data.md` marcar `[por actualizar]` `OL-16.03` (condición de que no sea el usuario de una cuenta, CL-06) y añadir `[pendiente]` `OL-16.04` a `OL-16.11`. Comprobar que ambos archivos siguen por debajo de 300 líneas.
4. Tomar la línea base de la suite en `develop` con el intérprete del venv y anotar fallos y saltos conocidos en `REGISTRO.md` y en el brief de M01.
5. Crear `feature/remitente-exchange` desde `develop` y `feature/remitente-exchange-lote-1` desde ella.

### Fase 3

1. Aplicar a la unidad `docs/changes/remitente-exchange.md` las transiciones propuestas: filas `RC-01` a `RC-03` a `implementado`; documentos consumidores `docs/tests/outlook-data.md` y `docs/tests/outlook-runtime.md` a `actualizado` (el resto sigue `sin cambio`); desviaciones aprobadas, si las hay; unidad a `implementado`.
2. Ejecutar los grupos `SMOKE` en cada equipo con un Outlook real disponible (si no hay uno, anotar en `REGISTRO.md` que se saltan y el motivo).
3. Conciliación según `docs/changes/PROTOCOLO.md`, como último commit de `feature/remitente-exchange`, con la búsqueda de textos obsoletos de `CL-06` en el PRD (`Nunca se consulta la libreta de direcciones`) y en `docs/tests/outlook-data.md` (`Sin dirección SMTP ⇒ ` sin la condición de que no sea el usuario de una cuenta).
4. Merge a `develop` por orden del dueño.

## Lotes e integración

**Tabla: Lotes de integración**

| Lote | Milestones | Rama de integración | Corridas de CI previstas |
|---|---|---|---|
| 1 | M01, M02, M03 | `feature/remitente-exchange-lote-1` | 1 al cerrar el lote (abre el PR), 1 tras el commit de conciliación, 1 de margen para correcciones |

**Tabla: Presupuesto de integración**

| Escenario | PRs | Corridas de matriz | Jobs (15 por corrida: 12 de suite + 3 de instaladores) |
|---|---|---|---|
| Este plan | 1 | 3 en el PR + 1 por el push a `develop` del merge | 60 |
| Un PR por milestone | 4 (3 milestones + conciliación) | 4 en PR + 4 por push a `develop` | 120 |

- **Milestone → lote.** Con el gate local verde, el orquestador integra la rama del milestone en la del lote con `--no-ff`. Sin PR por milestone y sin esperar CI. Un milestone no cierra con la suite local roja, con deuda de documentación o sin su evidencia.
- **Lote → unidad.** Al cerrar el lote 1, `feature/remitente-exchange-lote-1` se integra en `feature/remitente-exchange` con `--no-ff`.
- **PR único.** De `feature/remitente-exchange` a `develop`, abierto al cerrar el lote 1. Las correcciones y el commit de conciliación se empujan al mismo PR. Solo se integra con la matriz completa verde.
- **CI.** `.github/workflows/tests.yml` ya corre solo en PR a `develop` y en push a `develop`, con cancelación de corridas (`cancel-in-progress`) y tiempos límite de 20 y 15 minutos: no cambia (D-03). Los push a ramas de milestone o de lote no disparan la matriz.
- **Versión.** `src/mailquery/__init__.py` no cambia: `develop` ya anuncia `3.0.0a4` sin publicar y la unidad es `3.0.0 (menor)` (D-02).
- **Restricciones.** Sin tags, sin release y sin merge a `main` salvo orden del dueño.

## Gates

- **Milestone:** suite local sin fallos nuevos frente a la línea base; grupos del milestone verdes solos; evidencia escrita; semáforos y propuestas para `docs/tests/` y la unidad consistentes.
- **Lote:** matriz completa verde en el PR; diff acumulado dentro de los alcances de escritura; integración `--no-ff`; URL de la corrida en `REGISTRO.md`.
- **Fase:** todos los criterios CR-01 a CR-11 con evidencia; documentación sin los textos obsoletos de `CL-06`; `-k test_tc_03` y `-k test_ol_30` verdes; `SMOKE` verdes o saltadas con motivo; tabla de conciliación de la unidad actualizada.
