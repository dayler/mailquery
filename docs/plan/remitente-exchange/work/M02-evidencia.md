# Evidencia cruda — M02 (resolución de identidad Exchange en el driver)

- **Commit base:** `45605f6` (tip de `feature/remitente-exchange-lote-1`, con M01 integrado).
- **Línea base de la suite:** 1751 tests, `OK (skipped=8)`, sin fallos conocidos.
- **Commit del milestone:** `f6d6794` (código y tests); el brief y esta evidencia van en el commit siguiente.
- **Directorio de logs:** `/tmp/mailquery-logs/remitente-exchange/M02/`.

## Suite completa

**Tabla: Corrida de la suite completa**

| Comando | Árbol | Resumen |
|---|---|---|
| `python -B -m coverage run -m unittest discover -s tests -t .` | `f6d6794` | `Ran 1757 tests in 191.196s` · `OK (skipped=9)` |

- **Corrección de la revisión (I-01):** esa corrida imprimió `skipped=9`, pero la suite del árbol final da `Ran 1761 tests` · `OK (skipped=8)` con los 8 saltos de la línea base. No se reprodujo el salto extra, el diff no añade ningún `skipTest` ni `skipUnless` y no se identificó el caso, así que no se le atribuye a ningún grupo.

- En esa corrida un caso SMOKE se saltó de más respecto de la línea base; el módulo SMOKE ejecutado solo da `Ran 27 tests` · `OK (skipped=2)`, los dos de la línea base (`SMOKE-ATT-OL` y `SMOKE-MCP.05`). El salto extra depende del estado del buzón real, no de este milestone.

## Grupos solos

**Tabla: Grupos del milestone ejecutados solos**

| Comando | Resumen |
|---|---|
| `-k test_ol_16` | `Ran 9 tests` · `OK` |
| `-k test_ol_` | `Ran 177 tests` · `OK (skipped=1)` |
| `-k test_ol_01` | `Ran 5 tests` · `OK` |
| `-k test_ol_30` | `Ran 5 tests` · `OK` |
| `-k test_tc_03` | `Ran 2 tests` · `OK` |
| `-k test_smoke` | `Ran 27 tests` · `OK (skipped=2)` |

## Goldens

Ninguno creado ni cambiado.

## Tests

**Tabla: Tests nuevos y cambiados**

| Caso | Estado | Criterio | Nota |
|---|---|---|---|
| `OL-16.03` | cambiado | CR-04 | Conserva el caso de `item_matrix` y añade un subtest propio: remitente `EX` sin `PR_SENDER_SMTP_ADDRESS`, DN interno y `PR_SENDER_ENTRYID` sin coincidencia ⇒ `sender_address == ""`, nombre conservado, sin DN en la salida y `CompareEntryIDs` invocado. |
| `OL-16.04` | nuevo | CR-01 (driver) | Remitente `EX` con el EntryID del usuario de la cuenta, también con otra forma equivalente ⇒ dirección de la cuenta en `query` y en `find_message`. |
| `OL-16.05` | nuevo | CR-02 | El mismo item en Enviados, en otra carpeta, en un PST y en el store de otra cuenta ⇒ dirección de la cuenta del usuario. |
| `OL-16.06` | nuevo | CR-03 | `PR_SENDER_SMTP_ADDRESS` propia del item ⇒ se conserva y no se lee ninguna identidad ni se compara. |
| `OL-16.07` | nuevo | CR-05 | Destinatarios `to`/`cc` `EX` sin `PR_SMTP_ADDRESS`: con coincidencia, dirección de la cuenta; sin coincidencia, `""` con el nombre. |
| `OL-16.08` | nuevo | CR-07 (driver) | Cuenta cuya `CurrentUser` falla y comparación que falla: sin dirección, sin error, la otra cuenta sigue resolviendo. |
| `OL-16.09` | nuevo | CR-08 | Sin necesidad no se lee ninguna identidad; una lectura de `CurrentUser` por cuenta y una comparación por EntryID distinto. |

## Espacios y alcance

- `git diff --check 45605f6` ⇒ sin salida.
- `git diff --stat 45605f6` ⇒ `src/mailquery/backends/outlook.py` (+111/−13), `tests/test_outlook.py` (+238). Solo archivos del alcance de escritura.

## Cobertura

- `src/mailquery/backends/outlook.py`: 90.2 %.
- Proyecto completo: 91.7 %, por encima de `fail_under = 85`.

## Decisiones aplicadas y deuda

- **D-06:** los EntryID se normalizan con `_entry_key` (binario con `bytes.hex().upper()`, texto con `strip().upper()`); la caché por comando usa esa clave y un EntryID vacío no dispara la regla.
- **D-07:** se captura `outlook_com.ComCallError` al leer `CurrentUser`, `EntryID` y al comparar; `E_CLIENT_TIMEOUT` y las violaciones de lista blanca no son `ComCallError` y siguen propagándose. Los HRESULT que el proxy mapea a `E_PERMISSION` o `E_CLIENT_BUSY` tampoco se capturan.
- **D-08:** solo cuentas `OL_EXCHANGE` con `SmtpAddress` y `CurrentUser.EntryID` no vacíos; la lista se lee una vez por comando, en orden de `Account`, y se para en la primera coincidencia.
- Deuda: ninguna. Riesgo abierto: R-01.
