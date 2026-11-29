# M03 — Evidencia cruda: fila mínima y `body_truncated`

- **Commit base del milestone:** `052804c` (tip de `feature/show-varios-uid-lote-1`).
- **Línea base de la suite:** 1787 tests tras M02; `OK (skipped=8)`.
- **Rama:** `feature/show-varios-uid-m03`. **Worktree:** `/tmp/mailquery-wt/show-varios-uid`.

## Suite completa

```text
$ python -B -m unittest discover -s tests -t .
Ran 1787 tests
OK (skipped=9)
```

Los 9 saltos: los 8 de plataforma de la línea base (UT-INS-01.01 a .03, OL-05.02,
dos de PowerShell, SMOKE-ATT-OL y SMOKE-MCP.05) más SKIP de SMOKE-NEW.09
(`no message with a text/html part and a readable body in the last year`), que depende
del store real del equipo y ya había oscilado entre 8 y 9 antes de este milestone.

## Grupos del milestone ejecutados solos

**Tabla: Evidencia**

| Comando | Resultado |
|---|---|
| `-k ut_fld_09` | 9 tests, `OK` |
| `-k ut_fld` | 42 tests, `OK` |
| `-k ut_sr` | 82 tests, `OK` |
| `-k ut_cw` | 50 tests, `OK` |
| `-k test_ol_` | 177 tests, `OK (skipped=1)` |
| `-k test_tc_` | 46 tests, `OK` |

## Cobertura

`src/mailquery/search.py`: 89,7 %.

## Qué se hizo

`src/mailquery/search.py`:

- `SHOW_DEFAULT_FIELDS`: `uid`, `subject`, `from`, `date_received`, `body_text`,
  `body_truncated` y `attachments`.
- `show_message_fields`: sin selección devuelve la fila mínima; `all` devuelve
  `SHOW_FIELDS`; con selección, `uid` y los campos pedidos en el orden canónico, más
  `body_truncated` siempre que se pida `body_text`.
- `run_show` ya no emite `W_BODY_TRUNCATED`: el truncado se dice solo con
  `body_truncated`.

## Tests nuevos

**Tabla: Evidencia**

| Grupo | Casos | AC | Archivo |
|---|---|---|---|
| UT-FLD-09 | .01 a .09 | AC-89, AC-48, AC-35, RF-69 | `tests/test_fields.py` |

## Tests existentes cambiados

**Tabla: Evidencia**

| Test | Motivo |
|---|---|
| UT-SR-11.01 | Comprueba la fila mínima y, con `--fields all`, la completa. |
| UT-SR-11.08 | Sin `W_BODY_TRUNCATED`. |
| UT-SR-17.02 | El orden canónico se comprueba con `--fields all`. |
| UT-CW-06.01 | La fila completa de `show` se pide con `--fields all`. |
| UT-CW-08.04 | Sin `W_BODY_TRUNCATED`. |
| UT-FLD-04.01 | El elemento de `messages[]` con `--fields attachments`. |
| UT-FLD-04.02 | `--fields body_text` añade `body_truncated`. |
| UT-FLD-04.04 | Sin `--fields`, la fila mínima. |
| UT-FLD-07.01 | La fila completa es la de `--fields all` en `show`. |
| UT-FLD-08.03 | `conversation_id` con `--fields all`; la fila mínima no lo lleva. |
| UT-ATC-01.06, UT-OL-ATT-01.04 | Sin cambios de textos: ya se ajustaron en M02. |
| TC-01.07 a .10, TC-02.03 a .05, TC-08.06, `test_show_partial_emlx` | El golden guarda la fila mínima y las aserciones de campos fuera de ella leen `--fields all`. |
| TC-03.01 | Las comprobaciones del S/MIME usan `body_text` y los warnings. |
| OL-06.01 a .06, OL-20.01/.04/.05/.06, OL-21.01/.02, OL-22.01, `test_show_finds_the_folder...` | Leen campos fuera de la fila mínima: piden `--fields all`. |
| UT-MD-08.01 | La forma completa del mensaje se pide con `fields=("all",)`. |
| SMOKE-ATT-AM.02 | Lee `source` con `--fields all`. |

## Goldens

**Tabla: Goldens regenerados en M03**

**Tabla: Evidencia**

| Golden | Cambio |
|---|---|
| `show_2714.json` | Pasa de `message` completo a la fila mínima de siete campos. |
| `show_83170.json` | Ídem. |
| `show_83180.json` | Ídem. |
| `show_smime_encrypted.json` | Ídem. |
| `show_2714_with_cache.json` | Ídem, conservando `cached_path`. |
| `outlook/show.json` | Ídem. |
| `outlook/show_header_only.json` | Ídem. |
| `outlook/show_smime.json` | Ídem. |

Cada diff solo quita las claves que no son de la fila mínima; ningún valor cambia.

## Diff contra la base del lote

```text
$ git diff --check 052804c    # sin salida, exit 0
$ git diff --stat 052804c     # 20 archivos: search.py, tests y 8 goldens
```

`W_BODY_TRUNCATED` no aparece en `src/` salvo en `src/mailquery.egg-info/PKG-INFO`, un
artefacto generado y no versionado que reproduce el README; desaparece cuando M07
actualice la documentación.

## Riesgos, deuda y decisiones

- R-04 aplicada: cada golden se revisó con su diff, limitado a las claves que no son de
  la fila mínima.
- El texto de la ayuda de `--fields` sigue siendo el de M02 (lo cambia M04).
- La fila mínima no lleva `conversation_id`: UT-FLD-08.03 lo comprueba con `--fields all`.