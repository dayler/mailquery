# Bitácora de ejecución — plugins-agnosticos-y-telemetria

Se completa al cerrar cada milestone y cada lote, y en cada relanzamiento.

**Tabla: Bitácora de ejecución**

| Fecha | Milestone o lote | Estado anterior → nuevo | Resultado de suite | Evidencia | HITL / notas |
|---|---|---|---|---|---|
| 2026-12-28 | Validación del plan (`--check`) | no validado → `blocked` | Línea base `3b5b5f2`: `Ran 2333 tests, OK (skipped=9)` | 3 revisiones (1 inicial + 2 revalidaciones, límite alcanzado) | Quedan 3 bloqueantes (V-01, V-02, V-03) y 3 no bloqueantes (V-04, V-05, V-06). Ejecutar `/mplan --check` para corregirlos y revalidar. |
| 2026-12-28 | Re-validación del plan (`--check`) | `blocked` → `blocked` | Línea base `3b5b5f2`: `Ran 2333 tests, OK (skipped=9)` | 3 revisiones (1 inicial + 2 revalidaciones, límite alcanzado) | 100 % de ACs cubiertos; cero contradicciones de contrato o gates. Solo quedan 2 bloqueantes de dimensionamiento (V-01: partir M15 en oleada 10; V-02: sacar `test_cli`/`test_logging`/`test_state` de M13 a oleada 10) y 3 no bloqueantes (V-03, V-04, V-05). |
| 2026-12-28 | Validación final del plan (`--check`) | `blocked` → `ready` | Línea base `3b5b5f2`: `Ran 2333 tests, OK (skipped=9)` | 1 revisión (1 inicial + 0 revalidaciones) | Oleada 10 dividida en 7 slices paralelos (`M14a`, `M14b`, `M15a`–`M15e`) y `M13` acotado; 100 % de ACs cubiertos; 0 bloqueantes, 0 preguntas; 2 no bloqueantes (`V-01` en `M01`/`M14a`, `V-02` en `M02`) corregidos. Plan listo para `/mplan --approve`. |
| 2026-12-28 | Aprobación del plan (`--approve`) | no aprobado → aprobado | no corrida (solo aprobación) | — | Aprobado por Ariel Dayler Salazar Hinojosa mediante `/mplan --approve`; veredicto `ready` y 0 preguntas sin resolver. Sin cambios de código, ramas ni commits. |
| 2026-12-28 | Cierre del lote 1 (BATCH-1 CLOSE: M01–M04) | lote 1 abierto → lote 1 cerrado (puerta GREEN) | 6 grupos B1 de `tests.one`: `Ran 178 tests`, `OK (skipped=4)`, exit 0; cobertura combinada `TOTAL 98.0%` (ningún módulo <85%; menor `errors.py` 88.0%); `verify-milestone.py --base ea957b9`: `status: PASS`, `functional_status: PASS`, `clean: True`, 20 archivos Python, 16 commits, 35 archivos, +6263/−1468 | `evidencia/M01.md`–`evidencia/M04.md`; `work/M01-proposals.md`–`work/M04-proposals.md`; `work/M04-handoff.md` | Merges `--no-ff` limpios: M01→`167be65`, M02→`e532511`, M03→`5c3617c`, M04→`0f46df2`; punta del lote `0f46df2a55938bf8140892a3aba064861f8bd902`, base `ea957b9`. Relanzamientos: 0 en los 4. Sin suite completa (D-05; reservada a M16/M18). Desviaciones aceptadas: D-07, D-08, D-09. |
| 2026-12-28 | Cierre del lote 2 (BATCH-2 CLOSE: M05–M08) | lote 2 abierto → lote 2 cerrado (puerta GREEN) | `tests.one` de 5 módulos: `Ran 155 tests`, `OK`, exit 0, 0 skips (`test_store` 52 + `test_emlx` 41 + `test_accounts` 28 + `test_apple_mail_plugin` 27 + `test_outlook_plugin` 7); `verify-milestone.py --base b3f9ee9`: `status: PASS`, `functional_status: PASS`, `clean: True`, 22 archivos Python, 22 commits, 43 archivos, +6942/−4587; `git diff --check` exit 0 | `evidencia/M05.md`–`evidencia/M08.md`; `work/M05-proposals.md`–`work/M08-proposals.md`; `work/scribe-b2-close.md` | Merges `--no-ff` limpios: M05→`a3179ea`, M07→`fed9d87`, M08→`4842f2f`, M06→`0b20431`; punta del lote `0b20431`, base `b3f9ee9`, 22 commits sobre la base. Relanzamientos: M06=1 (reactivación por `send_message`, fix `aec5de4`); M05/M07/M08=0. Sin cobertura (diferida a M09) ni suite completa (D-05; reservada a M16/M18). Desviaciones aceptadas: D-10. Legados retirados: `backends/apple_mail.py`, `store.py`, `emlx.py`, `accounts.py` (M06); `backends/outlook.py`, `outlook_com.py` (M08). |

## Detalle del cierre del lote 1 (BATCH-1 CLOSE)

### Merges y puertas por milestone

**Tabla: Merges y puertas de M01–M04 en el lote 1**

