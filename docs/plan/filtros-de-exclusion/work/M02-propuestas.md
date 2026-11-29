# M02 — Propuestas para el orquestador

Nada de este archivo está aplicado: son cambios en documentos compartidos o de `docs/tests/`, que solo escribe el orquestador.

## Estado propuesto

- Fases 1–3 de `M02-outlook-plugins.md` en 🟢.
- Milestone **completo** (tests y gates verdes), pendiente de la verificación del orquestador y de la integración en la rama del lote.
- La unidad `docs/changes/filtros-de-exclusion.md` **no** se completa en M02: contribuye sin cerrarla (M03 y M04 siguen abiertos).

## `docs/tests/outlook-data.md`

- Quitar `[pendiente]` de las tres filas de `OL-44` (`.01`–`.03`, líneas 292–294 actuales). Los casos existen en `tests/test_outlook.py` y pasan con `-k ol_44`.
- Marcar `docs/tests/outlook-data.md` como `actualizado` en "Documentos consumidores" de la unidad.

## `docs/tests/plugin-runtime.md`

- Quitar `[pendiente]` de `UT-MD-13.01` y `UT-MD-13.02` (líneas 238–239 actuales). Los casos existen en `tests/test_multidriver.py` y pasan con `-k ut_md_13`.

## `docs/changes/filtros-de-exclusion.md`

- **"Documentos consumidores":** `docs/tests/outlook-data.md: pendiente → actualizado`.
- **Observación (posible contradicción de la unidad):** `docs/tests/plugin-runtime.md` no figura en la lista de consumidores, pero `UT-MD-13` vive ahí desde el troceo de `salida-compacta` (D-11) y este milestone quita su `[pendiente]`. Propuesta: añadir `- docs/tests/plugin-runtime.md: actualizado` a la lista (o registrar la ausencia como decisión).
- **Sin cambio:** `docs/tests/TEST-CATALOG.md` (no guarda estado por caso) y `docs/tests/acceptance-matrix.md` (las filas AC-117, AC-118 y AC-120 ya citan `OL-44.01`–`.03` y `UT-MD-13.01`–`.02`). `docs/tests/search.md`, `docs/tests/cli-config.md` y `docs/tests/attachments-command.md` son de M01 y ya tienen propuesta propia.
- **Filas de conciliación a las que contribuye M02** (no marcarlas aplicadas: se aplican en la integración, con M02–M04 cerrados):
  - **RC-02:** en Windows los excluidos no cuentan como candidatos al evaluar `--to` (evidencia: `OL-44.03`); el núcleo los excluye también en las filas de un plugin (evidencia: `UT-MD-13.01`).
  - **RC-07:** las exclusiones se aplican antes de `--limit`, `--group-by` y `--count` en una consulta multi-driver (evidencia: `UT-MD-13.02`).
  - **RC-09 y RC-10:** AC-117 cubierto en Windows (`OL-44.01`), con plugin (`UT-MD-13.01`–`.02`) y AC-120 en Windows (`OL-44.03`); AC-118 en Windows (`OL-44.02`).
- **"Desviaciones aprobadas":** ninguna nueva. `OL-44` usa el doble de Outlook y `UT-MD-13` el doble de plugin, como fija `REGLAS.md`; no hubo que tocar `src/` ni `tests/fakes/`.

## `docs/tests/outlook-data.md` — texto del grupo

El enunciado del grupo y el "Verifica" de las tres filas coinciden con lo probado; no se propone reescribirlos. La única diferencia de detalle es que `OL-44.01` añade la coma como un solo patrón y `OL-44.02` el U+200B, ambos ya descritos en AC-117/AC-118.