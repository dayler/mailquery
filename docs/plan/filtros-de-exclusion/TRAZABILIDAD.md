# Trazabilidad — filtros-de-exclusion

Solo lo escribe el orquestador. La leyenda de los semáforos es la de `MASTER-PLAN.md`. Los IDs de grupo son los libres en `develop` (`cff21c8`) y se reconfirmarán en la fase 0 (R-02).

**Tabla: AC → milestone → tests → estado**

| AC | Parte | Milestone | Tests | Estado |
|---|---|---|---|---|
| AC-117 | `--not-from` en Apple Mail (subcadena, comodines, sin mayúsculas/acentos, repetición OR, coma como patrón único, combinación con `--from`) | M01 | UT-SR-18.01, UT-SR-18.02, UT-SR-18.03 | ⚪ |
| AC-117 | `--not-from` en Windows (Outlook) | M02 | OL-37.01, OL-37.02 | ⚪ |
| AC-117 | `--not-from` con un plugin sin capacidad nueva | M02 | UT-MD-08.01, UT-MD-08.02 | ⚪ |
| AC-118 | `--not-subject` (términos separados por espacios en AND, repetición OR, A2 en caracteres invisibles) | M01 | UT-SR-18.04, UT-SR-18.05, UT-SR-18.06 | ⚪ |
| AC-119 | Orden de aplicación (`--limit`, `count`, `--count`, `--group-by`, `W_RESULTS_TRUNCATED`, `--max-bytes`, `count: 0` con `hint` de RF-76 y exit 0) | M01 | UT-SR-18.07, UT-SR-18.08, UT-SR-18.09, UT-SR-18.10 | ⚪ |
| AC-120 | `--text` sin acotar con `--not-from` (`E_UNBOUNDED_SCAN`); acotado no lee cuerpos excluidos; `scan.candidates`, `scan.messages_read` y `max_scan` | M01 | UT-SR-18.11, UT-SR-18.12, UT-SR-18.13 | ⚪ |
| AC-120 | En Windows, `--since 2w --to ana --not-from jira` no abre mensajes de `jira`; `scan.candidates` y `scan.messages_read` no los cuentan | M02 | OL-37.03 | ⚪ |
| AC-121 | Valores vacíos (`""`, `"   "`, solo U+200B) no excluyen nada y devuelven exit 0 | M01 | UT-SR-18.14 | ⚪ |
| AC-122 | Rechazo (`E_USAGE`, exit 2) en `new`, `show`, `attachment`, `mailboxes` y `doctor`; textos literales de `search --help` | M01 | UT-CLI-16.01, UT-CLI-16.02 | ⚪ |
| AC-122 | En MCP `tools/list`, `search` expone `not_from` y `not_subject` (`array` de `string`) con los textos de "Ayuda" y `new` no los tiene; `tools/call` equivale al CLI | M03 | UT-MCP-14.01, UT-MCP-14.02, UT-MCP-14.03 | ⚪ |
| RF-73 / RF-95 | `README.md`, `README.es.md`, `skills/mailquery/SKILL.md` y `docs/INTERFACES.md` actualizados y sin textos obsoletos de CL-06 | M04 | DOC-20.01, DOC-20.02, DOC-20.03 | ⚪ |
