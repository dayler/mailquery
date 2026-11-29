# M02 — Evidencia cruda: uid completo en los warnings de un mensaje

- **Commit base del milestone:** `2a21e4d` (tip de `feature/show-varios-uid-lote-1`).
- **Línea base de la suite:** 1750 tests, `OK (skipped=8)`; tras M01, 1750 tests.
- **Rama:** `feature/show-varios-uid-m02`. **Worktree:** `/tmp/mailquery-wt/show-varios-uid`.

## Suite completa

```text
$ python -B -m unittest discover -s tests -t .
Ran 1778 tests
OK (skipped=8)
```

28 tests nuevos (UT-SR-18 diez, OL-39 siete, UT-MD-09 tres, UT-SNI-02 dos, más los
casos que ya existían). Los 8 saltos son los mismos de la línea base.

## Grupos del milestone ejecutados solos

**Tabla: Evidencia**

| Comando | Resultado |
|---|---|
| `-k ut_sr_18` | 10 tests, `OK` |
| `-k test_ol_39` | 7 tests, `OK` |
| `-k ut_md_09` | 3 tests, `OK` |
| `-k ut_sni_02` | 2 tests, `OK` |
| `-k ut_cw` | 50 tests, `OK` |
| `-k test_tc_` | 46 tests, `OK` |

## Cobertura

`src/mailquery/search.py`: 90,1 % de las sentencias con los grupos `ut_sr`, `test_ol_`,
`ut_md` y `ut_sni`.

## Qué se hizo

`src/mailquery/search.py`:

- `_native_parts`, `_message_warning_uid` y `_message_warnings`: aplican la regla una vez
  por mensaje. Un warning que ya nombra el uid entregado no cambia; uno que nombra el uid
  prefijado lo sustituye por el entregado; uno que nombra solo la parte nativa como
  `uid <n>` (palabra completa, sin `[A-Za-z0-9_-]` detrás) sustituye ese fragmento; a
  cualquier otro se le añade ` in <uid>`.
- `_build_messages` la aplica a los warnings de cuerpo de cada mensaje de `search` y de
  `new`, con el uid entregado del mensaje.
- `_scan_bodies` la aplica a los warnings de cuerpo del escaneo de `--text`, con el uid
  prefijado de la fila, aunque la fila no coincida y no se entregue.
- `run_show` separa los warnings de la llamada (activación del driver y stores
  excluidos) de los del mensaje; los del mensaje (cuerpo, `W_BODY_TRUNCATED`, adjuntos y
  contenido) pasan por la regla con el uid entregado, que con `--show-native-id` es la
  forma nativa. La comprobación de S/MIME sigue leyendo los warnings del cuerpo antes de
  la sustitución.
- Los warnings de la llamada no cambian.

## Tests nuevos

**Tabla: Evidencia**

| Grupo | Casos | AC | Archivo |
|---|---|---|---|
| UT-SR-18 | .01 a .10 | AC-91 | `tests/test_search.py` |
| OL-39 | .01 a .07 | AC-91 | `tests/test_outlook.py` |
| UT-MD-09 | .01 a .03 | AC-91 | `tests/test_multidriver.py` |
| UT-SNI-02 | .01 y .02 | AC-91, RF-83 | `tests/test_show_native_id.py` |

## Tests existentes cambiados

**Tabla: Evidencia**

| Test | Motivo |
|---|---|
| UT-SR-05.05, UT-SR-05.06 | El texto de S/MIME termina en ` in apple_mail:<uid>`. |
| UT-SR-12.01, UT-SR-12.02 | Ídem para el mensaje S/MIME de `show` con adjuntos. |
| UT-CW-10.07 | `W_BODY_UNREADABLE` del plugin termina en ` in graph:row-1`. |
| UT-CW-02.03 | La comprobación del prefijo del warning pasa a `startswith`. |
| OL-20.03 | `W_HTML_NO_TEXT` de Outlook nombra el uid corto. |
| OL-20.05, OL-20.06 | El texto de S/MIME nombra el uid corto. |
| OL-36.03 | Con `--show-native-id` los warnings nombran el `EntryID`; sin la opción, el uid corto. |
| UT-ATC-01.06 | El warning de cuerpo de `show` nombra `apple_mail:83143`. |
| UT-OL-ATT-01.04 | El warning de S/MIME nombra `outlook:<uid corto>`. |
| TC-02.05 | La aserción del warning de S/MIME nombra el uid corto. |

Ningún test cambia de ID, nombre ni número.

## Goldens

**Tabla: Goldens regenerados en M02**

**Tabla: Evidencia**

| Golden | Cambio |
|---|---|
| `show_83170.json` | `W_EMLX_MISSING` nombra `apple_mail:83170`. |
| `show_83180.json` | `W_EMLX_CORRUPT` termina en ` in apple_mail:83180`. |
| `show_smime_encrypted.json` | `W_BODY_UNREADABLE` termina en ` in apple_mail:90110`. |
| `outlook/show_header_only.json` | `W_BODY_NOT_LOCAL` nombra `outlook:efy1er5qen`. |
| `outlook/show_smime.json` | `W_BODY_UNREADABLE` termina en ` in outlook:dz9vh3c2f6`. |

Cada diff toca una sola línea de warning; ninguna otra clave cambia.

## Diff contra la base del lote

```text
$ git diff --check 2a21e4d    # sin salida, exit 0
$ git diff --stat 2a21e4d     # 22 archivos: src/mailquery/search.py, tests y 5 goldens
```

`src/mailquery/backends/` y `src/mailquery/emlx.py` no cambian.

## Riesgos, deuda y decisiones

- D-04 aplicada tal cual, con la comprobación de S/MIME antes de la sustitución.
- R-03 cubierto por UT-SR-18.08 y OL-39.06 (parte nativa que extiende a otra y sufijo).
- Límite encontrado: el `lookback` de `new` admite como mucho `1d`, así que los items del
  doble de Outlook (fechados días atrás) no entran en `new`; OL-39 cubre `show` y `search
  --fields snippet`, y el camino de `new` lo cubren UT-SR-18.02, .03 y .04 sobre Apple
  Mail, que comparten `_build_messages`.