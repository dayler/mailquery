# M04 — Nota de relevo

**Estado:** no iniciado. El trabajo se detiene al cerrar el lote 1, con
`feature/show-varios-uid` verde (1787 tests, `OK (skipped=9)`) y el PR abierto.

## Hecho

- M01, M02 y M03 integrados en `feature/show-varios-uid-lote-1` y el lote en
  `feature/show-varios-uid`; PR https://github.com/dayler/mailquery/pull/23 abierto
  contra `develop`.
- `docs/tests/` con los grupos nuevos de M01 a M03 y las marcas de M04 a M07 puestas.

## Pendiente (el brief completo de M04)

1. Parser: `uid` posicional con `nargs="+"`, metavar `UID`, uids antes, después o entre
   opciones (D-17: reordenar el argv de `show` antes de `parse_args`, porque
   `parse_intermixed_args` no admite subparsers). Textos de ayuda de la unidad: línea de
   la ayuda raíz (`show one or more messages by uid`), descripción
   (`Show one or more messages by uid.`), posicional de D-20, `--fields` y
   `--show-native-id`, y epílogo de D-10.
2. Validación previa en `_main`, en este orden: `--fields`, número de uids (más de 50,
   contados con duplicados: `E_USAGE` `show accepts at most 50 uids, got <n>`, hint
   `split the uids into several calls`) y formato de cada uid en el orden pedido.
   Un prefijo de driver no instalado es fallo por uid (D-05).
3. Duplicados y orden (D-13), una sola ejecución (config, lock y cada driver una vez),
   fallos por uid (`E_DRIVER_UNKNOWN`, `E_ACCOUNT_NOT_IN_SCOPE`, `E_USAGE` de un uid no
   encontrado o rechazado por su plugin) y de la llamada (D-18), tope de cuerpo de
   60.000 caracteres (D-14) y `not_delivered[]`.
4. Salida `{"ok", "command", "generated_at", "content_notice", "messages", "failed",
   "not_delivered", "warnings"}`, también con un solo uid, sin `message` ni `count`;
   exit 0 si se entregó al menos un mensaje y, si no, el error del primer uid de
   `failed[]` (D-08). Warnings de la llamada primero (D-06). `event=end` con
   `count=<mensajes entregados>`.
5. `tests/show_helpers.py` solo con la forma nueva (`shown_message` comprueba además
   `failed: []` y `not_delivered: []`) y `run_show_message` adaptado a lo que devuelva
   `run_show`.
6. UT-CLI-16 con sus 22 casos en `tests/test_cli.py`, y los tests y goldens existentes a
   la forma nueva (todos los que leen la salida de `show`), incluido TC-03.01 con un
   `show` de varios uids y uno inexistente.

## Siguiente comando

```bash
cd /tmp/mailquery-wt/show-varios-uid
git checkout feature/show-varios-uid-lote-2
git checkout -b feature/show-varios-uid-m04
mkdir -p .vscode/diff && printf '0/0' > .vscode/diff/vulsCount.txt
python -B -m unittest discover -s tests -t .   # línea base: 1787 tests, OK (skipped=9)
```

## Notas

- El ayudante `tests/show_helpers.py` ya lee las dos formas, así que el cambio de forma
  puede hacerse sin tocar los 204 usos.
- `run_show` devuelve `{"message", "warnings"}` con los warnings de la llamada primero;
  el orquestador de varios uids puede reutilizar esa separación.
- Cuidado con `_require_command_driver_in_scope` y `_open_drivers`: hoy abren el driver
  de un único uid; con varios uids hay que abrir el conjunto de sus drivers una vez cada
  uno, y resolver el `E_ACCOUNT_NOT_IN_SCOPE` por uid sin cargar el driver.
