# Brief — scribe-b2 (doc-sync del cierre de lote 2)

Rol: scribe serializado del orquestador. Solo documentos. NO código/tests, NO suites/cobertura, NO merge/push.

## Entorno
- workdir: `/Users/dayler/dev/github/mailquery/.worktrees/batch-2` (nunca prefijar `cd`; usar `workdir`).
- rama: `feature/plugins-agnosticos-y-telemetria-batch-2`; punta `0b20431`; base de lote `b3f9ee9`.
- log dir: `/tmp/mplan-plugins-agnosticos-y-telemetria` (solo para salida larga; no corres suites).
- AGENTS.md del worktree ya auto-cargado. Lee `REGLAS.md` y este brief completos; luego solo los rangos citados. Reubica rangos obsoletos por heading.

## Lectura (≤300 completo; si no, rangos ≤200)
- `docs/plan/plugins-agnosticos-y-telemetria/REGLAS.md` (63) y este brief.
- `TRAZABILIDAD.md` (26), `DECISIONES.md` (46), `BITACORA.md` (55; espejo del detalle de lote 1 L15–55).
- `MASTER-PLAN.md` L25–40 (luces) y L148–161 (lotes).
- `work/M05-proposals.md` (96; §1–3, §5–6), `work/M06-proposals.md` (33), `work/M07-proposals.md`, `work/M08-proposals.md`.
- `docs/tests/TEST-CATALOG.md` L1–64 + sección de IDs libres/`retired.md` si existe.
- `docs/tests/state-backends.md`: localizar heading `UT-STO` y el final; leer rangos para insertar.
- `docs/tests/plugins.md` L205–235; `docs/tests/acceptance-matrix.md` L180–200; `docs/tests/retired.md` si existe.

## Write scope (exacto)
`docs/plan/plugins-agnosticos-y-telemetria/{MASTER-PLAN,TRAZABILIDAD,BITACORA,DECISIONES}.md`, `docs/plan/plugins-agnosticos-y-telemetria/work/scribe-b2-close.md` (evidencia nueva), `docs/tests/{TEST-CATALOG,state-backends,plugins,acceptance-matrix}.md`.
EXCLUYE: `docs/changes/`, `docs/prd/`, `src/`, `scripts/`, `tests/`, briefs/evidencia M0X. La reconciliación RC es del lote 5: NO toques `docs/changes`.

## Regla de idioma y citas (CRÍTICA)
- Docs en español. Toda tabla/figura lleva línea `**Tabla: …**` encima (en el mismo cambio).
- `docs/plan/*` (TRAZABILIDAD, BITACORA, DECISIONES, MASTER-PLAN): pueden citar IDs de milestone (M05…), AC/RF.
- `docs/tests/*` (TEST-CATALOG, state-backends, plugins, acceptance-matrix): NUNCA citan IDs de milestone ni el plan; solo RF/AC del PRD/UC e IDs de caso de test. Los parciales de la matriz se anotan con IDs de test, no con «M05»/«M16». Nada fuera de `docs/plan/` cita el plan.

## Cambios
A. MASTER-PLAN L33–36: M05/M06/M07/M08 `⚪` → `✅`.
B. TRAZABILIDAD (plan; sí cita milestones):
   - AC-180 (L8): `⚪` → `🟡` parcial (M05, M06, M07, M08). Tests: añadir `UT-STO-02`, `UT-EML-01`, `UT-ACC-01`, `UT-PL-09`, `UT-PL-10`; conservar `UT-BE-06`, `PKG-01`, `UT-PL-08`. Nota: entry points en M09; cierre en M15a/M16.
   - AC-186 (L14): parcial (M01, M02) → añadir M05 (mapeo de fallos de store a `PluginError`), M06, M08.
   - AC-187 (L15): parcial (M01, M02) → añadir M05, M06, M07, M08; sustituir nombres de test bare `test_apple_mail_plugin`/`test_outlook_plugin` por `UT-PL-09`, `UT-PL-10` (+ `UT-EML-01`, `UT-ACC-01`).
   - AC-181 (L9) y AC-179 (L7): solo si M05–M08 aportan tests nuevos de esos AC (no es el caso); si no, dejar.
   - Nota de pie (L26): añadir frase de cierre de lote 2 (M05–M08 integrados en batch-2; parciales AC-180/186/187; ningún AC cierra en lote 2).