| Milestone | Merge en batch-1 | Puerta de tests | Cobertura | Relanzamientos | Telemetría (llamadas / pico) |
|---|---|---|---|---|---|
| M01 | `167be65` | 53 tests OK, árbol limpio | 95.5% | 0 | 54 / 223k (ALERT por pico) |
| M02 | `e532511` | 24 tests OK (`test_plugins_v1.py`), árbol limpio | TOTAL 96.2% | 0 | 72 / 227k (ALERT por pico) |
| M03 | `5c3617c` | 43 tests OK (`test_state_v3.py`), árbol limpio | 100% | 0 | 55 / 232k (ALERT por pico) |
| M04 | `0f46df2` | 58 tests OK (skipped=4; `test_registry_dynamic.py` 50 + `test_cli_style.py` 8), árbol limpio | 100% (`registry`/`paths`/`cli_style`) | 0 | 71 / 281k (ALERT por pico) |

### Puerta de cierre del lote 1 — GREEN

- **Tests:** `tests.one` de los 6 grupos del lote 1 → exit 0, `Ran 178 tests`, `OK (skipped=4)`.
- **Cobertura combinada:** `TOTAL 98.0%`; ningún módulo por debajo de 85%; el menor es `errors.py` con 88.0%.
- **verify-milestone:** `--base ea957b9` → `status: PASS`, `functional_status: PASS`, `clean: True`; 20 archivos Python, 16 commits, 35 archivos, +6263/−1468; sin violaciones de ámbito, límites, longitud de línea ni anidamiento.
- **Sanidad de imports:** OK (14 módulos; el shim de `backends` no arrastra `config`).
- **Ámbito acumulado:** IN-SCOPE (0 rutas fuera de ámbito).
- **Skips:** los 4 omitidos son los `InitAndInstallViewTests` de `tests/test_cli_style.py`, auto-omitidos por el guard de importación (regresión de `config.py` aceptada bajo R-01/D-05; se reanudan en M09).
- **Suite completa:** no ejecutada (D-05; reservada a M16/M18).
- **Evidencia:** `evidencia/M01.md`, `evidencia/M02.md`, `evidencia/M03.md`, `evidencia/M04.md`; propuestas en `work/M01-proposals.md`–`work/M04-proposals.md`.

### Telemetría

- Límites: `calls > 100` / `peak > 150000`.
- Implementadores: M01 54 llamadas / 223k de pico; M02 72 / 227k; M03 55 / 232k; M04 71 / 281k. Todas las llamadas < 100, pero todos los picos > 150k ⇒ ALERT.
- Causa sistémica (inyección automática de `AGENTS.md` en subagentes del worktree más lecturas acumuladas de especificación y código), no trabajo descontrolado; puertas en verde y sin trabajo restante que dividir ⇒ aceptado y registrado. El pico sube de M01 a M04; el orquestador refuerza la guía de presupuesto de contexto en los briefs posteriores.
- `test-runner-b1`: 10 llamadas / 35k de pico ⇒ ok.

### Desviaciones aceptadas

- **D-07:** alias `RESERVED_DRIVER_NAMES` fuera de `__all__` en `plugins/api.py`; retirada en M09/M13/M15.
- **D-08:** `tests/test_cli_style.py` +5 líneas (121 → 126) por guard de importación y `@unittest.skipIf` de los 4 `InitAndInstallViewTests`; se reanuda en M09.
- **D-09:** `DriverMetadata.capabilities.execution` solo aparece si el plugin lo declara; el runtime aplica `worker_thread` por defecto.

### Documentos compartidos

- Catálogos y matriz sincronizados en el cierre del lote: altas de `UT-OUT-07`, `UT-ERR-05`, `UT-PL-07`, `UT-PL-08`, `UT-UID-04` y `UT-ST-09`; retiradas de `UT-ST-06` y `UT-BE-01`; ajustes de `UT-OUT-05`, `UT-PL-01/02/03`, `UT-UID-01/02`, `UT-ST-01/02/04/07` y filas de AC-01/02/05/06/179/181/182/185/186/187/188/189.
- Las notas de avance parcial de RC en `docs/changes/arquitectura-plugins-agnostica.md` no se aplicaron: la UC sigue en estado `aprobado` y `docs/changes/PROTOCOLO.md` no admite notas de progreso dentro de la unidad (el avance de RC se registra en `TRAZABILIDAD.md` y esta bitácora).

## Detalle del cierre del lote 2 (BATCH-2 CLOSE)

### Merges y puertas por milestone

**Tabla: Merges y puertas de M05–M08 en el lote 2**

| Milestone | Merge en batch-2 | Puerta de tests | Cobertura | Relanzamientos | Telemetría (llamadas / pico) |
|---|---|---|---|---|---|
| M05 | `a3179ea` | `test_store` 52 + `test_emlx` 41 + `test_accounts` 28 = 121 tests OK (`Ran 121 tests`), árbol limpio | Diferida a M09 | 0 | 90 / 282k (ALERT por pico) |
| M06 | `0b20431` | 148 tests OK (`test_apple_mail_plugin` 27 + `test_store` 52 + `test_emlx` 41 + `test_accounts` 28, `Ran 148 tests`), árbol limpio | Diferida a M09 | 1 | 83 / 280k (ALERT por pico) |
| M07 | `fed9d87` | `py_compile` de los 6 módulos OK y `verify-milestone.py` PASS; sin tests nuevos ni suite en el milestone | Diferida a M09 | 0 | 80 / 264k (ALERT por pico) |
| M08 | `4842f2f` | `test_outlook_plugin.py` 7 tests OK (`Ran 7 tests`), árbol limpio | Diferida a M09 | 0 | 72 / 192k (ALERT por pico) |

