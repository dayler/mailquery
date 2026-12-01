# Post-mortem — ejecuciones mplan (2026-11-29 / 2026-12-01)

**Fecha:** 2026-12-01
**Autor:** orquestador de la sesión `search-max-age`, a pedido del dueño.
**Método:** archivos de sesión de DSH (`~/.dsh/sessions/--Users-dayler-dev-github-mailquery--`,
`session.v4.jsonl.zstd`), agregados por árbol (raíz + descendientes) con
`scripts/session-telemetry.py` y un script de análisis ad-hoc. Los tokens de prompt
incluyen lecturas de caché; «contenido nuevo» = salidas de herramientas + mensajes
del modelo que entran al contexto por primera vez.

Este documento es un registro histórico: nombra planes pasados como eventos, no
como requisito ni justificación de nada vigente.

## 1. Corridas comparadas

**Tabla: Árboles de sesión de las tres corridas relevantes**

| Corrida | Raíz | Sesiones | Llamadas LLM | Prompt total | Input sin caché | Output | Pico contexto | Ventana (UTC) | Modelo |
|---|---|---|---|---|---|---|---|---|---|
| 7 planes (unidades de cambio) | `session-1ab80` | 28 | 4744 | 1009.7 M | 9.00 M | 2966 k | 578 k | 11-29 04:52 → 11-30 18:36 | deepseek-v4.1-flash-1017 |
| Auditoría de los 7 planes + check post-HITL | `session-62ca4` | 15 | 736 | 50.3 M | 1.39 M | 462 k | 210 k | 11-30 15:40 → 12-01 05:06 | deepseek-v4.1-flash-1017 |
| `search-max-age` (1 plan, 4 milestones, 1 lote) | `session-010f9` | 7 | 973 | 213.9 M | 2.26 M | 660 k | 497 k | 12-01 05:06 → 13:10 (8 h 04 m) | deepseek-v4-flash-0731 |

Frecuencia: las tres son **one-off** (lanzadas por orden directa, sin schedule ni
loop). La única tarea programada del perfil es el reporte diario de ofertas
laborales, en otro workspace y sesión; no participó en ninguna corrida.

Profundidad de delegación: corrida de 7 planes = 2 (dos planes usaron
sub-orquestadores con hijos por milestone); `search-max-age` = 1 (sin nietos).

La corrida de 7 planes trabajó activamente el 11-29 de 05:31 a 20:21 (~14 h 50 m
para 7 planes, ~2 h 07 m/plan); el resto de la ventana es espera y seguimiento.
`search-max-age` tardó 8 h 04 m de ventana para 1 plan pequeño, de las cuales
**3 h 08 m fueron una pregunta de permiso de merge** (09:36 → 12:45) que nunca
debió hacerse: `--merge on` ya era la orden.

## 2. Detalle por sesión — search-max-age

**Tabla: Sesiones del árbol search-max-age (todas one-off, profundidad ≤ 1)**

| Sesión | Rol | Llamadas | Input s/caché | Output | Caché leída | Pico | Duración | Límites (100 / 150 k) |
|---|---|---|---|---|---|---|---|---|
| `session-010f9` | Orquestador (raíz) | 343 | 1239 k | 281 k | 93.9 M | **497 k** | 8 h 04 m | ALERTA ×3.4 / ×3.3 |
| `f0592583` | Sonda de infraestructura | 1 | 4 k | 0.3 k | 0.0 M | 17 k | <1 m | OK |
| `d2f98f6b` | M01 config max_age | 53 | 88 k | 40 k | 3.4 M | 95 k | 24 m | OK |
| `b05f1e7e` | M02 since obligatorio | **365** | 451 k | 184 k | **91.8 M** | **415 k** | 91 m | ALERTA ×3.65 / ×2.77 |
| `c0f7d49b` | M03 docs y skill | 62 | 185 k | 66 k | 8.2 M | 188 k | 23 m | ALERTA pico |
| `0636b43c` | M04 MCP since required | 84 | 154 k | 51 k | 8.5 M | 155 k | 21 m | ALERTA pico (marginal) |
| `05dd26d5` | Revisor independiente | 65 | 136 k | 37 k | 5.8 M | 140 k | 11 m | OK |

Modelo: deepseek-v4-flash-0731 en todas las sesiones. La raíz cambió a
qwen4-max a las 13:09:42 Z (11 llamadas finales, 47 k input / 12 k output):
el cambio no explica el consumo.

**Tabla: Concentración del gasto de prompt en search-max-age**

