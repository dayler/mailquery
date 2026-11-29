# M04 — Handoff

- **Estado propuesto:** M04 terminado en su alcance; `work/M04-propuestas.md`
  pendiente de aplicar por el orquestador.
- **Commits ocupados:** `d3e929d` (base y línea base en el brief), `6c6ec35`
  (`README.md`, `README.es.md`, `skills/mailquery/SKILL.md` y `DOC-24`), más los
  commits de `work/` y del brief.

## Hecho

- `README.md` y `README.es.md`: párrafos «Byte cap» / «Tope de bytes» en `search`,
  `new` y `show`; `max_bytes` en `mcp serve`; `W_RESULTS_TRUNCATED` en warnings;
  exclusión de `--count` con `--max-bytes`; retiradas las frases obsoletas.
- `skills/mailquery/SKILL.md`: tabla de comandos con `--max-bytes N` (y su título),
  filtros, párrafo «Response size» (continuación con `--until`, cursor parcial en
  `new`, `not_delivered[]` en `show`), `max_bytes` en MCP y exclusión de `--count`.
- `tests/test_integration.py`: `DOC-24.01`–`DOC-24.03` (clase
  `ByteCapDocumentationTests`), verdes solos con `-k doc_24`.
- Gates verdes: `doc_01`–`doc_05`, `test_tc_03`, `doc_24`; suite completa
  `1946 tests`, `OK (skipped=8)`, sin fallos, contra la base `1943 tests`,
  `OK (skipped=9)`.

## Pendiente / decisiones que el orquestador debe conocer

1. **`show --max-bytes` es de M02.** En `8ecc68b` la opción ya existe en el parser,
   en la ayuda y en la validación, y `run_show` recibe `max_bytes`, pero el corte
   de la respuesta de `show` por bytes todavía no está aplicado en el código base
   (no hay test del corte en `8ecc68b`). Los README y la skill describen el
   contrato de RF-94 de la unidad, que M02 implementa. **Si M02 cambia los
   literales de `hint` o de `not_delivered[]`, reejecutar `-k doc_24` tras la
   integración** y ajustar solo el párrafo afectado. M04 no toca `src/`.
2. **Salto de la línea base:** el brief declara `OK (skipped=8)` en el tip del
   lote; en este worktree la corrida basal dio `skipped=9` y la final `skipped=8`.
   La diferencia es un salto dinámico de smoke por fixtures, no un fallo y no un
   salto nuevo (la final salta menos). No hay tests que pasen a fallar.
3. **Propuestas:** ver `work/M04-propuestas.md` (consumidores, RC-07, quitar
   `[pendiente]` de DOC-24). No se editó ningún documento compartido.

## Siguiente comando (si hay que reejecutar el gate)

```bash
/Users/dayler/dev/github/mailquery/.venv/bin/python -B -m unittest discover -s tests -t . -k doc_24
```

## Fallos abiertos

Ninguno.