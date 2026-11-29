# M04 — Evidencia cruda: varios uids en `show`

- **Commit base:** `df3207b`. **Línea base:** 1787 tests, `OK (skipped=9)`.
- **Rama:** `feature/show-varios-uid-m04`. **Worktree:** `/tmp/mailquery-wt/show-varios-uid-m04`.

## Suite completa

```text
$ python -B -m unittest discover -s tests -t .
Ran 1805 tests
OK (skipped=10)
```

Los 10 saltos son los de plataforma de la línea base más los condicionales de SMOKE
sobre el store real, que oscilan (SMOKE-NEW.09 y SMOKE-MCP.05).

## Grupos del milestone ejecutados solos

**Tabla: Evidencia**

| Comando | Resultado |
|---|---|
| `-k ut_cli_16` | 22 tests, `OK` |
| `-k test_tc_03` | 2 tests, `OK` |
| `-k ut_cli` | 35 tests, `OK` |

## Cobertura

`src/mailquery/cli.py` y `src/mailquery/search.py`: 93,8 % combinado con la suite completa
(`cli.py` 91,8 % de la suite entera; `search.py` 94,5 %).

## Qué se hizo

- **Parser.** `uid` posicional con `nargs="+"` (metavar `UID`, `UID [UID ...]`), y un
  reordenado previo del argv de `show` (`_reorder_show_argv`) que recoge los uids en el
  orden escrito aunque vayan antes, después o entre las opciones, con `--` como fin de
  opciones. Así `show A --fields subject B` y `show A B --fields subject` son la misma
  llamada sin tocar el análisis de los demás subcomandos (D-17).
- **Validación previa** (`_show_selection`), en este orden y parando en el primer error:
  `--fields` (sin cambios), número de uids (más de 50, contados antes de deduplicar) y
  formato de cada uid. Un prefijo de driver no instalado queda como fallo de ese uid.
  Si todos los uids fallan antes de abrir nada, la llamada falla con el error del primero
  sin crear `~/.mailquery` (D-05).
- **Duplicados y orden** (D-13): la clave es `(driver, parte nativa tal como se escribió)`,
  de modo que `83143` y `apple_mail:83143` colapsan y `apple_mail:083143` y
  `apple_mail:83143` no. `failed[].uid` y `not_delivered[]` llevan la forma escrita.
- **Una ejecución.** La configuración se carga una vez, el lock se toma una vez y cada
  driver de los uids se abre una vez (`_open_drivers` con el conjunto de drivers).
  `_apply_show_scope` resuelve el `E_ACCOUNT_NOT_IN_SCOPE` por uid sin cargar el driver y
  `_validate_show_native_ids` valida la parte nativa de cada uid de plugin por uid (D-18:
  solo `invalid_uid`/`not_found` son fallos por uid).
- **Fallos por uid y de la llamada** (D-08): `E_USAGE`, `E_DRIVER_UNKNOWN` y
  `E_ACCOUNT_NOT_IN_SCOPE` van a `failed[]` con el `code`, el `message` y el `hint` del
  objeto de error de ese uid; cualquier otro error aborta la llamada con su objeto de
  error y sin `messages` ni `warnings`. Si no se entrega ningún mensaje, se relanza el
  error original del primer uid de `failed[]`, con su `log_message` saneado.
- **Tope de cuerpo** (D-14): `SHOW_BODY_TOTAL_CHARS = 60_000` en `search.py`; se suma
  `len(body_text)` de cada mensaje entregado después del truncado; el que haría pasar el
  tope y todos los siguientes van a `not_delivered[]` sin leerse, sea cual sea su estado.
- **Salida.** `{"ok", "command", "generated_at", "content_notice", "messages", "failed",
  "not_delivered", "warnings"}`, sin `message` ni `count` (D-07). `_with_count` ya no
  añade `count` a `show`; el `event=end` lleva `count=<mensajes entregados>`.
- **Warnings.** Los de la llamada primero, sin repetir texto (D-06), después los de cada
  mensaje entregado en el orden de `messages[]`. `run_show` devuelve además
  `call_warnings` y `message_warnings`.
- **Ayuda.** Textos de la unidad: línea de la ayuda raíz, descripción, posicional de D-20,
  `--fields`, `--show-native-id` y epílogo de D-10.
- **`tests/show_helpers.py`** solo con la forma nueva: `shown_messages` exige `messages` y
  `shown_message` comprueba además `failed: []` y `not_delivered: []`.

## Tests nuevos

**Tabla: Evidencia**

| Grupo | Casos | AC |
|---|---|---|
| UT-CLI-16 | .01 a .22 | AC-85 a AC-88, AC-91, AC-92, RF-90 |

## Tests existentes cambiados

1. Los que leen un resultado directo de `run_show` usan `run_show_message`: UT-SR-11.01,
   UT-SR-12.01/.02, UT-SR-17.02, las pruebas de `show_payload` de `test_cli.py` y los
   ayudantes de `test_search.py`.
2. `set(result)` de UT-SR-11.01 añade `call_warnings` y `message_warnings`.
3. Las claves de primer nivel de UT-CW-06.01, UT-FLD-07.01 y TC-03.01 pasan a
   `messages`, `failed` y `not_delivered`; TC-03.01 añade un `show` con varios uids y uno
   inexistente.
4. UT-SNI-01.07 y la ayuda comprueban el texto nuevo de `--show-native-id`.
5. SMOKE-NEW.05 comprueba `messages`, `failed` y `not_delivered`.
6. Un artefacto del refactor de M01 dejaba `shown_message(error)` donde se leía el
   mensaje de un objeto de error; se restauró `error["message"]` en `test_backends.py`,
   `test_outlook.py` y `test_integration.py`.

## Goldens

**Tabla: Goldens regenerados en M04**

**Tabla: Evidencia**

| Golden | Cambio |
|---|---|
| `show_2714.json`, `show_83170.json`, `show_83180.json`, `show_smime_encrypted.json`, `show_2714_with_cache.json` | El objeto `message` pasa a `messages: [ … ]` y se añaden `failed: []` y `not_delivered: []`. |
| `outlook/show.json`, `outlook/show_header_only.json`, `outlook/show_smime.json` | Ídem. |

## Diff contra la base del lote

```text
$ git diff --check df3207b    # sin salida, exit 0
$ git diff --stat df3207b     # 30 archivos: cli.py, search.py, tests y 8 goldens
```

`src/mailquery/mcp_server.py` no cambia (M06).

## Riesgos, deuda y decisiones

- R-01 mitigado: el reordenado previo del argv resuelve los uids entre opciones sin
  `parse_intermixed_args`; UT-CLI-16.03 lo comprueba en las tres formas.
- `develop` avanzó a `0c9ab0a` (`remitente-exchange`): la integración se hará al cerrar el
  lote 2, resolviendo los conflictos de `search.py` y `test_outlook.py` a favor de la
  forma `messages[]` y de la fila mínima de esta unidad.
- El artefacto `shown_message(error)` de M01 se corrigió aquí; conviene revisar que
  ningún otro test lea el mensaje de un error a través del ayudante.