| Sesión | Prompt (input + caché) | Share del árbol |
|---|---|---|
| Orquestador | 95.1 M | 44.5 % |
| M02 | 92.3 M | 43.1 % |
| Otras 5 sesiones | 26.5 M | 12.4 % |

Dos sesiones de siete concentraron el **87.6 %** de todo el prompt.

## 3. Detalle por plan — corrida de 7 planes (11-29)

**Tabla: Implementadores y revisores por plan (eventos históricos)**

| Plan | Hijo implementador | Llamadas | Pico | Lanzamientos de suite completa | Rondas de revisión (llamadas) |
|---|---|---|---|---|---|
| agrupar-por-conversacion | monolítico | 428 | 447 k | 27 | 2 (103 + 79) |
| show-varios-uid | monolítico | 558 | **578 k** | **128** | 2 (139 + 129) |
| remitente-exchange | monolítico | 254 | 278 k | n/d | 1 (74) |
| cuerpo-sin-citas | monolítico | 462 | 502 k | 20 | 1 (149) |
| salida-compacta | monolítico | 443 | 525 k | 37 | 1 (112) |
| tope-de-bytes | sub-orquestador + 4 hijos | 333 + 350 | 325 k (hijos ≤ 173 k) | n/d | 1 (97) |
| filtros-de-exclusion | sub-orquestador + 4 hijos | 203 + 250 | 338 k (hijos ≤ 149 k) | n/d | 2 (74 + 124) |

Patrón: los cinco implementadores **monolíticos** violaron ambos límites
(254–558 llamadas vs 100; picos 278–578 k vs 150 k). Los dos planes
descompuestos en hijos por milestone mantuvieron a cada hijo en 31–99 llamadas
y picos de 67–173 k. La descomposición funcionó; el monolito no.

## 4. Dónde se quemaron los tokens y por qué

1. **Replicación de contexto sin compactación.** El perfil tiene
   `compaction-basic`, `command-compact` y `tool-result-pruner` **desactivados**.
   El contexto crece monotónicamente y cada llamada relee todo el historial.
   En `search-max-age` entraron ~1.1 M tokens de contenido nuevo (output de
   modelos + resultados de herramientas) y se pagaron 213.9 M de prompt:
   **cada token nuevo se releyó ~195 veces en promedio**. En la raíz: 497 k de
   pico × 343 llamadas. En M02: 415 k × 365.
2. **El orquestador fue el mayor consumidor, no los implementadores.** Raíz:
   343 llamadas (35 % del árbol), 1239 k input sin caché (55 %), 281 k output
   (43 %). Su propio output verbose (281 k) aportó más al crecimiento de su
   contexto que los resultados de herramientas (~159 k). 225 llamadas bash
   (59 git, 37 grep, **21 sed**, 30 lanzamientos de suite, 9 `gh run list`,
   5 `sleep`), 79 edits, 57 reads, 7 archivos re-leídos enteros dos veces.
3. **M02 sin freno en vuelo.** 365 llamadas en un solo turno (presupuesto 100),
   pico 415 k (límite 150 k). 93 reads (466 k caracteres ≈ 116 k tokens),
   78 greps, **36 sed**, 33 lanzamientos de suite. Leyó archivos de test
   enteros repetidos (`test_search.py` dos veces, ~10 k caracteres cada una).
   La telemetría ALERTA se detectó **después** de integrar, no durante: la
   regla de split nunca se aplicó en vuelo.
4. **Suites completas como diagnóstico.** `show-varios-uid` lanzó la suite
   completa **128 veces** en un solo hijo. En `search-max-age`: 30 lanzamientos
   de la raíz + 33 de M02. La regla «un fallo se reintenta solo en ese test»
   existía y no se respetó.
5. **Rework evitable.** sed que corrompió marcas (raíz y M02), fila RC-12 con
   texto entre paréntesis que rompió `test_doc_15_08`, RF-96 insertado con
   línea en blanco que partió la tabla del PRD, fila `--until` borrada y
   restaurada, 5 llamadas MCP fuera de alcance editadas por M02 y revertidas
   (`68f0b7f`). Cada ciclo de rework = más llamadas + más contexto permanente.
6. **CI que nunca arrancó.** Todos los commits cabeza del PR llevaban
   `[skip ci]`; GitHub Actions no creó ningún run. Se esperó un CI inexistente,
   luego un commit vacío sin marcador (`92e8ebb`), luego pushes docs-only que
   cancelaban el run por `concurrency`. Run final verde sobre `978c15e` a las
   09:36:08 Z.
7. **Permiso de merge innecesario.** CI verde 09:36:08 Z → pregunta al dueño →
   merge 12:45:44 Z (`bbad156`). **3 h 08 m de ventana muerta** (39 % del total)
   por re-confirmar una orden ya dada (`--merge on`).