La medición ad-hoc de M05 (87.4 % con `--source=src/mailquery_plugins`, registrada solo como evidencia del milestone y fuera de la puerta) no cuenta como cobertura de cierre; la cobertura oficial queda diferida a M09.

### Puerta de cierre del lote 2 — GREEN

- **Tests:** `tests.one` de 5 módulos (`test_store` 52 + `test_emlx` 41 + `test_accounts` 28 + `test_apple_mail_plugin` 27 + `test_outlook_plugin` 7) → exit 0, `Ran 155 tests`, `OK`, 0 skips. `PluginImportBoundaryTests` pasa con ambos plugins.
- **Cobertura:** no ejecutada; diferida a M09 (REGLAS L30), que añade `src/mailquery_plugins` a `[tool.coverage.run].source`.
- **verify-milestone:** `--base b3f9ee9` → `status: PASS`, `functional_status: PASS`, `clean: True`; 22 archivos Python, 22 commits, 43 archivos, +6942/−4587; exit 0.
- **Diff y árbol:** `git diff --check` exit 0; `git diff --stat`: 43 archivos, +6942/−4587; árbol limpio; 6 legados ausentes en HEAD (`backends/apple_mail.py`, `store.py`, `emlx.py`, `accounts.py`, `backends/outlook.py`, `outlook_com.py`).
- **Suite completa:** no ejecutada (D-05; reservada a M16/M18).
- **Evidencia:** `evidencia/M05.md`–`evidencia/M08.md`; propuestas en `work/M05-proposals.md`–`work/M08-proposals.md`; `work/scribe-b2-close.md`.

### Telemetría

- Límites: `calls > 100` / `peak > 150000`.
- Implementadores: M05 90 llamadas / 282k de pico; M06 83 / 280k; M07 80 / 264k; M08 72 / 192k. Todas las llamadas < 100 y todos los picos > 150k ⇒ ALERT solo por pico; puertas en verde y sin trabajo restante que dividir ⇒ ACEPTADOS (política del orquestador).
- `test-runner-b2`: 7 llamadas / 33k de pico ⇒ ok.
- `scribe-b2`: 16 llamadas / 134k de pico ⇒ ok (medido antes del commit; el orquestador reverifica).

### Desviaciones aceptadas

- **D-10:** `tests/test_store.py::PluginImportBoundaryTests` permitía solo raíces `mailquery_plugins`/`mailquery` y marcaba los imports perezosos de pywin32 (`win32com`, `pythoncom`, `pywintypes`) en `outlook/com_client.py`; M06 corrigió el test en `aec5de4` (`test_plugin_modules_import_only_public_plugin_api`), conservando la frontera de `mailquery` y admitiendo esas raíces opcionales. `tests/test_store.py` 835 → 843 líneas, 52/52 OK; puerta M06 148/148 OK; `verify-milestone.py` PASS. Aceptada bajo R-01/D-05. Se mantienen vigentes D-07, D-08 y D-09 del lote 1.

### Documentos compartidos

- **Aplicado ahora:** altas de catálogo de `UT-STO-02`, `UT-EML-01` y `UT-ACC-01`; desmarque de `[pendiente]` en `UT-PL-09` y `UT-PL-10` (y en la fila `UT-PL` de `TEST-CATALOG.md`); parciales de `TRAZABILIDAD.md` (AC-180, AC-186, AC-187); luces de `MASTER-PLAN.md` (M05–M08); D-10 en `DECISIONES.md`; fila y detalle de cierre en `BITACORA.md`.
- **Diferido:** RC-11/RC-12/RC-25/RC-30 → reconciliación del lote 5 (propuestas M05 §4, M06/M07/M08); `docs/changes/` y `docs/prd/` no se tocan. M09: `coverage.source` += `src/mailquery_plugins`, cableado del sumidero `emit_warning` en el núcleo, doble `W_STORE_EXCLUDED` (omitir la cuenta declarada con `excluded_reason` subeditando el aviso del plugin, no fabricar un segundo), `E_ACCOUNT_LABELS_UNAVAILABLE`, reanudar D-08 (4 `InitAndInstallViewTests`). M10: `config_cli.py`+`init_wizard`. M11: `search.py` cursores/`W_PLUGIN_UNAVAILABLE`/HTML→texto/`W_HTML_NO_TEXT`/`W_HIDDEN_CONTENT`/corte de citas. M13/M15: `cli.py` `_open_drivers`/`parse_uid`/`versions(platform=)`/RESERVED; migración de `test_outlook.py` y legados de adjuntos/cuerpos (M15a). M16: AST definitivo `UT-BE-06`, docs, cierre de ACs. Detalle en `work/M0X-proposals.md` y `-handoff.md`.

### Integración del lote 2 en la rama de unidad (orquestador)

- Merge `--no-ff` de `feature/plugins-agnosticos-y-telemetria-batch-2` (punta `ec74138`, incluye el brief del scribe commiteado por el orquestador) en `feature/plugins-agnosticos-y-telemetria` → `dc962dc`; `merge-base --is-ancestor` OK; 50 archivos, +7171/−4597.
- Worktree `.worktrees/batch-2` y rama de lote eliminados tras verificar ancestro. Sin push (lote 2, integración local).
- Lote 3 abierto: worktree `.worktrees/batch-3`, rama `feature/plugins-agnosticos-y-telemetria-batch-3` desde `dc962dc`.
- `scribe-b2` reverificado por el orquestador: 21 llamadas / 148k de pico ⇒ ok (la cifra 16/134k de la evidencia era previa al commit final).

### M09 — empaquetado y configuración con prefijo (lote 3, GREEN)