C. DECISIONES: nueva sección `## Desviaciones aceptadas en el lote 2` tras D-09 (L35), antes de `## Riesgos` (L37). Añadir D-10 (texto abajo). NO tocar D-01…D-09.
D. BITACORA: fila de cierre de lote 2 tras L13 (columnas: Fecha | Milestone o lote | Estado anterior → nuevo | Resultado de suite | Evidencia | HITL / notas) + sección `## Detalle del cierre del lote 2 (BATCH-2 CLOSE)` espejo de la de lote 1 (subsecciones: Merges y puertas por milestone [con `**Tabla:**`], Puerta de cierre GREEN, Telemetría, Desviaciones aceptadas, Documentos compartidos). Fecha: la convención de las filas de cierre existentes (2026-12-28).
E. TEST-CATALOG: quitar `([pendiente])` de la fila UT-PL (L45). Añadir familias `UT-EML` (`tests/test_emlx.py`) y `UT-ACC` (`tests/test_accounts.py`) → `state-backends.md`, siguiendo la convención de filas por familia. `UT-STO` (L43) ya cubre `tests/test_store.py`: `UT-STO-02` es un grupo de casos bajo UT-STO, no una familia nueva (ajusta la descripción de UT-STO si procede). Verificar IDs libres y `retired.md`.
F. state-backends.md: alta de `UT-STO-02` (.01–.08), `UT-EML-01` (.01–.14), `UT-ACC-01` (.01–.02) con el contenido de `work/M05-proposals.md` §1, como CUBIERTOS (sin `[pendiente]`; los tests existen y pasan). Requisitos RF/AC, sin milestones. Tablas con `**Tabla:**`.
G. plugins.md: quitar `[pendiente]` de UT-PL-09 .01–.05 (L215–219) y UT-PL-10 .01–.07 (L229–235). `UT-PL-11` sigue siendo el siguiente ID libre. Verificar contra `tests/test_apple_mail_plugin.py` (27) y `tests/test_outlook_plugin.py` (7) por nombres de clase/método si hace falta; no corras suites.
H. acceptance-matrix (docs/tests; sin milestones): AC-186 (L189) y AC-187 (L190) → anotación parcial con IDs de test según M05-proposals §3 y M06 (UT-STO-02.03–.04/.08 para AC-186; UT-EML-01, UT-ACC-01, UT-PL-09, UT-PL-10 para AC-187). En AC-187, UT-PL-09/10 ya están cubiertos: ajusta la nota «completa con …» para no citar tests ya cubiertos; mantén «parcial». AC-180 no tiene fila en la matriz: su parcial va solo en TRAZABILIDAD (no fabricar fila).

## Datos del cierre (no están en las propuestas)
- Merges `--no-ff` a batch-2: M05→`a3179ea`, M07→`fed9d87`, M08→`4842f2f`, M06→`0b20431`. Punta `0b20431`, base `b3f9ee9`, 22 commits sobre la base.
- Puerta de cierre (test-runner-b2, GREEN): `tests.one` de 5 módulos (`test_store` 52 + `test_emlx` 41 + `test_accounts` 28 + `test_apple_mail_plugin` 27 + `test_outlook_plugin` 7) → `Ran 155 tests`, `OK`, exit 0, 0 skips. `PluginImportBoundaryTests` pasa con ambos plugins. `verify-milestone.py --base b3f9ee9` → `status: PASS`, `functional_status: PASS`, `clean: True`, 22 archivos Python, exit 0. `git diff --check` exit 0. `git diff --stat`: 43 archivos, +6942/−4587. Árbol limpio. 6 legados ausentes en HEAD.
- SIN cobertura (REGLAS L30: diferida a M09, que añade `src/mailquery_plugins` a `[tool.coverage.run].source`). SIN suite completa (D-05; reservada a M16/M18).
- Relanzamientos: M06=1 (reactivación por `send_message`, fix de frontera `aec5de4`); M05/M07/M08=0.
- Telemetría (calls/peak-context): M05 90/282k, M06 83/280k, M07 80/264k, M08 72/192k → ALERT solo por peak (>150k), calls<100 y gates verdes → ACEPTADOS (política del orquestador; registrar en Telemetría). test-runner-b2 7/33k ok. scribe-b2: tu propio resultado.
- Legados retirados en B2: `backends/apple_mail.py`, `store.py`, `emlx.py`, `accounts.py` (M06); `backends/outlook.py`, `outlook_com.py` (M08).

