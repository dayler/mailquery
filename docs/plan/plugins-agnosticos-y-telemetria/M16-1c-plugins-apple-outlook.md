# M16-1c — Plugins apple_mail/outlook (parte 1c de M16, fixes de núcleo)

- **Especificación:** `docs/changes/arquitectura-plugins-agnostica.md` (UC 1). **Oleada / lote:** 11 / 4. **Rama de lote:** `feature/plugins-agnosticos-y-telemetria-batch-4`. **Rama de milestone:** `feature/plugins-agnosticos-y-telemetria-m16` (compartida por 1a/1b/1c/2, secuenciales; NO merges).
- **Commit base:** punta actual de m16 tras 1b (`ddab100`). **Depende de:** M16-1a (F-01 watchdog/doctor, F-02/F-03) y M16-1b (F-05 uid tipado, F-08). **Usado por:** M16-2.
- **ACs:** AC-181/RF-50 (frontera agnóstica), AC-186/AC-188; contrato `recipients` y afinidad SQLite según spec.
- **Spec de fixes (leer entero, 186 l.):** `work/M16-core-fixes-spec.md` §2 (F-06, F-07, F-09), §6 fila M16-1c, §8 (D-C=A, D-D=A), §9 límites. Líneas orientativas en `49a4320`; relocalizar por función. Handoffs: `work/M16-1a-handoff.md`, `work/M16-1b-handoff.md`.

## Objetivo

F-06 (opción A, D-15/D-D): `apple_mail` `recipients()` devuelve las listas `to`/`cc` con claves eco del uid nativo tal como lo consulta el núcleo (str), no claves int; alinear con `parse_native_id` tipado de 1b (cierra `UT-SR-11.01` si aún falla y los 18 UT-AM relacionados). F-07 (opción A, D-15/D-C): conexiones SQLite thread-safe en el store de apple_mail manteniendo `worker_thread` (cierra `E_ATTACHMENT_UNREADABLE` bajo stream guard: `OL-31.05` rama attachment, `UT-CLI-22.04`, `UT-UID-03.01`, `UT-BOD-02.06` si aplica); nuevo `UT-PL-12` en `tests/test_apple_mail_plugin.py` (worker_thread real, recipients, parse int) porque `test_smoke.py` salta la ruta real en este host. F-09: `outlook/body.py` fallback `HTMLBody`→`Body`. Además `backend.bind_doctor_timeout` del plugin outlook si el spec lo asigna a 1c (1a ya cerró doctor vía `cli_doctor`).

## Ámbito de escritura

- `src/mailquery_plugins/apple_mail/backend.py` (795→≤800), `store.py`, `store_query.py` y módulos apple estrictamente necesarios del fix (≤800 c/u).
- `src/mailquery_plugins/outlook/body.py` (≤800); `backend.py` de outlook solo para `bind_doctor_timeout` si el spec lo pide (sin crecer si >800).
- `tests/test_apple_mail_plugin.py` (nuevo UT-PL-12), `tests/test_body_sources.py` (1047/1050, margen 3 líneas; si no cabe, nuevo módulo de test ≤1050), `tests/test_outlook.py` (≤7769 SIN crecer), `tests/test_search.py` (≤3876), `tests/test_cli.py` (≤4536), `tests/test_integration.py` (≤2927) solo ajustes mecánicos exigidos por los fixes.
- Brief propio, `evidencia/M16-1c.md`, `work/M16-1c-handoff.md`, `work/M16-1c-proposals.md`.
- FUERA: núcleo `src/mailquery/` (ya cerrado en 1a/1b), docs compartidos, catálogos (propuestas), `native_ids.py` (D-B), F-10/OL-32.06, goldens TC-09.03/.04, OL-35.13 (M16-2).

## Reglas y límites

- NO-ENMASCARAR: sin skip nuevos ni aserciones debilitadas; los fixes cierran tests que ya fallan. Known que NO son de 1c (OL-32.06, OL-35.13, TC-09.03/.04) corren y fallan, documentados → M16-2.
- src ≤800 (nuevos y editados; apple backend 795 solo +5 netas, si no extraer helper ≤800); ≤120 chars, nesting ≤4; tests ≤1050 salvo NO-CRECEN citados. Comentarios en inglés describen comportamiento, nunca citan planes/IDs (tests pueden citar IDs de PRD/catálogo).
- Frontera: plugins importan de `mailquery` solo `mailquery.plugins`.

## Puertas

- `PYTHONPATH=src python3 scripts/run-test.py one tests/test_apple_mail_plugin.py tests/test_body_sources.py tests/test_integration.py tests/test_search.py tests/test_outlook.py tests/test_cli.py` — verde salvo known de M16-2 (OL-32.06, OL-35.13, TC-09.03/.04) + 5 host skips baseline; 0 fallos nuevos; los verdes no se rompen.
- `verify-milestone.py` según REGLAS.md (base batch-4, evidencia ≤35). Logs `/tmp/mplan-plugins-agnosticos-y-telemetria`, `UV_CACHE_DIR=/tmp/mplan-plugins-agnosticos-y-telemetria/uv-cache`. Suite/cov global diferidas a M16-2.
- Lectura acotada: grep para localizar, rangos ≤200; NO leer test_outlook/test_search/test_cli enteros. Budget ~100 calls; handoff limpio si se agota.

## Evidencia / Definición de Hecho

- `evidencia/M16-1c.md` ≤35 (Git, ACs -> tests, one, suite "diferida a M16-2", cov diferida, Goldens, Handoff, Riesgos). F-06/F-07/F-09 cerrados con tests en verde; UT-PL-12 registrado como proposal de catálogo. 0 cambios fuera de scope. Commits en rama m16. Final ≤60 líneas: estado, calls, commits, conteos, paths.