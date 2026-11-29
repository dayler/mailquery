# Evidencia cruda — M01 (lista blanca COM y doble de Outlook)

- **Commit base:** `abe66ed` (tip de `feature/remitente-exchange-lote-1`).
- **Línea base de la suite:** 1750 tests, `OK (skipped=8)`, sin fallos conocidos.
- **Commit del milestone:** `365c038` (código y tests); el brief y esta evidencia van en el commit siguiente.
- **Directorio de logs:** `/tmp/mailquery-logs/remitente-exchange/M01/`.

## Suite completa

**Tabla: Corridas de la suite completa**

| Comando | Árbol | Resumen |
|---|---|---|
| `python -B -m coverage run -m unittest discover -s tests -t .` | `365c038` | `Ran 1751 tests in 172.654s` · `OK (skipped=8)` |
| `python -B -m unittest discover -s tests -t .` (primera corrida) | árbol previo al commit, mismo contenido | `Ran 1751 tests` · `FAILED (failures=1, skipped=8)`; el fallo fue `SMOKE-ATT-AM.03`, que compara una instantánea de `~/.mailquery` y la vio cambiar porque otra sesión escribe en ese directorio; verde al repetirlo solo |

- Saltos: los 8 de la línea base (`UT-INS-01.01` a `.03`, `InstallPs1Test`, `OL-05.02`, `SMOKE-ATT-OL`, `SMOKE-MCP.05`). Ninguno nuevo.

## Grupos solos

**Tabla: Grupos del milestone ejecutados solos**

| Comando | Resumen |
|---|---|
| `-k test_ol_01` | `Ran 5 tests` · `OK` |
| `-k test_ol_30` | `Ran 5 tests` · `OK` |
| `-k test_tc_03` | `Ran 2 tests` · `OK` |
| `-k test_smoke_att_am_03` (reintento del fallo ambiental) | `Ran 1 test` · `OK` |

## Goldens

Ninguno creado ni cambiado. `git diff --stat abe66ed` no toca `tests/fixtures/expected/`.

## Tests

**Tabla: Tests nuevos y cambiados**

| Caso | Estado | Criterio | Nota |
|---|---|---|---|
| `OL-01.01` | cambiado | CR-09 | Añade la libreta sobre `Recipient` de `Account.CurrentUser` (`AddressEntry`, `GetExchangeUser`, `GetExchangeDistributionList`, `Address`, `Details`, `Delete`, `Resolve`) y conserva `READONLY_MEMBERS == OOM_MEMBERS` y `_METHODS`. |
| `OL-01.04` | cambiado | CR-09 | `("Recipient", account.CurrentUser)` entre los objetos envueltos. |
| `OL-01.05` | nuevo | CR-09 | Acepta `Account.CurrentUser`, `Recipient.EntryID` y `NameSpace.CompareEntryIDs`; rechaza la libreta sobre el `Recipient` del usuario; 0 mutaciones. |

## Espacios y alcance

- `git diff --check abe66ed` ⇒ sin salida.
- `git diff --stat abe66ed` ⇒ `src/mailquery/backends/outlook_com.py` (+19/−3), `tests/fakes/outlook.py` (+118/−16), `tests/test_outlook.py` (+42). Solo archivos del alcance de escritura.

## Cobertura

- `src/mailquery/backends/outlook_com.py`: 81.6 % (las ramas de `pywin32` y del host Windows no se ejecutan en macOS; misma cobertura que en la línea base).
- Proyecto completo: 91.7 %, por encima de `fail_under = 85`.

## Decisiones aplicadas y deuda

- **D-09:** `FakeOutlook.add_entry_equivalence(*forms)` y `entry_ids_match` comparan igualdad hexadecimal sin distinguir mayúsculas y las formas configuradas de un mismo usuario; `FakeNameSpace.CompareEntryIDs` delega en ellas.
- **D-07:** `AccountSpec.current_user_error` hace que `Account.CurrentUser` lance el COM error configurado; `fail_next(kind="NameSpace", member="CompareEntryIDs")` cubre el fallo de la comparación.
- **R-02:** `ItemSpec.sender_entry_id` y `RecipientSpec.entry_id` siguen en `None` por defecto; `add_exchange_account` genera una identidad determinista (`_digest(20, "current-user", key, smtp)`) que ningún item usa salvo los casos nuevos.
- **R-03:** `READONLY_MEMBERS` y `OOM_MEMBERS`, y `READONLY_METHODS` con `_METHODS`, siguen en igualdad exacta.
- Deuda: ninguna. Riesgo abierto: R-01 (Object Model Guard al leer `Account.CurrentUser`), cubierto por el timeout y el chequeo de `doctor`.
