# M05 — Propuestas al orquestador

## Estado propuesto

🟢. Suite completa 1821 tests, `OK (skipped=10)`; OL-40 y UT-MD-10 pasan solos.

## `docs/tests/`

- Quitar `[pendiente]` de OL-40 y UT-MD-10 (hecho).
- OL-40.05 se redacta como un fallo de COM (`E_INTERNAL`) que aborta la llamada; la ruta
  de `E_CLIENT_TIMEOUT` queda cubierta por OL-04.01 y OL-04.02 (hecho).

## Unidad de cambio

- RC-08 (`--show-native-id` con `messages[].uid`) pasa a `implementado` cuando M07 cierre.