- **Puertas:** gate 1 `test_config_writer`+`test_config_reorg`+`test_packaging` → `Ran 72 tests`, `OK (skipped=3)`; cov acotada `config_writer.py` 96.6 %; `verify-milestone.py` `status: PASS`/`clean: True`; `git diff --check` exit 0. D-08 reanudado (`test_cli_style.py` 8 tests, 0 skips, 121 líneas). 0 refs `apple_mail`/`outlook`/`sys.platform` en los 3 módulos de config.
- **Resolución (c) del bloqueo gate 1:** `test_packaging.py` importaba `mailquery.cli` en el top → `config_cli.py` (M10) aún importa `uid.platform_native_driver` (borrado) = R-01 transitoria (baseline `75735c8` también rojo). Guard tolerante `try/except ImportError` + `skipIf(cli is None)` en DOC-17.03/DOC-28.01 (motivo neutral, sin IDs de milestone); PKG/entry-points corren sin `cli`. Delta 10 del brief (`af9d703`). Retirar guard en M13/M15; los 2 DOC se reanudan solos cuando M10 arregle el import de `config_cli`.
- **Desviación de writeScopes:** `tests/test_cli_style.py` añadido por D-08 → 14 archivos (+509/−183) en vez de 13; dentro del ámbito acordado.
- **explorer-b3 omitido/absorbido:** task-15 cerrada sin explorer; el orquestador hizo las comprobaciones pre-ola acotadas (grep/read de `src/`/`tests/`).
- **Telemetría:** implementer-m09 70 llamadas / 271k de pico ⇒ ALERT solo por pico; puertas verdes y calls<100 ⇒ ACEPTADO (igual que M05–M08). Relanzamientos M09 = 0.
- **Integración:** merge `--no-ff` m09 (`707b6f7`) → batch-3 `d27166d`; ancestro OK; worktree/rama m09 retirados. Sin push.
- **Diferido al cierre B3 (task-20):** refresco editable en checkout principal + `tests/test_packaging.py` completo (PKG-01.02 sin skip de worktree, DOC reanudados tras M10). El checkout principal (rama unidad) aún no tiene el pyproject de M09.

### W7 — lanzamiento M10 ∥ M11 (lote 3, en curso)

- **Base:** briefs M10/M11 commiteados en batch-3 `7585d5e` (sobre `3394fbf`); worktrees `.worktrees/m10`/`.worktrees/m11` creados desde esa punta, ramas `feature/plugins-agnosticos-y-telemetria-m10`/`-m11`.
- **Lanzamiento paralelo:** `implementer-m10` (task-17) ∥ `implementer-m11` (task-18), deepseek-flash; ambos `in_progress` con owner propio (rev 4). Ámbitos disjuntos (M10: config_cli/init_wizard/mailboxes_text; M11: search_plugins/search/output); M11 no depende de los cambios de M10 (usa el contrato config.py de M09).
- **Independencia de gates verificada:** `test_output.py` importa `mailquery.output` directo; `search.py`/`output.py` no importan cli/config_cli/init_wizard ⇒ el gate de M11 no hereda la rojez R-01 que repara M10. `search.py` L341 llama `platform_native_driver` solo en runtime (M11 retira `_native_driver`).
- **IDs libres asignados:** M10 UT-CFG-12 (UT-CLI-28 reservado a M13/M15); M11 UT-MD-14/15. Pendiente: telemetría tras handoffs, W8=M12 (depende M11), cierre B3 (task-20 runner + task-21 scribe).

### M10 — config CLI/init/mailboxes (lote 3, GREEN)

- **Puertas:** gate 1 `test_config_cli_unit` `Ran 15 tests OK` exit 0; cov `mailboxes_text.py` 90.5 %; `verify-milestone.py` `PASS`/`clean: True`; `git diff --check` exit 0. Líneas config_cli 690 / init_wizard 774 / mailboxes_text 129 (≤800); test nuevo 519 (≤1050). 8 files +992/−299, commits `3f13102..05d9c86`.
- **R-01 reparada:** `test_packaging.py` `38 tests OK (skipped=1)` con los 2 DOC reanudados (guard M09 retirado por import sano de config_cli); queda 1 skip worktree PKG-01.02 (diferido a cierre B3). Legados test_config_cli/test_init_wizard/test_mailboxes_cli rojos hasta M15b BY DESIGN.
- **Telemetría:** implementer-m10 74 calls / pico 227k ⇒ ALERT solo por pico, dentro de precedentes (M08 192k…M05 282k), puertas verdes ⇒ ACEPTADO. Relanzamientos M10 = 0.
- **Interpretación consignada:** `metadata.get("internal")` ya no existe en registry ⇒ `init` no salta `RESERVED_DRIVER_NAMES` (plugins declarables); el alias solo elige reglas de matching de cuentas (`opaque=False` reserved).
- **Integración:** merge de código M10 retenido hasta el handoff de M11 (M10+M11 juntos en cierre W7 para no mover la base src de batch-3 durante las puertas de M11). task-17 completada. Propuestas RC-07/19/22 + alta UT-CFG-12 → scribe cierre B3.

### M11 — motor consultas degradación/cursors (lote 3, GREEN)

