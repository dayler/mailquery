## 9. IDs retirados

Estos IDs ya no tienen test y no se reutilizan:

**Tabla: IDs retirados**

| ID | Qué cubría | Lo sustituye |
|---|---|---|
| UT-CLI-01, UT-CLI-02, UT-CLI-03 | `--version`: formato, sin efectos y combinaciones | UT-PL-03 |
| UT-CLI-06 | Ayudas | UT-ATC-09 |
| UT-CLI-07 | Formato del uid de `show` (uid entero) | UT-ATC-02, UT-ATC-03, UT-UID-02 |
| UT-ST-02.03, .04, .05 y .07; UT-ST-03 | Validación de uids enteros y hexadecimales en `state.json` | UT-ST-07, UT-ST-09 |
| UT-ST-04.02 | `new` con estado corrupto | — |
| TC-05.04, .05 y .06 | Paridad de forma de `mailboxes`, error y `doctor` | TC-05.01 y TC-05.03 |
| TC-06.04 | `requires-python` ≥ 3.11 | — |
| TC-07.05 | Exits en las recetas | — |
| DOC-05.05 | Recorrido de las siete ayudas | DOC-05.03 |
| UT-ATC-10.03 | Un plugin `attachments: "remote"` no podía materializar adjuntos (`unsupported`) | UT-RMT-01, UT-RMT-02, UT-RMT-03 |
| UT-SR-03.01, .02 y .03 | Acotamiento mínimo de `--text` (`E_UNBOUNDED_SCAN`, exit 4) sin filtro de fecha | `--since` obligatorio (RF-96); `UT-SR-03.04–.06` actualizados con `--since` |
| UT-SR-23.11 | `--text` con solo exclusiones y sin acotamiento daba `E_UNBOUNDED_SCAN` | `--since` obligatorio (RF-96); `UT-SR-23.12/.13` con `--since 2w` |
| UT-GRP-05.05 (caso `E_UNBOUNDED_SCAN`) | `--count --text` sin acotamiento daba `E_UNBOUNDED_SCAN` | `--since` obligatorio; el caso `E_SCAN_TOO_LARGE` del mismo ID sigue activo con `--since 1y` |
| OL-24.01 y .02 | `--to` / `--text` sin acotar daban `E_UNBOUNDED_SCAN` en Windows | `--since` obligatorio; `OL-24.03` pasa a un solo `E_SCAN_TOO_LARGE` nombrando `--text` y `--to` |
| UT-ST-06 (todos los casos) | Migración automática `schema: 1 → 2` de `state.json` | `UT-ST-07` y `UT-ST-09.09–.11` (validación `schema: 3`; cualquier otro `schema` falla con `E_STATE_CORRUPT`) |
| UT-BE-01 (todos los casos) | Selección del backend por sistema operativo (`win32` ⇒ Outlook; otro ⇒ Apple Mail) | `UT-PL-08` (descubrimiento por entry points y listado sin filtro por SO) y `UT-PL-03`/`UT-CLI-28` (`--version`/`doctor` sin backend nativo) |
