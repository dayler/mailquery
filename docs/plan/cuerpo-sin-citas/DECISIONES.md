# Decisiones, riesgos y respuestas del dueño — cuerpo-sin-citas

## Decisiones abiertas

Ninguna.

## Decisiones aplicadas

- **D-01 (resuelta el 2026-11-29).** `show-varios-uid` está `conciliado` en `develop` (`c96132a`) y `campos-documentados` ya lo estaba, así que la dependencia deja de bloquear: la fase 0 pasa a 🟡 y se libera la oleada 1. Los briefs no se reescribieron en sus rangos de línea (los recolocan por encabezado y función; ver `INTEGRACION.md`, fase 0). Los IDs que otras unidades tomaron desde `cff21c8` se reasignaron: `OL-40` → **OL-41** y `UT-SR-19` → **UT-SR-20**.

- **D-02.** La versión del paquete no cambia: `src/mailquery/__init__.py` ya anuncia `3.0.0a4` y la unidad es `3.0.0 (mayor)`.
- **D-03.** El workflow de CI (`.github/workflows/tests.yml`) no cambia: ya corre solo en PR y push a `develop` con `cancel-in-progress: true` y límites de 20 y 15 minutos.
- **D-04. Worktree antiguo.** Existe un worktree antiguo `../mailquery-cuerpo-sin-citas` con un borrador previo. No se elimina salvo orden explícita del dueño; los milestones de este plan usan `../mailquery-wt/cuerpo-sin-citas-m<NN>`.
- **D-05. Separación en M01 y M02.** El marcado de segmentos (HTML y texto plano) va en M01 y la lógica de corte, marcadores, A2 por segmento y truncado seguro va en M02 para que cada subagente quepa en el presupuesto de llamadas y M03 (backends nativos) pueda ejecutarse en paralelo con M02.
- **D-06. Propiedades MAPI de Outlook.** `PR_IN_REPLY_TO_ID` (`http://schemas.microsoft.com/mapi/proptag/0x1042001F`), `PR_INTERNET_REFERENCES` (`http://schemas.microsoft.com/mapi/proptag/0x1039001F`) y `PR_CONVERSATION_INDEX` (`http://schemas.microsoft.com/mapi/proptag/0x00710102`) se leen por `item.PropertyAccessor.GetProperty` (ya permitido en `outlook_com.READONLY_MEMBERS`) dentro de `_load_body`, sin ampliar la whitelist COM ni abrir el ítem una segunda vez. `PR_CONVERSATION_INDEX` puede llegar como `bytes`, `memoryview` o cadena hexadecimal; su longitud en bytes es `> 22` para respuestas (`== 22` no es respuesta).
- **D-07. Fixtures anonimizados.** Los tests de M01 usan fixtures sintéticos/anonimizados que reproducen el HTML y texto plano real de cada cliente (Apple Mail, Thunderbird, Roundcube, Gmail, Yahoo Mail, Proton Mail, Outlook escritorio/web/móvil) y de los 6 idiomas (EN, ES, FR, DE, IT, PT) sin datos reales ni correos personales.
- **D-08. Documentación entre lotes.** Los documentos consumidores fuera de `docs/tests/` (`README.md`, `README.es.md`, `skills/mailquery/SKILL.md`, `docs/INTERFACES.md`, `docs/recipes/`, `docs/security/threat-model.md`) los actualiza M06; la deuda que deja M04 se admite hasta el cierre del lote 2. En concreto, al añadir `quoted_chars` a `SHOW_FIELDS` en M04, `test_doc_10_06_skill_lists_the_fields_of_each_command` y `test_doc_10_08_readmes_list_the_show_fields_and_the_parameter_descriptions` (`tests/test_fields.py`) son fallos temporales esperados en los gates de M04 y M05 y pasan a verde al integrar M06 en `feature/cuerpo-sin-citas-lote-2`.
- **D-09. SMOKE.** Los grupos `SMOKE` usan un cliente real y CI los salta; se ejecutan en la fase 3 donde haya cliente disponible y se anotan en `REGISTRO.md`.
- **D-10. Evidencia cruda.** Cada subagente confirma `work/M<NN>-evidencia.md` y `work/M<NN>-propuestas.md` en su rama; el orquestador escribe `evidence/M<NN>.md`.

- **D-11. Concurrencia del checkout.** El plan se ejecuta con un solo orquestador y sin subagentes. Durante su fase 0 otro orquestador (`salida-compacta`) escribía en el mismo checkout principal: esta ejecución trabaja solo en worktrees bajo `/tmp/mailquery-wt/` y no trocea ni reordena `docs/tests/`; sus filas, casos y marcas `[pendiente]` se añaden sobre la estructura de `develop` en un commit propio, separado del código, para poder reaplicarlos con `cherry-pick` si el troceado de `salida-compacta` fusiona antes.

- **D-12. Intercambio de IDs al conciliar primero.** `salida-compacta` reservaba `RF-91`, `RF-92` y `AC-93`…`AC-96`, y `cuerpo-sin-citas` estaba aprobada con `RF-93` y `AC-97`…`AC-109`. Como esta unidad se concilia antes, aplica el intercambio de `docs/changes/PROTOCOLO.md`: toma **RF-91** y **AC-93…AC-105**, y `salida-compacta` pasa a **RF-92**, **RF-93** y **AC-106…AC-109** en su archivo de unidad (su rama corrige sus tests y sus documentos al integrar `develop`). `tope-de-bytes` (`RF-94`, `AC-110`…`AC-116`) y `filtros-de-exclusion` (`RF-95`, `AC-117`…`AC-122`) conservan su numeración.

## Riesgos

- **R-01. Movimiento de líneas tras `show-varios-uid`.** Cuando `show-varios-uid` se integre en `develop`, `search.py`, `cli.py`, `tests/test_fields.py` y `tests/fixtures/expected/` habrán cambiado. Mitigación: D-01; la fase 0 recoloca los puntos de entrada y los tests existentes que cambian antes de lanzar M04.
- **R-02. Complejidad del analizador HTML de citas.** Reconocer líneas visibles a través de etiquetas en línea (`<b>From:</b>`), atributos `style` tras `css_inline`, prefijos `x_`, elementos ocultos y atribución justo antes de una envolvente tiene muchos casos borde. Mitigación: separar M01 (marcado) y M02 (decisión/corte) con suites unitarias exhaustivas (`UT-CNT-10`, `UT-CNT-11`, `UT-CNT-12`).
- **R-03. Arrastre de goldens y tests de `show`/`search`/`new`.** Añadir `quoted_chars` a la fila mínima de `show` y `body.quoted_chars` a `search`/`new` afecta a los goldens y a los tests que comparan diccionarios completos. Mitigación: M04 actualiza los tests y regenera los goldens revisando el diff uno a uno.
- **R-04. Tamaño de `docs/tests/*.md`.** Varios catálogos (`content.md`, `outlook-runtime.md`, `output-shape.md`, `plugins.md`, `docs-packaging.md`) pueden superar 300 líneas. Mitigación: tarea 4 de la fase 0.
- **R-05. Unidades en paralelo.** `salida-compacta` y `agrupar-por-conversacion` también tocan `search.py`, `cli.py`, `tests/test_fields.py` y los documentos consumidores. Mitigación: integrar `develop` en la rama de la unidad antes de abrir cada lote y respetar el orden de conciliación de IDs.

## Respuestas del dueño

Ninguna todavía.
