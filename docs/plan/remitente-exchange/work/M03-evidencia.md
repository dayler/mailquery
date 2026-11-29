# Evidencia cruda — M03 (comandos CLI, gate de solo lectura y regresión)

- **Commit base:** `28d592d` (tip de `feature/remitente-exchange-lote-1`, con M02 integrado).
- **Línea base de la suite:** 1757 tests, `OK (skipped=8)`, sin fallos conocidos.
- **Commit del milestone:** (código y tests) el primer commit de esta rama; el brief y esta evidencia van en el siguiente.
- **Directorio de logs:** `/tmp/mailquery-logs/remitente-exchange/M03/`.

## Suite completa

**Tabla: Corrida de la suite completa**

| Comando | Resumen |
|---|---|
| `python -B -m coverage run -m unittest discover -s tests -t .` | `Ran 1760 tests in 173.690s` · `OK (skipped=9)` |

- **Corrección de la revisión (I-01):** esa corrida imprimió `skipped=9`, pero la suite del árbol final da `Ran 1761 tests` · `OK (skipped=8)` con los 8 saltos de la línea base. No se reprodujo el salto extra, el diff no añade ningún `skipTest` ni `skipUnless` y no se identificó el caso, así que no se le atribuye a ningún grupo.

- El salto de más es el mismo caso SMOKE dependiente del buzón real ya visto en M01 y M02; el módulo SMOKE solo da los saltos de la línea base.

## Grupos solos

**Tabla: Grupos del milestone ejecutados solos**

| Comando | Resumen |
|---|---|
| `-k test_ol_16` | `Ran 12 tests` · `OK` |
| `-k test_ol_30` | `Ran 5 tests` · `OK` |
| `-k test_tc_01` | `Ran 11 tests` · `OK` |
| `-k test_tc_02` | `Ran 7 tests` · `OK` |
| `-k test_tc_03` | `Ran 2 tests` · `OK` |
| `-k doc_14` | `Ran 11 tests` · `OK` |
| `-k doc_15` | `Ran 13 tests` · `OK` |
| `-k test_ut_sr_` | `Ran 72 tests` · `OK` |

## Goldens

Ninguno creado ni cambiado: `git diff` contra `develop` no toca `tests/fixtures/expected/` ni `src/mailquery/backends/apple_mail.py`.

## Tests

**Tabla: Tests nuevos y cambiados**

| Caso | Estado | Criterio | Nota |
|---|---|---|---|
| `OL-16.10` | nuevo | CR-01 (CLI), CR-07 (CLI) | `search`, `new` y `show` dan `from.address`, `to[0].address` y `cc[0].address` de la cuenta A con el `name` intacto, exit 0 y sin warnings nuevos; con `CurrentUser` fallando, exit 0, dirección vacía y sin warnings. |
| `OL-16.11` | nuevo | CR-06 | `search --from <dirección de A>` devuelve el item y `search --group-by domain` lo cuenta en el dominio de A, no en el grupo vacío. |
| `OL-30.01` | cambiado | CR-09, R-04 | El barrido añade un escenario con un item de Enviados del usuario y comprueba que alcanza `Account.CurrentUser`, `Recipient.EntryID` y `NameSpace.CompareEntryIDs`, con 0 asignaciones y 0 mutaciones. |

## Espacios y alcance

- `git diff --check 28d592d` ⇒ sin salida.
- `git diff --stat 28d592d` ⇒ `tests/test_outlook.py` (+232/−60). Solo ese archivo; el doble no necesitó cambios.

## Cobertura

- `src/mailquery/backends/outlook.py`: 90.2 %; `outlook_com.py`: 81.6 % (ramas de Windows y `pywin32`).
- Proyecto completo: 91.7 %, por encima de `fail_under = 85`.

## Decisiones aplicadas y deuda

- **D-04:** los casos CLI viven en `OL-16` y el barrido sigue en `OL-30`.
- **R-02:** el escenario nuevo del barrido se construye sobre una copia de `item_matrix`, sin tocar sus items.
- **R-04:** el barrido ejerce la regla 2 y comprueba miembros ⊆ lista blanca, 0 asignaciones y 0 mutaciones.
- **SMOKE:** no se ejecuta ningún SMOKE de Outlook real en macOS; se anotan como saltados en `REGISTRO.md` al cerrar la fase 3.
- Deuda: ninguna.
