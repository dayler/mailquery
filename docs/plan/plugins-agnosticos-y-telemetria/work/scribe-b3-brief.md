# Brief — scribe-b3 (doc-sync del cierre de lote 3)

Rol: scribe serializado del orquestador. Solo documentos. NO código/tests, NO suites/cobertura, NO merge/push.

## Entorno
- workdir: `/Users/dayler/dev/github/mailquery` (checkout PRINCIPAL, rama de unidad; nunca prefijar `cd`; usar `workdir`).
- rama: `feature/plugins-agnosticos-y-telemetria`; punta `452ea87` (merge batch-3); base de lote `dc962dc`.
- log dir: `/tmp/mplan-plugins-agnosticos-y-telemetria` (solo salida larga; no corres suites).
- AGENTS.md ya auto-cargado. Lee `REGLAS.md` y este brief completos; luego solo los rangos citados. Reubica rangos obsoletos por heading/función.

## Lectura (≤300 completo; si no, rangos ≤200)
- `docs/plan/plugins-agnosticos-y-telemetria/REGLAS.md` (63) y este brief.
- `TRAZABILIDAD.md` (26), `DECISIONES.md` (50), `BITACORA.md` (156; espejo del detalle BATCH-2 CLOSE L58–103; las entradas por-milestone del lote 3 ya están en L105–156, NO las dupliques).
- `MASTER-PLAN.md` L21 (leyenda de luces), L37–40 (filas M09–M12), L148–161 (lotes).
- `work/M09-proposals.md` L15–27; `work/M10-proposals.md` L15–48; `work/M11-proposals.md` L18–45; `work/M12-proposals.md` L13–36.
- `docs/tests/TEST-CATALOG.md` L36–62 (filas UT-CFG L38, UT-PL L47, UT-MD L52, UT-RMT L57; PKG L62 y UT-DRV L51 SIN cambio) + regla de escritor único L117.
- `docs/tests/packaging.md` (52; filas PKG-01.02 L12, PKG-03.03 L39).
- `docs/tests/plugins.md` L205–235 (último heading `#### UT-PL-10` L221; la tabla cierra L235).
- `docs/tests/cli-config.md` L348–420 (UT-CFG-09 L348, UT-CFG-11 L392, `#### UT-CLI-24` L416).
- `docs/tests/plugin-runtime.md` L240–255 (último `#### UT-MD-13` L246).
- `docs/tests/attachments-command.md` L230–249 (último `#### UT-RMT-05` L237).
- `docs/tests/acceptance-matrix.md` L180–192 (AC-179 L185 … AC-189 L192). `retired.md` SIN cambio.

## Write scope (exacto)
`docs/plan/plugins-agnosticos-y-telemetria/{MASTER-PLAN,TRAZABILIDAD,BITACORA,DECISIONES}.md`, `docs/plan/plugins-agnosticos-y-telemetria/work/scribe-b3-close.md` (evidencia nueva), `docs/tests/{TEST-CATALOG,packaging,plugins,cli-config,plugin-runtime,attachments-command,acceptance-matrix}.md`.
EXCLUYE: `docs/changes/`, `docs/prd/`, `src/`, `scripts/`, `tests/`, briefs/evidencia M0X, `retired.md`. La reconciliación RC es del lote 5: NO toques `docs/changes`.

## Regla de idioma y citas (CRÍTICA)
- Docs en español. Toda tabla/figura lleva línea `**Tabla: …**` encima (en el mismo cambio).
- `docs/plan/*` (MASTER-PLAN, TRAZABILIDAD, BITACORA, DECISIONES): pueden citar IDs de milestone (M09…), AC/RF.
- `docs/tests/*`: NUNCA citan IDs de milestone ni el plan; solo RF/AC del PRD/UC e IDs de caso de test. Los parciales de la matriz se anotan con IDs de test, no con «M11»/«M13». Formato de alta: `#### <GRUPO> — <título>` + línea `Requisitos: … · Archivo: …` + `**Tabla: Casos de <GRUPO>**` + tabla `| Caso | Tipo | Verifica |` (columna Caso en forma `.NN`, NO `UT-XX-NN.01`).

