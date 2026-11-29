# Evidencia — Fase 3 (integración de `develop` y conciliación)

- **`develop` integrado:** `a68ebd8` (merge del PR #24, `cuerpo-sin-citas`), con el PRD en 2.13.
- **Conflictos resueltos:** 13 archivos. Se conservaron las dos partes: los grupos y casos de `cuerpo-sin-citas` (`UT-FLD-10` de `quoted_chars`, `OL-41`/`UT-MD-11` de citas, `UT-CLI-18`, `UT-MCP-16`, `DOC-22`, `AC-93`…`AC-105`) y los de esta unidad, renumerados.
- **Renumeración por el intercambio (D-11):** `RF-91`/`RF-92` → `RF-92`/`RF-93`; `AC-93`…`AC-96` → `AC-106`…`AC-109`. **Segunda recolocación de grupos (D-08):** `UT-FLD-10` → `UT-FLD-11`, `OL-41` → `OL-42`, `UT-MD-11` → `UT-MD-12`, `UT-MCP-16` → `UT-MCP-17`, `UT-CLI-17` → `UT-CLI-19`, `DOC-22` → `DOC-23`; `UT-GRP-12` y `UT-OUT-04` se mantienen.
- **Catálogos:** `groups.md` y `outlook-attachments.md` se conservan; `output-shape.md` reordena `UT-FLD-10` (ajeno) y `UT-FLD-11` (propio); los bloques compartidos de `docs-packaging.md` y `mcp-server.md` se separaron en sus tablas respectivas.
- **PRD:** 2.14. `00-indice.md` (versión, rangos `RF-01…RF-93`, `AC-01…AC-109`, próximos libres `RF-94 / ADR-53 / AC-110`), `HISTORIAL.md` con la fila 2.14, `RF-92` y `RF-93` en `06-requisitos-funcionales.md`, `AC-106`…`AC-109` en `20-criterios-aceptacion.md`, `RC-01`…`RC-27` aplicadas, `12.05-4-ejemplos-compactos.md` nuevo (RC-01/RC-21), decisiones en el Anexo D.
- **`docs/KNOWN-DEFECTS.md`:** `BUG-04` cerrado y contado; `OBS-02` hallazgos #1 (`--compact`) y #4 (`mailbox` como cadena) resueltos; 33 defectos abiertos.
- **CL-06:** ninguna mención de `o JSON compacto` en §3, `{"account": <cuenta>, "path": <ruta>}`, `mailbox` objeto en ejemplos, `siempre **formateado**`, `devuelve su JSON tal cual` ni `returns the same JSON as the CLI` en el PRD ni en los documentos consumidores. Las apariciones de "JSON compacto" que quedan son las nuevas (RF-93) o el transporte JSON-RPC.
- **D-12:** el ancla obsoleta de `tope-de-bytes` `RC-11` se corrigió a `**Validación previa (RF-90).**`, que selecciona la misma regla; sin cambiar su alcance.
- **Gates:** `-k doc_14 -k doc_15` → 24 tests, `OK`; `-k test_tc_03` → 2 tests, `OK`; suite completa → `Ran 1922 tests`, `OK (skipped=8)`; `git diff --check` limpio. Los ocho saltos de la línea base son los mismos del árbol final.
- **SMOKE:** `-k smoke` → `Ran 31 tests`, `OK (skipped=2)`: `SMOKE-ATT-OL` (solo Windows con Outlook clásico) y `SMOKE-MCP.05` (necesita una condición externa) se saltan; los de Apple Mail se ejecutaron contra el buzón real.

## Correcciones de la revisión independiente

- **Corregidas:** H-01 (entrada muerta de `compact` en `_SKIPPED_ACTIONS` retirada; `UT-MCP-17.01` comprueba ahora que `--compact` es una opción del parser raíz y que ningún subcomando la declara), H-02 (`UT-MCP-17.03` rebajado a ejecutor en proceso y caso nuevo `UT-MCP-17.05` con `SubprocessToolRunner` real), H-03 (`UT-CLI-19.01` compara el objeto completo con `stable()` y enmascara el flag de caché de `attachment`), H-04/H-12 (mediciones: 1922 tests, `skipped=8`), H-05 (`git diff --check` limpio), H-06 (D-12 aprobada y anotada en la unidad), H-07, H-08, H-09, H-10, H-11, H-13, H-14 y H-15.
- **Sin cambios:** ninguno rechazado; la única pregunta (H-06) la aprobó el lead.
