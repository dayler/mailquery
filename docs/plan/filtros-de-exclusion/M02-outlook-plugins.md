# M02 — Exclusiones en Outlook y con plugins

- **Unidad:** `docs/changes/filtros-de-exclusion.md` (contribuye sin completarla sola).
- **Oleada / lote:** 2 / 1. **Rama del lote:** `feature/filtros-de-exclusion-lote-1`. **Rama del milestone:** `feature/filtros-de-exclusion-m02`, creada desde el tip del lote.
- **Commit base:** `c4e8ff9`. **Línea base de la suite:** 1976 tests, `OK (skipped=8)`, 0 fallos, en `c4e8ff9`.
- **Depende de:** M01 (motor de exclusiones y opciones CLI de `search`). **Lo usan:** —.
- **ACs:** AC-117 (Windows y plugin), AC-120 (Windows).

## Objetivo

Verificar con tests sobre el doble de Outlook y el doble de plugin que `--not-from` y `--not-subject` funcionan igual en Windows y con plugins sin nueva capacidad de driver, y que en Windows los mensajes excluidos nunca se abren al evaluar `--to` o `--cc`.

## Alcance

- Añadir el grupo `OL-44` en `tests/test_outlook.py` sobre `tests/fakes/outlook.py`:
  - `--not-from` y `--not-subject` en `search` (subcadena, comodines, repetición OR, combinación con `--from`).
  - `search --since 2w --to ana --not-from jira`: comprobar que los items de `jira` nunca se abren y que `scan.candidates` y `scan.messages_read` no los cuentan.
- Añadir el grupo `UT-MD-13` en `tests/test_multidriver.py` sobre `tests/fakes/plugin.py`:
  - `search --not-from` y `--not-subject` aplicados por el núcleo sobre filas entregadas por un plugin `plugin_api = 1` sin capacidad nueva, solo y en consulta multi-driver.

## Fuera de alcance

- Cambios en `src/` (si un test descubre un fallo en el núcleo o en Outlook, devolver el hallazgo al orquestador en el mensaje final y en el handoff sin editar fuera de alcance).
- Tests de MCP (M03) y documentación (M04).
- Edición de `docs/tests/`, `docs/changes/` y `docs/prd/` (orquestador).

## Alcance de escritura

- `tests/test_outlook.py`
- `tests/test_multidriver.py`
- `docs/plan/filtros-de-exclusion/M02-outlook-plugins.md`
- `docs/plan/filtros-de-exclusion/work/M02-evidencia.md`
- `docs/plan/filtros-de-exclusion/work/M02-propuestas.md`
- `docs/plan/filtros-de-exclusion/work/M02-handoff.md`

## Especificación

Rangos de `docs/changes/filtros-de-exclusion.md` en el commit `cff21c8`:

- Condiciones "Sin lectura de contenido", "Candidatos" y "Plataformas y plugins" de RF-95: líneas 68–72.
- AC-117 y AC-120: líneas 133 y 139.

## Puntos de entrada en el código

En el commit `cff21c8` (si las líneas se movieron, localizar por nombre):

- `tests/test_outlook.py`: grupo `OL-24` (`--text`, `--to` y `--cc` en Windows, L4145–L4240) como referencia de medición de items abiertos, `scan.candidates` y `scan.messages_read`.
- `tests/fakes/outlook.py` y `tests/fakes/plugin.py` (solo lectura).
- `tests/test_multidriver.py`: tests existentes de `search` multi-driver con plugin.

## Refactors previos

Ninguno.

## Decisiones aplicables

- **D-06.** Las exclusiones se aplican antes de `_filter_recipients` y antes de `candidates += len(rows)`: en Windows un mensaje excluido nunca se abre para `--to` ni `--cc`.

## Fases

**Tabla: Fases de M02**

| Fase | Tareas | Estado |
|---|---|---|
| 1 | Escribir `OL-44` en `tests/test_outlook.py` | 🟢 |
| 2 | Escribir `UT-MD-13` en `tests/test_multidriver.py` | 🟢 |
| 3 | Gates locales, `work/M02-evidencia.md` y `work/M02-propuestas.md` | 🟢 |

## Tests

IDs confirmados en la fase 0 (D-10): `OL-44` y `UT-MD-13` (los provisionales `OL-37` y `UT-MD-08` estaban ocupados por `agrupar-por-conversacion`).

- **`OL-44` (`tests/test_outlook.py`, catálogo `docs/tests/outlook-data.md`, requisitos RF-95, RF-15; comando `-k ol_44`):**
  - `.01` (P, AC-117): `search --not-from` en Outlook (subcadena, comodín, sin mayúsculas ni acentos, repetición OR y combinación con `--from`).
  - `.02` (P, AC-117 / AC-118): `search --not-subject` en Outlook (términos en AND, repetición OR).
  - `.03` (P, AC-120): `search --since 2w --to ana --not-from jira` en Outlook no abre los items de `jira`; `scan.candidates` y `scan.messages_read` no los cuentan.
- **`UT-MD-13` (`tests/test_multidriver.py`, catálogo `docs/tests/plugin-runtime.md` — los grupos `UT-MD` viven ahí desde el troceo de `salida-compacta`, D-11 —, requisito RF-95; comando `-k ut_md_13`):**
  - `.01` (P, AC-117): `search --not-from` y `--not-subject` descartan filas entregadas por un plugin `plugin_api = 1` sin capacidad nueva.
  - `.02` (P, AC-117): en consulta multi-driver (driver nativo + plugin), las exclusiones filtran filas de ambos drivers antes de merge, `count`, `--group-by` y `--limit`.

## Documentación

Ninguna.

## Actualizaciones de la unidad

Proponer en `work/M02-propuestas.md`:

- Quitar `[pendiente]` de `OL-44` en `docs/tests/outlook-data.md` y de `UT-MD-13` en `docs/tests/plugin-runtime.md`.
- Marcar `docs/tests/outlook-data.md` como `actualizado` en "Documentos consumidores" cuando el orquestador aplique la marca.

## Gates

Comandos de `REGLAS.md` para:

- `-k ol_44`, `-k ut_md_13`, `-k test_tc_03`.
- Suite completa.
- `git diff --check <base del lote>` y `git diff --stat <base del lote>`.

## Datos de evidencia cruda

Los de la sección "Evidencia cruda" de `REGLAS.md` (cobertura: "no aplica" si no se tocó `src/`).

## Definición de terminado

- Todas las fases de M02 en 🟢.
- `OL-44`, `UT-MD-13` y `-k test_tc_03` verdes; suite completa sin fallos nuevos frente a la línea base.
- `work/M02-evidencia.md` y `work/M02-propuestas.md` confirmados en la rama.

## Registro de progreso

**Tabla: Registro de progreso de M02**

| Fecha | Fase | Nota |
|---|---|---|
| 2026-11-29 | 1 | `OL-44` escrito y verde con `-k ol_44` (3 tests); commit `6657204`. |
| 2026-11-29 | 2 | `UT-MD-13` escrito y verde con `-k ut_md_13` (2 tests); commit `05ac091`. |
| 2026-11-29 | 3 | Gates verdes; suite `Ran 1981 tests` / `OK (skipped=8)` en la repetición; sin cambios en `src/`. |
