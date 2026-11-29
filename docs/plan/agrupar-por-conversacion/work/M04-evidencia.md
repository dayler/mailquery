# Evidencia cruda — M04 (plugins, multi-driver, Outlook y seguridad)

- **Commit base:** `71cff07` (tip de `feature/agrupar-por-conversacion-lote-2`).
- **Línea base de la suite:** `develop` en `e549de4`, 1717 tests, OK (skipped=8); el tip del lote 1 da 1736.
- **Intérprete:** `/Users/dayler/dev/github/mailquery/.venv/bin/python` (desviación de entorno, ver `REGISTRO.md`).
- **Logs:** `/tmp/mailquery-logs/agrupar-por-conversacion/M04/`.

## Suite completa

```
/Users/dayler/dev/github/mailquery/.venv/bin/python -B -m unittest discover -s tests -t .
Ran 1746 tests in 158.677s
OK (skipped=8)
```
Commit medido: `b1e85ed`. Una corrida anterior del mismo árbol, hecha mientras otro proceso ejecutaba pruebas sobre el correo real del equipo, dio 9 saltos; la corrida en serie dio los 8 conocidos.

## Grupos solos

- `-k ut_md_08`: 4 tests OK.
- `-k test_ol_38`: 4 tests OK.
- `-k ut_cw_14`: 2 tests OK.
- `-k test_tc_03`: 2 tests OK.
- `-k test_multidriver`: OK; `-k test_outlook`: 278 OK (skipped=1 conocido); `-k test_content_wiring`: OK.

## Goldens

Ninguno.

## Tests nuevos y cambiados

- Nuevos `UT-MD-08.01` a `.04` (AC-82 y AC-83 para plugins y multi-driver) en `tests/test_multidriver.py`.
- Nuevos `OL-38.01` a `.04` (AC-82, AC-83, AC-84 punta a punta en Outlook) en `tests/test_outlook.py`.
- Nuevos `UT-CW-14.01` y `.02` (AC-82 y criterio sin ID de seguridad y caché) en `tests/test_content_wiring.py`.
- `tests/fakes/plugin.py`: el doble documenta que copia las claves opcionales de API 1, entre ellas `conversation_id`; `plugin_api` y las capacidades no cambian.
- Tests existentes cambiados: ninguno.

## Diff contra la base del lote

```
git diff --check 71cff07   -> sin salida (exit 0)
git diff --stat 71cff07
 tests/fakes/plugin.py        |   2 +
 tests/test_content_wiring.py |  62 ++++++++++++++
 tests/test_multidriver.py    | 189 +++++++++++++++++++++++++++++++++++++++++++
 tests/test_outlook.py        | 115 ++++++++++++++++++++++++++
```

`src/` no cambia.

## Cobertura

No medida: el gate de este milestone no la pide y ningún módulo de `src/` cambia.

## Riesgos y notas

- `UT-MD-08.03` construye un almacén Apple Mail propio para poder fijar `conversation_id` antes de abrir el store.
- `UT-CW-14.01` usa `www.example.com` como id y comprueba que el valor sale intacto en los tres modos de URL sin `W_EXTERNAL_LINKS`.