## Cambios
A. MASTER-PLAN L37–40: M09/M10/M11/M12 `⚪` → `✅`.
B. TRAZABILIDAD (plan; sí cita milestones). Las columnas Milestone(s) y Tests YA están pre-registradas: solo actualiza la columna **Estado** y el pie.
   - AC-180 (L8): 🟡 parcial (M05…M08) → añadir M09.
   - AC-181 (L9): añadir M11, M12.
   - AC-182 (L10): añadir M11.
   - AC-183 (L11): `⚪` → 🟡 parcial (M11, M12).
   - AC-185 (L13): añadir M09, M10, M11.
   - AC-187 (L15): añadir M11.
   - AC-188 (L16): añadir M10, M11, M12.
   - AC-179/184/186/189/190: SIN cambio.
   - Pie (L26): añadir frase de cierre de lote 3 espejando la de lote 2 (M09–M12 integrados en la rama de unidad con merge `452ea87`; amplían los parciales de AC-180/181/182/183/185/187/188; ningún AC se cierra en el lote 3).
C. DECISIONES: nueva sección `## Desviaciones aceptadas en el lote 3` tras D-10 (L39), antes de `## Riesgos` (L41). Añadir D-11 (texto abajo). NO tocar D-01…D-10.
D. BITACORA: sección `## Detalle del cierre del lote 3 (BATCH-3 CLOSE)` AL FINAL (tras L156), espejo de BATCH-2 CLOSE (L58–103). Subsecciones: `### Merges y puertas por milestone` (con `**Tabla:**`, cols Milestone | Merge en batch-3 | Puerta de tests | Cobertura | Relanzamientos | Telemetría (llamadas / pico)); `### Puerta de cierre del lote 3 — GREEN`; `### Telemetría`; `### Desviaciones aceptadas` (D-11); `### Documentos compartidos` (bullets **Aplicado ahora** / **Diferido**); `### Integración del lote 3 en la rama de unidad (orquestador)`. Datos abajo. NO dupliques las entradas por-milestone de L105–156.
E. TEST-CATALOG: añadir archivos de test a las filas (sin tocar PKG L62 ni UT-DRV L51):
   - UT-CFG (L38): += `tests/test_config_cli_unit.py`, `tests/test_config_writer.py`.
   - UT-PL (L47): += `tests/test_config_reorg.py`.
   - UT-MD (L52): += `tests/test_multidriver_degradation.py`.
   - UT-RMT (L57): += `tests/test_attachment_plugins.py`.
