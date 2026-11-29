# M01 — Evidencia cruda: preparación de los tests de `show`

- **Commit base del milestone:** `88dd601` (tip de `feature/show-varios-uid-lote-1`).
- **Línea base de la suite:** `develop` `b92e4a0`, 1750 tests, `OK (skipped=8)`.
- **Rama:** `feature/show-varios-uid-m01`. **Worktree:** `/tmp/mailquery-wt/show-varios-uid`.
- **Intérprete:** el del venv del checkout principal, invocado por ruta absoluta.

## Suite completa

```text
$ python -B -m unittest discover -s tests -t .
Ran 1750 tests in <tiempo> s
OK (skipped=8)
```

Mismos totales que la línea base: 1750 tests y los mismos 8 saltos de plataforma
(UT-INS-01.01 a .03, OL-05.02, dos de PowerShell, SMOKE-ATT-OL y SMOKE-MCP.05).
Una corrida intermedia dio `skipped=9` por un salto condicional de SMOKE sobre el
store real del equipo; la corrida del gate, con el mismo código, volvió a 8.

## Grupos del milestone ejecutados solos

**Tabla: Evidencia**

| Comando | Resultado |
|---|---|
| `-k ut_sr` | 72 tests, `OK` |
| `-k ut_fld` | 33 tests, `OK` |
| `-k test_ol_` | 170 tests, `OK (skipped=1)` |
| `-k test_tc_` | 46 tests, `OK` |
| `-k ut_sni` | 8 tests, `OK` |
| `-k ut_md` | 33 tests, `OK` |

## Lecturas sustituidas por archivo

`shown_message()` / `shown_messages()` / `run_show_message()` por archivo, contando
cada uso:

**Tabla: Evidencia**

| Archivo | Usos |
|---|---|
| `tests/test_outlook.py` | 73 |
| `tests/test_content_wiring.py` | 26 |
| `tests/test_integration.py` | 15 |
| `tests/test_fields.py` | 15 |
| `tests/test_search.py` | 13 |
| `tests/test_cli.py` | 12 |
| `tests/test_multidriver.py` | 8 |
| `tests/test_smoke.py` | 7 |
| `tests/test_show_native_id.py` | 7 |
| `tests/test_uid.py` | 5 |
| `tests/test_readonly.py` | 3 |
| `tests/test_body_sources.py` | 3 |
| `tests/test_backends.py` | 3 |
| `tests/test_plugins.py` | 2 |
| `tests/test_mcp_server.py` | 2 |
| `tests/test_mailboxes.py` | 1 |

`run_show_message()` se usa en `test_fields.py`, `test_mailboxes.py`,
`test_multidriver.py` y `test_search.py`, en los métodos que leen el resultado de una
llamada directa a `search.run_show`. `shown_messages()` se usa en
`test_content_wiring.py`, donde un método lee la primera fila de una respuesta que
puede ser de `search` o de `show`.

Búsqueda final: `["message"]` ya no aparece en `tests/` fuera de
`tests/show_helpers.py` y de las lecturas de `["error"]["message"]` y
`["fields"]["message"]` (objeto de error y campo de log).

## Tests a los que se añadió `--fields all`

**Tabla: Evidencia**

| Test | Motivo |
|---|---|
| `test_show_returns_the_message_payload` (`test_cli.py`) | Lee `headers` y `source`. |
| `test_ut_cw_01_02_show_sanitizes_headers_body_and_names` | Lee `to`, `cc` y `headers`. |
| `test_ut_cw_01_04_identifiers_and_paths_are_never_sanitized` | Lee `message_id`, `mailbox` y `source`. |
| `test_ut_cw_08_01_every_content_field_follows_the_mode` | Lee `to`, `cc` y `headers`, con y sin `--strip-links`. |
| `test_ut_cw_10_01_a_subject_url_counts_once_even_when_headers_repeat_it` | Lee `headers`. |
| `test_ut_cw_11_04_show_headers_keep_their_six_values` | Lee `headers`. |
| `test_tc_05_01_list_commands_have_the_same_keys` | Compara `cc` entre comandos. |
| `test_ut_md_07_01_show_loads_the_declared_plugin` | Lee `readable` y `mailbox`. |
| `test_ut_md_07_02_body_local_false_warnings_are_preserved` | Lee `readable`. |
| `test_ut_md_07_05_remote_attachments_only_report_names_and_write_nothing` | Lee `attachments` de un driver remoto; sin `--fields` seguiría bastando. |
| `test_ol_22_02_internal_mail_without_headers_is_synthesized` | Lee `headers` y `date_sent`. |
| `test_ol_23_07_folder_outside_mailbox_list_of_a_declared_account_succeeds` | Lee `mailbox`. |
| `test_ol_35_07_unopenable_item_keeps_the_row` | Lee `readable`. |

La salida es idéntica a la de antes: `--fields all` entrega hoy el mensaje completo.

## Tests dejados para M03 (su objeto es la salida por defecto de `show`)

- UT-FLD-04.04 (parte "sin `--fields`") y UT-FLD-07.01.
- UT-CW-06.01.
- UT-SNI-01.01.
- UT-SR-11.01 y UT-SR-17.02, que comparan la lista de claves del mensaje con `SHOW_FIELDS`.
- Los goldens de `show`: `show_2714.json`, `show_83170.json`, `show_83180.json`,
  `show_smime_encrypted.json`, `show_2714_with_cache.json` (`tests/test_integration.py`) y
  `outlook/show.json`, `outlook/show_header_only.json`, `outlook/show_smime.json`
  (`tests/test_integration.py`, perfil de Outlook).

## Goldens

Ninguno creado ni cambiado.

## Tests nuevos o cambiados con ID

Ninguno: no hay grupos nuevos y ningún test cambia de ID, nombre ni número.

## Diff contra la base del lote

```text
$ git diff --check 88dd601    # sin salida, exit 0
$ git diff --stat 88dd601     # 16 archivos de tests; ninguno de src/ ni de fixtures
```

## Cobertura

No aplica: no se toca `src/`.

## Riesgos, deuda y decisiones

- D-16 aplicada: `tests/show_helpers.py` con `shown_messages`, `shown_message` y
  `run_show_message`; ningún test indexa ya la salida de `show` directamente.
- Deuda para M04: `tests/show_helpers.py` queda con la forma doble (`messages` o
  `message`); M04 la deja solo con la forma nueva y adapta `run_show_message` a lo que
  devuelva `run_show`.
- Deuda para M03/M04: los tests y goldens de la fila por defecto que lista la sección
  anterior.
- Riesgo R-02 mitigado: las lecturas están concentradas en un solo módulo.