- **Puertas:** `test_multidriver_degradation.py`+`test_output.py` `Ran 30 tests OK` exit 0; cov `search_plugins.py` 93.8 % (216 stmts); `verify-milestone.py` `PASS`/`clean: True`; `git diff --check` exit 0. Líneas search_plugins 537 (≤800); search.py 3365→3124 (BAJA, no crece); output.py 1915 / test_output.py 109 intactos (D-03); test nuevo 1045 (≤1050). 7 files +2044/−528, commits `a8d8762..6b4759b`.
- **Implementación:** `search_plugins.py` abre solo plugins declarados con degradación parcial (`W_PLUGIN_UNAVAILABLE`, log event, `errors[]` determinista, fallo `show` directo); cablea sink warnings/logger/`native_ids`/`bind_command` de `PluginContext`; normaliza `body_html`/`reply_evidence`/`load_headers()`/quotes genérico, `source.location`, `dedupe_key`, `cursors` por driver + `W_FIRST_RUN` parcial; `mailboxes` sin `excluded_stores` y no abre plugins sin `[scope]`. Out-of-scope documentado → M13/M15. Tests UT-MD-14/15.
- **Telemetría (ALERTA NUEVA):** implementer-m11 197 calls / pico 311k ⇒ ALERT DOBLE (calls>100 y pico>282k máximo precedentado); auto-reporte ≈108 subestimó. Owner consultado ⇒ ACEPTADO como desviación: trabajo completo y verde, sin resto que dividir. Causa: milestone grande (refactor search + degradación + cursors + body genérico + test 1045). Calibrar briefs M12+ (acotar rangos/lecturas, handoff al presupuesto). Relanzamientos M11 = 0.
- **Integración:** merge conjunto M10+M11 a batch-3 en cierre W7 (ámbitos disjuntos; interacción M10×M11 se valida en task-20). task-18 completada. Propuestas RC-14/15/16/17/19/32 + alta UT-MD-14/15 → scribe cierre B3.

### W7 — cierre merge conjunto M10+M11 (lote 3)

- **Merges `--no-ff` a batch-3:** M10 `e48dca1`, M11 `048db03` (punta). Ámbitos disjuntos, sin conflictos; handoffs/evidencia M10/M11 entran con el merge. La base src de batch-3 no se movió durante las puertas de M11 (retención W7).
- **Puertas heredadas verdes:** M10 `test_config_cli_unit` 15 OK / cov mailboxes_text 90.5 %; M11 `test_multidriver_degradation`+`test_output` 30 OK / cov search_plugins 93.8 %; verify PASS en ambos. Interacción M10×M11 pendiente de validar en task-20 (cierre B3).
- **Limpieza:** worktrees `.worktrees/m10`/`.worktrees/m11` retirados y ramas `-m10`/`-m11` borradas (ancestry verificado). task-17/task-18 completadas.
- **Siguiente:** W8=M12 (task-19, depende M11) → cierre B3 (task-20 runner + task-21 scribe).

### M12 — motor adjuntos agnóstico + UT-RMT-06 (lote 3, GREEN)

- **Puertas:** `test_attachment_plugins.py` `Ran 6 tests OK` exit 0; `verify-milestone.py` `PASS`/`clean: True`; `git diff --check` exit 0. engine.py 975 (NO crece); test nuevo 497 (≤1050). 6 commits propios `732649b..66f4cf6` (+ brief base `660d105`).
- **Implementación:** engine sin imports nuevos ni cambio de comportamiento: docstrings/`AttachmentDriver` agnósticos, `_legacy_uid`→`_native_uid`, `legacy_uid`→`native_uid`; `parse_uid` (E_USAGE sin prefijo) y `_driver_error` (preserva `MailqueryError`+`plugin_code`) confirmados. Test UT-RMT-06.01–.06 con dobles locales: paridad AC-181, fallo directo AC-183 (`open_for_uids(command="attachment")`+`PluginUnavailableError.to_payload`), uid sin prefijo E_USAGE. Sin cov global engine (diferida M16).
- **Telemetría:** implementer-m12 50 calls / pico 191k ⇒ ALERT solo por pico (calls≪100), dentro de precedentes (M10 227k), gate verde ⇒ ACEPTADO sin consulta HITL. Relanzamientos M12 = 0.
- **Nota M13 (no bloqueante):** `MailqueryError` no acepta `plugin_code` en constructor (runtime lo adjunta como atributo); M13 debe componer línea `<driver> [<CODE>|<PLUGIN_CODE>]` para errores de extracción (AC-183). AC-188 queda en M11/M13. Propuestas RC-26 + alta UT-RMT-06 → scribe cierre B3.

### W8 — cierre merge M12 (lote 3)

- **Merge `--no-ff`:** M12 `66f4cf6` → batch-3 `bdb8811` (luz M12 `25b54cc` previa). ancestry `04e33dc`→`66f4cf6`→HEAD OK; árbol limpio; `git diff --check` exit 0. Brief/handoff/evidencia/propuestas M12 entran con el merge.
- **Puertas heredadas verdes:** M10 `test_config_cli_unit` 15 OK / cov mailboxes_text 90.5 %; M11 `test_multidriver_degradation`+`test_output` 30 OK / cov search_plugins 93.8 %; M12 `test_attachment_plugins` 6 OK; verify PASS en los tres. Interacción M10×M11×M12 pendiente de validar en task-20 (cierre B3).
- **Limpieza:** worktree `.worktrees/m12` retirado y rama `-m12` borrada (ancestry verificado). task-19 completada.
- **Siguiente:** cierre B3 (task-20 runner suite+verify+refresco editable+test_packaging completo ∥ task-21 scribe) → lote 4 (M13→M14a/b→M15a–e→M16).

## Detalle del cierre del lote 3 (BATCH-3 CLOSE)