## D-10 (texto literal para DECISIONES)
- **D-10. Test de frontera de imports más estricto que AC-180/RF-113 (corregido en M06).** El test AST `PluginImportBoundaryTests` de M05 (`tests/test_store.py`) prohibía toda raíz de import distinta de `mailquery_plugins`/`mailquery`, marcando los imports perezosos de pywin32 (`win32com`, `pythoncom`, `pywintypes`) de `src/mailquery_plugins/outlook/com_client.py`, que son dependencias opcionales legítimas de terceros. AC-180 y RF-113 solo prohíben imports de `mailquery` fuera de `mailquery.plugins`. M06 corrigió el test en `aec5de4` (ámbito ampliado solo a esa clase): conserva la frontera de `mailquery`, admite las raíces opcionales `win32com`/`pythoncom`/`pywintypes`, renombra el método a `test_plugin_modules_import_only_public_plugin_api` y corrige el docstring. `tests/test_store.py` 835 → 843 líneas (≤1.050), 52/52 OK; puerta M06 148/148 OK; `verify-milestone.py` PASS. Aceptado bajo R-01/D-05.

## Resolución de propuestas M05–M08 (resumir en BITACORA «Documentos compartidos»)
- APLICADO ahora: altas de catálogo (UT-STO-02/EML-01/ACC-01), desmarque `[pendiente]` UT-PL-09/10, parciales TRAZABILIDAD AC-180/186/187, luces MASTER-PLAN, D-10, fila+detalle BITACORA.
- DIFERIDO: RC-11/12/25/30 → reconciliación del lote 5 (propuestas M05 §4, M06/M07/M08). M09: `coverage.source` += `src/mailquery_plugins`, cableado del sumidero `emit_warning` en el núcleo, doble `W_STORE_EXCLUDED` (omitir la cuenta declarada con `excluded_reason` subeditando el aviso del plugin, no fabricar un segundo), `E_ACCOUNT_LABELS_UNAVAILABLE`, reanudar D-08 (4 `InitAndInstallViewTests`). M10: `config_cli.py`+`init_wizard`. M11: `search.py` cursores/`W_PLUGIN_UNAVAILABLE`/HTML→texto/`W_HTML_NO_TEXT`/`W_HIDDEN_CONTENT`/corte de citas. M13/M15: `cli.py` `_open_drivers`/`parse_uid`/`versions(platform=)`/RESERVED; migración de `test_outlook.py` y legados de adjuntos/cuerpos (M15a). M16: AST definitivo `UT-BE-06`, docs, cierre de ACs. Detalle en `work/M0X-proposals.md` y `-handoff.md`.

## Commits y salida
- Commits en inglés, docs only, en la rama batch-2 (1–2 commits). Sug: `docs(plan): sync shared documents for batch-2 close` y `docs(tests): register apple_mail plugin test groups and clear pending markers`. NO merge/push.
- Escribe `work/scribe-b2-close.md` (evidencia: archivos tocados, IDs dados de alta, `[pendiente]` retirados, diferidos) y commitea.
- Mensaje final ≤60 líneas: estado, calls usados, rango/nº de commits, archivos cambiados, suite «not run», cobertura «not run», paths de evidencia/handoff. Sin logs crudos ni archivos completos.
- Presupuesto ~100 calls. Si necesitas escribir fuera de scope → handoff nombrando archivo y cambio requerido. NO toques `docs/changes` ni `docs/prd`.