F. plugins.md: alta de `UT-PL-11` (.01–.04) AL FINAL del fichero (tras L235), Verifica literal de `work/M09-proposals.md` L23. Heading `#### UT-PL-11 — <título>`; `Requisitos: RF-115, RF-118, AC-185, AC-187 · Archivo: tests/test_config_reorg.py`. CUBIERTO (sin `[pendiente]`; los tests existen y pasan). UT-DRV SIN tocar.
G. cli-config.md: (1) fila `UT-CFG-09.15` INSERTAR tras L369 (sección UT-CFG-09; su línea Requisitos L350 ya cita `tests/test_config_writer.py` = Archivo correcto), texto de M09-proposals L24. (2) Alta de `UT-CFG-12` (.01–.15) tras el final de la sección UT-CFG-11, ANTES de `#### UT-CLI-24` (L416); Verifica literal de M10-proposals L19–35; `Requisitos: RF-105, RF-106, RF-112, RF-115, RF-117; AC-185, AC-187, AC-188 · Archivo: tests/test_config_cli_unit.py`. Sin UT-CLI-28. CUBIERTO.
H. plugin-runtime.md: alta de `UT-MD-14` (.01–.06) y `UT-MD-15` (.01–.04) AL FINAL (tras L255), dos headings, Verifica literal de M11-proposals L24–33; Requisitos/Archivo según M11-proposals §2 (`tests/test_multidriver_degradation.py`). CUBIERTOS.
I. attachments-command.md: alta de `UT-RMT-06` (.01–.06) AL FINAL (tras L249), heading-row + Verifica de M12-proposals L19–25; `Requisitos: AC-181, AC-183, AC-185 (parcial) · Archivo: tests/test_attachment_plugins.py` (sin `cli.main`). CUBIERTO.
J. packaging.md: (1) REESCRIBIR fila PKG-01.02 (L12) según M09-proposals L21: entry points leídos de `pyproject.toml`, resolución con `BackendRegistry(entry_points=…)` inyectado (cada driver `plugin_api: 1`), comparación con `importlib.metadata.entry_points(group=…)` que se omite (`skipTest`) si la distribución instalada no expone el grupo (editable obsoleto/CI) o si difiere en worktree; ya NO «fallback estático» (retirado en M04). (2) ACTUALIZAR fila PKG-03.03 (L39) añadiendo la aserción `[tool.coverage.run].source == ["src/mailquery", "src/mailquery_plugins"]` (M09-proposals L22; el test ya la tiene junto a fail_under=85, branch=True y sin `coverage` en deps). NO crear fila .04 ni PKG-01.03.
K. acceptance-matrix (docs/tests; sin milestones; formato `| AC | descripción | covered (parcial; completa con …) | — |`, orden numérico):
   - ALTA AC-180 tras AC-179 (L185): plugins `apple_mail`/`outlook` en `src/mailquery_plugins/`, entry points declarados en `pyproject.toml` y resueltos con metadatos inyectados, `coverage.source` con ambos paquetes, frontera de imports (parcial). Covered: `PKG-01`, `PKG-03.03`, `UT-PL-08`, `UT-PL-09`, `UT-PL-10`, `UT-STO-02`, `UT-EML-01`, `UT-ACC-01`; «completa con `UT-BE-06`».
   - ALTA AC-183 tras AC-182 (L187): fallo total cuando todos los drivers fallan y fallo directo en `show`/`attachment` con `errors[]` completo y `plugin_code` (parcial). Covered: `UT-MD-15.02`, `UT-RMT-06.04–.06`; «completa con `UT-CLI-28`».
   - AC-181 (L186): covered += `UT-MD-14.01–.06`, `UT-RMT-06.01–.02`; la ruta `attachment` queda cubierta por `tests/test_attachment_plugins.py`; pending `UT-DR-11` (doctor).
   - AC-182 (L187): covered += `UT-MD-15.01`; pending `UT-CLI-28`.
   - AC-185 (L188): covered += `UT-PL-11`, `UT-CFG-09.15`, `UT-CFG-12`, `UT-MD-15.03`, `UT-RMT-06.03` (`UT-UID-04`, `UT-ST-09` ya están); pending `UT-DRV-01`, `UT-CLI-28`.
   - AC-187 (L190): covered += `UT-MD-14.05–.06`, `UT-MD-15.01–.03`, `UT-PL-11.03`, `UT-CFG-12.07`; ajusta «completa con …» para no citar tests ya cubiertos; mantén «parcial».
   - AC-188 (L191): covered += `UT-MD-14.03/.05/.06`, `UT-MD-15.01/.04`, `UT-CFG-12.12`; pending `UT-MBX-06`, `UT-FLD-04`, `UT-CLI-28`.
   - AC-179/186/189 SIN cambio; NO añadir AC-184/190. Reconcilia los rangos de subcasos exactos con M11-proposals §3 (L39–44), M12-proposals §3 (L33–36) y M10-proposals §3.

## Datos del cierre (no están en las propuestas)
- Merges `--no-ff` a batch-3: M09→`d27166d`, M10→`e48dca1`, M11→`048db03`, M12→`bdb8811`. Merge de batch-3 en la rama de unidad: `452ea87` (34 commits sobre `dc962dc`; 18 archivos Python; 42 archivos, +4623/−1025). Worktrees/ramas m09–m12 y batch-3 retirados (ancestry verificado); checkout principal limpio en rama de unidad @ `452ea87`.
- Puerta de cierre (runner-b3, GREEN): `tests.one` → `Ran 93 tests`, `OK`, 0 skips (`/tmp/mplan-plugins-agnosticos-y-telemetria/runner-b3-one.log`). `verify-milestone.py --base dc962dc` → `status: PASS`, `functional_status: PASS`, `clean: True`, exit 0 (evidencia `evidencia/runner-b3-close.md` = `1d390b3`). `git diff --check` exit 0.
- Packaging en el checkout principal (`.venv` uv, editable refrescado por el orquestador tras integrar M09): `tests/test_packaging.py` → `Ran 38 tests`, `OK`, `skipped=2` (D-11: DOC-17.03 y DOC-28.01 omitidos por el guard de import de `cli`). PKG-01.02 SÍ corrió.
- SIN cobertura global (REGLAS L31: reservada a M16/M18). SIN suite completa (REGLAS L29/D-05: reservada a M16/M18).
- Relanzamientos lote 3: 0 (M09/M10/M11/M12). `explorer-b3` omitido/absorbido (task-15 cerrada sin explorer).
- Telemetría (calls/peak-context): M09 70/271k, M10 74/227k, M12 50/191k → ALERT solo por peak (>150k), calls<100 y gates verdes ⇒ ACEPTADOS (política del orquestador). M11 197/311k → ALERTA DOBLE (calls>100 y peak>150k) aceptada por el owner (el split implícito ya se realizó durante la implementación; sin trabajo restante que dividir). runner-b3 10/39k ok. scribe-b3: tu propio resultado (el orquestador reverifica). Registrar todo en `### Telemetría`.
- Sin push (primer push = cierre de lote 4/M16, PR único).