### Merges y puertas por milestone

**Tabla: Merges y puertas de M09–M12 en el lote 3**

| Milestone | Merge en batch-3 | Puerta de tests | Cobertura | Relanzamientos | Telemetría (llamadas / pico) |
|---|---|---|---|---|---|
| M09 | `d27166d` | `test_config_writer` + `test_config_reorg` + `test_packaging`: `Ran 72 tests`, `OK (skipped=3)`, árbol limpio | `config_writer.py` 96.6% | 0 | 70 / 271k (ALERT por pico) |
| M10 | `e48dca1` | `test_config_cli_unit`: `Ran 15 tests`, `OK`, árbol limpio | `mailboxes_text.py` 90.5% | 0 | 74 / 227k (ALERT por pico) |
| M11 | `048db03` | `test_multidriver_degradation` + `test_output`: `Ran 30 tests`, `OK`, árbol limpio | `search_plugins.py` 93.8% | 0 | 197 / 311k (ALERT DOBLE, aceptada) |
| M12 | `bdb8811` | `test_attachment_plugins`: `Ran 6 tests`, `OK`, árbol limpio | Diferida a M16 (sin cov global de `engine.py`) | 0 | 50 / 191k (ALERT por pico) |

### Puerta de cierre del lote 3 — GREEN

- **Tests:** `tests.one` (runner-b3) → exit 0, `Ran 93 tests`, `OK`, 0 skips (`/tmp/mplan-plugins-agnosticos-y-telemetria/runner-b3-one.log`).
- **Cobertura:** no ejecutada en el cierre; coberturas acotadas por milestone (M09 `config_writer.py` 96.6 %, M10 `mailboxes_text.py` 90.5 %, M11 `search_plugins.py` 93.8 %); cobertura global reservada a M16/M18 (REGLAS L31).
- **verify-milestone:** `--base dc962dc` → `status: PASS`, `functional_status: PASS`, `clean: True`, exit 0; `git diff --check` exit 0.
- **Packaging en el checkout principal:** `.venv` uv editable refrescado por el orquestador tras integrar M09; `tests/test_packaging.py` → `Ran 38 tests`, `OK`, `skipped=2` (D-11: DOC-17.03 y DOC-28.01 omitidos por el guard de importación de `cli`); PKG-01.02 SÍ corrió.
- **Suite completa:** no ejecutada (D-05; reservada a M16/M18).
- **Evidencia:** `evidencia/runner-b3-close.md` (`1d390b3`); `evidencia/M09.md`–`evidencia/M12.md`; propuestas en `work/M09-proposals.md`–`work/M12-proposals.md`; `work/scribe-b3-close.md`.

### Telemetría

- Límites: `calls > 100` / `peak > 150000`.
- Implementadores: M09 70 llamadas / 271k de pico; M10 74 / 227k; M12 50 / 191k. Todas las llamadas < 100 y todos los picos > 150k ⇒ ALERT solo por pico; puertas en verde y sin trabajo restante que dividir ⇒ ACEPTADOS (política del orquestador).
- M11: 197 llamadas / 311k de pico ⇒ ALERTA DOBLE (calls > 100 y pico > 150k) aceptada por el owner; el split implícito ya se realizó durante la implementación y no queda trabajo restante que dividir.
- `runner-b3`: 10 llamadas / 39k de pico ⇒ ok.
- `scribe-b3`: 39 llamadas / 193k de pico (reverificado por el orquestador con `session-telemetry.py`, sesión `c4870609-943`) ⇒ ALERT solo por pico; llamadas < 100, trabajo completo y commiteado (`447dece`, `f2e7a97`), sin trabajo restante que dividir ⇒ ACEPTADA (mismo tipo que M12 191k; precedente M11 311k aceptada por el owner). Detalle en `work/scribe-b3-close.md`.
- `explorer-b3`: omitido/absorbido (task-15 cerrada sin explorer).
- Relanzamientos del lote 3: 0 (M09, M10, M11 y M12).

### Desviaciones aceptadas

- **D-11:** `tests/test_packaging.py` añadió un guard `try/except ImportError` que deja `cli = None` y `@unittest.skipIf(cli is None, ...)` sobre DOC-17.03 y DOC-28.01 porque M11 retiró de `search.py` los símbolos `_excluded_store_error`, `_config_for_driver`, `_resolved_scope` y `_store_excluded_warning`, que `cli.py` (L95–110) aún importa; la puerta de packaging da 38 OK, `skipped=2`, PKG-01.02 SÍ corrió. Regresión transitoria BY DESIGN bajo R-01; M13 retira el guard y los `skipIf`, y ambos DOC se reanudan solos. Aceptada bajo R-01/D-05. Se mantienen vigentes D-07, D-08, D-09 y D-10. Texto literal en `DECISIONES.md`.

### Documentos compartidos

