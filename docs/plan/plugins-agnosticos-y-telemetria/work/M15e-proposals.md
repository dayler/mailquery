# Propuestas M15e — documentos compartidos

Solo propuestas; los documentos compartidos los edita el orquestador/scribe.

## 1. Sincronizar `docs/tests/log-output.md:31` (UT-LOG-03.02 sin `backend=`)

**Motivo:** AC-179 / RF-112 retiran `backend=` de `event=start`; `tests/test_logging.py` actualiza `UT-LOG-03.02` a `event=start` sin `backend=` (método `test_ut_log_03_02_start_line_names_command_and_drivers`), pero el catálogo aún describe el caso antiguo.

**Cambio propuesto (línea 31):**

- Actual:
  `| .02 | P | \`event=start command=… backend=apple_mail\`. |`
- Propuesto:
  `| .02 | P | \`event=start command=… drivers=<drivers declarados>\`, sin \`backend=\`. |`

No hay otros cambios de catálogo necesarios para `UT-LOG-03`: `UT-LOG-04.02` y `UT-LOG-05.06` conservan su semántica (escenario de etiquetas no disponibles), y `docs/tests/state-backends.md` + `docs/tests/retired.md` ya describen `schema: 3`, `UT-ST-07` en su forma nueva y `UT-ST-06` retirado.

## 2. Known-failures preexistentes de `apple_mail` — enrutar a M16 (D-05, sin enmascarar)

No se observaron en los 93 tests verdes de `test_state.py`/`test_logging.py`, pero son los bugs preexistentes conocidos que pueden aparecer al migrar `tests/test_cli.py` (y en M16). Prohibido debilitar aserciones o añadir `skipIf` sobre la ruta del bug; se proponen como fix de `src/mailquery_plugins/apple_mail/` (fuera del alcance de M15e, que tiene 0 cambios en `src/`):

1. **Afinidad SQLite:** parámetros enlazados con tipo distinto a la afinidad de la columna (`int` para `ROWID`/`message_id` en el store de Apple Mail, o comparaciones con `str`) pueden no filtrar como se espera; normalizar el tipo del parámetro al de la columna en las consultas del store antes de enlazarlo.
2. **`parse_native_id` str-only (`runtime.py:591` vs `base.py:277` `int|str`):** el contrato del protocolo admite `int|str` y el runtime/plugin solo acepta `str`; alinear la implementación para aceptar `int|str` (normalizando a `str` antes de validar) o estrechar el protocolo de forma coherente y actualizar sus consumidores.
3. **`recipients()` uid str vs int:** el núcleo/plugin pasa el uid como `str` prefijado o parte nativa `str` mientras la firma/consulta espera `int` (o viceversa); normalizar la clave de búsqueda en `recipients()` al tipo del índice interno sin perder el prefijo `<driver>:`.

**Estado:** abiertos como known-failure en `evidencia/M15e.md`; rutados a M16 por D-05. Si al migrar `tests/test_cli.py` un test falla por uno de estos bugs, se deja el fallo visible y se registra aquí, no se enmascara.