## D-11 (texto literal para DECISIONES)
- **D-11. Guard de importación de `cli` en `tests/test_packaging.py` (transitorio, reparación en M13).** M11 retiró de `search.py` los símbolos `_excluded_store_error`, `_config_for_driver`, `_resolved_scope` y `_store_excluded_warning`, que `cli.py` (L95–110) aún importa; hasta que M13 migre `cli.py` a `search_plugins.open_for_uids(..., command=...)`, `import mailquery.cli` lanza `ImportError`. Para no romper la puerta de packaging, `tests/test_packaging.py` añadió un guard `try/except ImportError` (L31–34) que deja `cli = None`, y `@unittest.skipIf(cli is None, ...)` (L393/L833) sobre DOC-17.03 (def L394) y DOC-28.01 (def L834). En el checkout principal la puerta de packaging da 38 OK, `skipped=2`. Regresión transitoria BY DESIGN bajo R-01; M13 retira el guard y los `skipIf`, y DOC-17.03/28.01 se reanudan solos. PKG-01.02 (entry points) SÍ corrió. Aceptado bajo R-01/D-05.

## Resolución de propuestas M09–M12 (resumir en BITACORA «Documentos compartidos»)
- APLICADO ahora: luces MASTER-PLAN M09–M12; parciales TRAZABILIDAD (AC-180/181/182/183/185/187/188) + pie; D-11; detalle BATCH-3 CLOSE en BITACORA; altas de catálogo UT-PL-11, UT-CFG-09.15, UT-CFG-12, UT-MD-14/15, UT-RMT-06; reescritura PKG-01.02 y actualización PKG-03.03; filas TEST-CATALOG (UT-CFG/UT-PL/UT-MD/UT-RMT); matriz acceptance (altas AC-180/183, avances AC-181/182/185/187/188).
- DIFERIDO: UT-DRV-01.02/.03 y UT-DRV-02.04 (conducta legada `declared_drivers(config, native=…)`) → reescritura en M15a/M15b (batch-3 NO tocó `tests/test_config.py`; la propuesta M09 L25/L26 describe el estado FINAL tras M15a/b, no un cambio de este lote); `docs/changes/` y `docs/prd/` (RC-04/06/07/14/15/16/17/19/22/26/29/32) → reconciliación del lote 5; `docs/config.example.toml` y ejemplos del PRD → M16; cobertura global y suite completa → M16/M18; retiro del guard D-11 y de los shims D-06 → M13. Detalle en `work/M0X-proposals.md`.

## Commits y salida
- Commits en inglés, docs only, en la rama de unidad (1–2 commits). Sug: `docs(plan): sync shared documents for batch-3 close` y `docs(tests): register multidriver, config and attachment plugin test groups`. NO merge/push.
- Escribe `work/scribe-b3-close.md` (evidencia: archivos tocados, IDs dados de alta, filas reescritas/actualizadas, diferidos) y commitea.
- Mensaje final ≤60 líneas: estado, calls usados, rango/nº de commits, archivos cambiados, suite «not run», cobertura «not run», paths de evidencia/handoff. Sin logs crudos ni archivos completos.
- Presupuesto ~100 calls. Si necesitas escribir fuera de scope → handoff nombrando archivo y cambio requerido. NO toques `docs/changes` ni `docs/prd`. NO corras suites/cobertura.