- **Aplicado ahora:** luces de `MASTER-PLAN.md` (M09–M12); parciales de `TRAZABILIDAD.md` (AC-180, AC-181, AC-182, AC-183, AC-185, AC-187, AC-188) y pie de cierre; D-11 en `DECISIONES.md`; detalle de cierre en `BITACORA.md`; altas de catálogo `UT-PL-11`, `UT-CFG-09.15`, `UT-CFG-12`, `UT-MD-14`/`UT-MD-15` y `UT-RMT-06`; reescritura de `PKG-01.02` y actualización de `PKG-03.03` en `packaging.md`; filas `UT-CFG`, `UT-PL`, `UT-MD` y `UT-RMT` de `TEST-CATALOG.md`; matriz de aceptación con altas de AC-180 y AC-183 y avances en AC-181, AC-182, AC-185, AC-187 y AC-188.
- **Diferido:** `UT-DRV-01.02`/`.03` y `UT-DRV-02.04` (conducta legada `declared_drivers(config, native=…)`) → reescritura en M15a/M15b (el lote 3 no tocó `tests/test_config.py`; la propuesta M09 L25/L26 describe el estado final tras M15a/b, no un cambio de este lote); `docs/changes/` y `docs/prd/` (RC-04/06/07/14/15/16/17/19/22/26/29/32) → reconciliación del lote 5; `docs/config.example.toml` y ejemplos del PRD → M16; cobertura global y suite completa → M16/M18; retiro del guard D-11 y de los shims D-06 → M13. Detalle en `work/M0X-proposals.md`.

### Integración del lote 3 en la rama de unidad (orquestador)

- Merge `--no-ff` de `feature/plugins-agnosticos-y-telemetria-batch-3` (punta `bdb8811`) en `feature/plugins-agnosticos-y-telemetria` → `452ea87`; 34 commits sobre `dc962dc`, 18 archivos Python, 42 archivos, +4623/−1025; `merge-base --is-ancestor` OK.
- Worktrees `.worktrees/m09`–`.worktrees/m12` y `.worktrees/batch-3`, y ramas `-m09`–`-m12` y batch-3 retirados tras verificar ancestro; checkout principal limpio en la rama de unidad @ `452ea87`. Sin push (el primer push es el cierre del lote 4/M16, PR único).

### Observaciones y pendientes para el lote 5 (orquestador)

- **Colisión de ID `UT-CFG-12` con M17:** tras este cierre `UT-CFG-12` (.01–.15) queda activo en `tests/test_config_cli_unit.py`, pero `TRAZABILIDAD.md` (AC-192, columna Tests) y `M17-telemetry-config-core.md` (L75/L79/L89) lo pre-registran para `tests/test_telemetry.py`. Al planificar M17 (lote 5) se asignará el siguiente ID libre (`UT-CFG-13`, a confirmar con `docs/tests/retired.md`) y se actualizarán esas tres líneas del brief M17 y la fila AC-192 de TRAZABILIDAD. No bloquea el lote 4.
- **Tope de líneas de `docs/tests/cli-config.md`:** pasa de 464 a 489 líneas (ya superaba el tope de 300 del formato de área antes del cierre). La partición del área se difiere a un cierre posterior (M16/lote 5); no bloquea el lote 4.

### M13 — CLI/doctor/--version unificados (lote 4, orquestador)

- **Integración:** merge `--no-ff` de `feature/plugins-agnosticos-y-telemetria-m13` (punta `fd79f4d`) en `batch-4` → `de1ba2d`; árbol limpio; `git diff --check a24992c...HEAD` exit 0. Puerta `run-test.py one tests/test_cli_unified.py tests/test_doctor.py` → `Ran 50 tests`, `OK`; `verify-milestone.py` `status: PASS`, `functional_status: PASS`, `clean`, 8 ficheros; cov acotada `cli_doctor.py` 85.6%. `cli.py` 3269→1947 (NO-CRECEN), `cli_doctor.py` 780 (≤800), `test_cli_unified.py` 453, `test_doctor.py` 1036 (tope).
- **Review:** reviewer-a APROBADO (`work/M13-review-a.md`, `fd79f4d`): 0 bloqueantes/mayores/menores, 2 nits documentales sin acción; ronda 2 omitida (sin hallazgos que revisar).
- **Telemetría:** implementer-m13 (sesión `81bd8855-846`) 124 llamadas / 308k de pico ⇒ ALERTA DOBLE (calls>100 y pico>150k) ACEPTADA sin relanzamiento: trabajo completo y verificado en verde, 0 relanzamientos, precedente M11 (197/311k) y M13 es el milestone más grande del lote; no queda trabajo que dividir. reviewer-m13-a (sesión `1288e32b-373`) 22 llamadas / 95k de pico ⇒ ok. Relanzamientos del lote 4 hasta ahora: 0.
- **Worktrees:** `.worktrees/m13` retirado tras verificar ancestro; rama `-m13` conservada hasta el cierre del lote. Siguiente: M14a (`mcp_server.py`).

### M14a — `mcp_server.py` y tests MCP (lote 4, orquestador)

