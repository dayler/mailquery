# M07 — Evidencia cruda

- **Commit base:** `63c5974`. **Línea base:** 1828 tests, `OK (skipped=10)`.
- **Suite completa:** `Ran 1832 tests` · `OK (skipped=10)`.
- **Grupos solos:** `-k doc_21` 4 tests `OK`; `-k test_tc_04` 4 tests `OK`.
- **Búsqueda de textos obsoletos** (`W_BODY_TRUNCATED`, `show one message by uid`,
  `Show the full detail of one message by uid`, `message.uid`, `message.attachments`,
  `"message": {`) en README, README.es, skill, `docs/INTERFACES.md` y recetas: ninguna
  aparición.
- **`git diff --check 63c5974`:** sin salida, exit 0. **Goldens:** ninguno.
- **TC-04:** las líneas `mailquery …` de las recetas siguen ejecutándose verdes; la
  llamada con varios uids se describe en prosa para no romper el barrido.