8. **Polling manual.** 9 `gh run list` + 5 `sleep` + 16 `job_output`
   (32.8 m de espera acumulada) en lugar de un solo job bloqueante por espera.

### Cuota observada vs tokens medidos

Medido: `search-max-age` = 21 % del prompt y 22 % del output de la corrida de
7 planes, para 1 plan vs 7 → **~1.5× peor por plan**. El dueño observa ~10 % de
cuota en esta sesión, «poco menos» que la corrida anterior. Si la cuota fuera
proporcional a tokens, esta corrida debería ser ~¼ de la anterior. La
discrepancia apunta a ponderación del proveedor (precio de caché leída o del
modelo deepseek-v4-flash-0731 vs deepseek-v4.1-flash-1017). **Verificar en el
dashboard del proveedor**; no se puede resolver desde el repositorio.

## 5. Plan de acción

**Tabla: Acciones correctivas, mecanismo y estado**

| # | Acción | Mecanismo | Impacto esperado | Estado |
|---|---|---|---|---|
| 1 | Activar `compaction-basic` + `tool-result-pruner` (+ `command-compact`) en el perfil DSH | Compactación al 80 % y poda de resultados viejos; cambio global del perfil | Pico raíz ≤ ~200 k; prompt −60…70 % | Requiere orden del dueño (cambio de perfil) |
| 2 | Telemetría del hijo **en vuelo** en cada colección de su trabajo; sobre límite → handoff inmediato + split | Regla «Always» en `implement.md` | M02 se corta en ~100 llamadas: −60 M prompt | Aplicado (este commit) |
| 3 | `--merge on` = orden de merge; nunca re-confirmar. Cabeza del PR sin `[skip ci]`; verificar run creado antes de esperar | Reglas «Always» en `implement.md` | −3 h 08 m de espera; −ciclo de CI fantasma | Aplicado (este commit) |
| 4 | Economía de contexto del orquestador: logs fuera del chat, ≤ `output-lines`, una espera bloqueante por proceso externo, `edit` no `sed`, no re-leer enteros | Regla «Always» en `implement.md` | Output raíz −50 %; pico −40 % | Aplicado (este commit) |
| 5 | Presupuesto de suite completa: 1 por gate de milestone, 1 por cierre de lote, 1 pre-merge; diagnóstico = test único | Regla «Always» en `implement.md` | −80 % de lanzamientos de suite | Aplicado (este commit) |
| 6 | Descomposición obligatoria por milestone; ningún hijo monolítico de plan; brief que estime > 100 llamadas se divide en `--check` | Pendiente: `check.md` + plantilla de brief | Picos de hijos ≤ 150 k (evidencia: hijos anidados de la corrida de 7 planes) | Pendiente |
| 7 | Verificar ponderación de cuota por modelo (0731 vs 1017) en el dashboard del proveedor | Externo | Explica la discrepancia cuota/tokens | Pendiente (dueño) |
| 8 | Telemetría obligatoria en el reporte final de cada corrida | Sección Report de `implement.md` | Medición por corrida contra límites | Aplicado (este commit) |

**Tabla: Objetivos para la próxima corrida de un plan pequeño**

| Métrica | search-max-age (medido) | Objetivo |
|---|---|---|
| Llamadas del orquestador | 343 | ≤ 150 |
| Pico de contexto del orquestador | 497 k | ≤ 150 k |
| Llamadas por hijo | 53–365 | ≤ 100 |
| Pico por hijo | 95–415 k | ≤ 150 k |
| Prompt total del árbol | 213.9 M | ≤ 50 M |
| Ventana total (sin esperas del dueño) | 8 h 04 m | ≤ 3 h |
| Preguntas de permiso para pasos ya ordenados | 1 (3 h 08 m) | 0 |

## 6. Conclusión

Las reglas duras existían y los límites estaban definidos; falló el
**mecanismo de enforcement**, no el diseño del plan. Los tres agujeros
medibles: (a) compactación apagada → replicación ×195 del contexto;
(b) límites de hijo verificados solo post-mortem → M02 y los monolitos de la
corrida anterior corrieron 3–5× su presupuesto; (c) el orquestador no estaba
sujeto a la misma disciplina de salida que exigía a los hijos (225 bash,
21 sed, 30 suites, polling, verbose). Las acciones 2–5 y 8 quedan aplicadas en
`implement.md`; la acción 1 (perfil) es la de mayor impacto y requiere orden
explícita del dueño por ser un cambio global.