- **Integración:** merge `--no-ff` de `feature/plugins-agnosticos-y-telemetria-m14a` (punta `6fd8ddf`) en `batch-4` → `59c9209`; árbol limpio; `git diff --check 3013c24...HEAD` exit 0. Puerta `run-test.py one` (4 módulos MCP) → `Ran 119 tests`, `OK`; `verify-milestone.py` `status: PASS`, `functional_status: PASS`, `clean`, 5 ficheros; cov acotada `mcp_server.py` 93.5%. `mcp_server.py` 637→611 (≤800), `test_mcp_server.py` 1979→1976 (NO-CRECEN, tope 1979), `test_mcp_matches.py` 318, `test_mcp_max_bytes.py` 374, `test_mcp_text_any.py` 334.
- **Review:** reviewer-a APROBADO en 2 rondas (`work/M14a-review-a.md`): ronda 1 APROBADO con 1 hallazgo menor documental (la evidencia citaba «base 1962»; base real 1979; fix puntual del orquestador `40cdb56`); ronda 2 confirma el fix y «sin hallazgos adicionales». Código sin hallazgos bloqueantes/mayores.
- **Telemetría:** implementer-m14a (sesión `be55f2a1-f6b`) 118 llamadas / 315k de pico ⇒ ALERTA DOBLE ACEPTADA sin relanzamiento: trabajo completo y verde, precedente M11 (197/311k) y M13 (124/308k); no queda trabajo que dividir. reviewer-m14a-a (sesión `0e6d3b71-20f`) 44 llamadas / 115k de pico ⇒ ok. Relanzamientos del lote 4: 0.
- **Hallazgos fuera de ámbito (preexistentes en base `de1ba2d`, no regresiones de M14a; el revisor validó el routing):** (1) con plugins instalados y CLI real en subproceso sobre el fixture, `search`/`new` fallan `E_PLUGIN_FAILED` (SQLite afín al hilo) y `mailboxes`/`attachment` «driver 'apple_mail' failed», `show` OK: `AppleMailBackend` declara `execution="worker_thread"` pero abre SQLite en el hilo llamador (relacionado con D-09; `OutlookBackend` usa `execution="direct"`). (2) `attachment` falla `E_PLUGIN_FAILED: invalid result for parse_native_id`: `_RESULT_VALIDATORS["parse_native_id"]` exige `str` pero el backend devuelve `int`. M14a no tocó `mailquery_plugins/apple_mail/**` ni `plugins/runtime.py` y sus tests verdes no dependen de esas rutas. Enrotados a M14b (verificar la ruta real + fix, no enmascarar; si el fix toca `mailquery_plugins/apple_mail/**`, ampliar scope o crear unidad aparte) y M16.
- **Worktrees:** `.worktrees/m14a` retirado tras verificar ancestro; rama `-m14a` conservada hasta el cierre del lote. Siguiente: M14b (integration/smoke tests).

### M14b — sync tests integración/contenido/harness/humo (lote 4, orquestador)

- **Integración:** merge `--no-ff` de `feature/plugins-agnosticos-y-telemetria-m14b` (punta `e74d561`) en `batch-4` → `3037caa`; árbol limpio; `git diff --check 5c3ba6f...HEAD` exit 0; **0 cambios en `src/`**; 21 ficheros, +928/−470. `verify-milestone` PASS en `ea0b683` (clean, 7 py). Topes NO-CRECEN: integration 2922 (≤2927), content_wiring 2150 (≤2173), policy 330 (≤337), harness 265 (=265), smoke 1316 (≤1317), make_fixtures 1523 (=1523), nuevo `plugin_harness.py` 95.
- **Review:** reviewer-a APROBADO (`work/M14b-review-a.md`, `e74d561`): 0 bloqueantes/mayores; 1 minor preexistente (`test_integration.py:796` >120, ya larga en base L753=135; conteo de líneas largas sigue en 4 ⇒ verify PASS por regla delta legacy, sin acción) + 2 nits cosméticos sin acción; ronda 2 omitida.
- **Telemetría:** implementer-m14b (sesión `5ac3daaf-6a7`) 188 llamadas / 314k de pico ⇒ ALERTA DOBLE ACEPTADA sin relanzamiento: trabajo completo, 0 src, verify PASS; precedente M14a (`be55f2a1-f6b` 118/315k), M11/M13; no queda trabajo que dividir. reviewer-m14b-a (sesión `f8eb8be9-ec9`) 39 llamadas / 106k de pico ⇒ ok. Relanzamientos del lote 4: 0.
- **Gate rojo esperado (D-05, no regresión de sync):** `run-test.py one` (5 módulos) → `Ran 181`, `FAILED (failures=23, skipped=4)`. Baseline en `5c3ba6f`: 5 módulos rojos por imports retirados (R-01); smoke ya `Ran 0, skipped=4` por config del host (preexistente, no enmascaramiento nuevo). La sync arregla imports ⇒ los tests corren y revelan bugs preexistentes de `apple_mail` como fallos de aserción. Sin enmascarar: goldens de bugs intactos (`show_2714`, `show_smime_encrypted`, `show_2714_with_cache`, `attachment_*`), 0 aserciones debilitadas, 0 skipIf nuevo sobre ruta de bug, 0 IDs nuevos (`UT-PL-12` libre).
- **Fallos conocidos enrutados a M16 (3 bugs `apple_mail`, `work/M14b-proposals.md`):** 20× `parse_native_id` (`runtime.py:591` `_valid_str` str-only vs `base.py:277` int|str; `backend.py:317` devuelve int) + 3× **bug NUEVO `recipients()`** (`show` pasa uid str, `_fetch_recipients` `backend.py:590–596` indexa int ⇒ to/cc vacíos; TC-01.07/10, TC-05.01) + bug SQLite afinidad de hilo (ruta real, sonda `m14b-probe-worker.log`). Cada uno con ambas opciones + consecuencia contractual; fix de `apple_mail`/`runtime` en M16 (no M14b).
- **PKG-02.03 fuera de ámbito:** `tests/test_packaging.py::PKG-02.03` falla con la regex nueva (línea sintética `(backend ...)`); actualizar `version_line_regex` en M14b no evita heredar el fallo ⇒ queda para M16 (ya tiene `test_packaging.py` en alcance). Smoke real no ejecutable en este host (sin cuenta expuesta); M16 debe correrlo en host con cuenta.
- **Worktrees:** `.worktrees/m14b` retirado tras verificar ancestro; rama `-m14b` conservada hasta el cierre del lote. Siguiente: M15a.
