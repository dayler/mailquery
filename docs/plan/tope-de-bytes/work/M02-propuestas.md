# M02 — Propuestas

> **Estado:** §1 fue el plan aceptado por el orquestador y se aplicó íntegro en el relanzamiento 1 (`f8b6265` amplió el alcance a `src/mailquery/cli.py`). Se conserva como registro de la decisión y del parche.

## 1. Cambio de código en `src/mailquery/cli.py`

El corte por `--max-bytes` de `show` no se puede implementar en `src/mailquery/search.py`: `run_show` procesa **un** uid y devuelve `{message, warnings}`; el bucle que deduplica, lee los uids en orden, aplica el tope de 60.000 caracteres y arma `messages[]`, `failed[]` y `not_delivered[]` vive en `src/mailquery/cli.py`, función `_show_call` (ya existe en el commit base `8ecc68b`; `show-varios-uid` la dejó allí). Los parámetros `max_bytes`, `compact` y `generated_at` que M01 añadió a `run_show` llegan hasta `_show_call` pero el corte necesita medir la respuesta completa, así que corresponde a `_show_call`.

Se propone ampliar el alcance de escritura de M02 a `src/mailquery/cli.py` y aplicar estos tres cambios. Ninguno toca `search.py`.

### 1.1. Importar `json_utf8_size` (`src/mailquery/cli.py`)

En el bloque `from mailquery.output import (...)` (línea 56 del commit base), añadir `json_utf8_size` después de `build_success_envelope`.

### 1.2. `_show_call`: aplicar el corte

Sustituir el cuerpo actual de `_show_call` (líneas 1171–1264 del commit base) por esta versión, que conserva el comportamiento sin `--max-bytes` y añade la medición exacta de D-04:

```python
def _show_call(
    args: argparse.Namespace,
    config: Config,
    opened: Mapping[str, Any],
    native_name: str,
    *,
    max_bytes: int | None = None,
    compact: bool = False,
    generated_at: str | None = None,
) -> dict[str, Any]:
    """Run ``show`` for every requested uid in one execution.

    The uids are read in the order asked; each one is delivered in
    ``messages[]``, listed in ``failed[]`` with its own error, or listed in
    ``not_delivered[]`` when the delivered messages already fill the response
    cap (from that uid on, the rest are not read). The caller opens every driver
    once, so the config, the lock and each driver are used once. The call
    warnings come first, once; the warnings of each delivered message follow in
    delivery order.

    With ``max_bytes`` every candidate response is measured as the envelope
    serialized with ``generated_at`` and ``compact`` already fixed, including
    the uids that would stay in ``not_delivered[]``. The first readable message
    is always delivered whole; after it, a message or a failure that no longer
    fits ends the read.
    """
    from mailquery.search import SHOW_BODY_TOTAL_CHARS

    entries = list(getattr(args, "show_uids", []))
    delivered: list[dict[str, Any]] = []
    failed: list[dict[str, Any]] = []
    not_delivered: list[str] = []
    call_warnings: list[str] = []
    message_warnings: list[str] = []
    body_chars = 0
    first_error: MailqueryError | None = None
    stopped = False

    def _remaining(index: int) -> list[str]:
        return [str(entry["written"]) for entry in entries[index + 1 :]]

    def _size(
        messages: list[dict[str, Any]],
        failures: list[dict[str, Any]],
        undelivered: list[str],
        warnings: list[str],
    ) -> int:
        payload = {
            "messages": messages,
            "failed": failures,
            "not_delivered": undelivered,
            "warnings": warnings,
        }
        return json_utf8_size(
            build_success_envelope("show", payload, generated_at=generated_at),
            compact=compact,
        )

    for index, entry in enumerate(entries):
        written = str(entry["written"])
        if stopped:
            # Past the cap every remaining uid is listed without being read, whatever
            # its state: the position of each uid is decided in the order asked.
            not_delivered.append(written)
            continue
        if entry["error"] is not None:
            failure = _show_failure(entry)
            if delivered and max_bytes is not None:
                if _size(delivered, [*failed, failure], _remaining(index), call_warnings + message_warnings) > max_bytes:
                    stopped = True
                    not_delivered.append(written)
                    continue
            failed.append(failure)
            if first_error is None:
                first_error = entry["error"]
            continue
        driver = str(entry["driver"])
        instance = opened.get(driver)
        try:
            result = run_show(
                instance if driver == native_name else None,
                config,
                entry["native"],
                driver=driver,
                drivers=None if driver == native_name else opened,
                native=native_name,
                url_mode=_url_mode(config, args),
                fields=getattr(args, "fields_selection", None),
                show_native_id=bool(getattr(args, "show_native_id", False)),
                keep_quoted=bool(getattr(args, "keep_quoted", False)),
                max_bytes=max_bytes,
                compact=compact,
                generated_at=generated_at,
            )
        except MailqueryError as exc:
            if exc.code not in _SHOW_UID_ERRORS:
                raise
            entry["error"] = exc
            failure = _show_failure(entry)
            if delivered and max_bytes is not None:
                if _size(delivered, [*failed, failure], _remaining(index), call_warnings + message_warnings) > max_bytes:
                    stopped = True
                    not_delivered.append(written)
                    continue
            failed.append(failure)
            if first_error is None:
                first_error = exc
            continue
        message = result["message"]
        body_length = len(str(message.get("body_text") or ""))
        if SHOW_BODY_TOTAL_CHARS and body_length and body_chars + body_length > SHOW_BODY_TOTAL_CHARS:
            stopped = True
            not_delivered.append(written)
            continue
        new_message_warnings = [str(warning) for warning in result.get("message_warnings", ())]
        if delivered and max_bytes is not None:
            candidate = _size(
                [*delivered, message],
                failed,
                _remaining(index),
                call_warnings + message_warnings + new_message_warnings,
            )
            if candidate > max_bytes:
                stopped = True
                not_delivered.append(written)
                continue
        body_chars += body_length
        delivered.append(message)
        for warning in result.get("call_warnings", ()):
            if warning not in call_warnings:
                call_warnings.append(str(warning))
        message_warnings.extend(new_message_warnings)
    if not delivered:
        if first_error is not None:
            raise first_error
        raise MailqueryError(
            "E_USAGE",
            "no message was delivered",
            "split the uids into several calls",
        )
    return {
        "messages": delivered,
        "failed": failed,
        "not_delivered": not_delivered,
        "warnings": call_warnings + message_warnings,
    }
```

Nota: `run_show` recibe `max_bytes`, `compact` y `generated_at` sin usarlos para el corte (los helpers de M01 quedan en `output.py`); no hace falta cambiar `search.py`. La lectura del uid que desborda sí ocurre (y por eso sus warnings se descartan y el uid posterior no se lee), como exige `UT-SR-22.02`/`.06`.

### 1.3. Orden de opciones de `show` (`_SHOW_VALUE_OPTIONS`)

`_reorder_show_argv` mueve los uids al final, pero solo sabe que `--fields` consume un valor (`_SHOW_VALUE_OPTIONS`). Con `show --max-bytes 4096 --fields headers UID`, el `4096` se trata como uid y argparse responde `argument --max-bytes: expected one argument`. Corregir:

```python
_SHOW_VALUE_OPTIONS = ("--fields", "--max-bytes")
```

Es un defecto preexistente de `show-varios-uid` que M01 no cubrió; con esta corrección el orden de las opciones deja de importar, como el resto de la CLI. `UT-SR-22.04` usa `show --fields headers --max-bytes N`, que funciona incluso sin la corrección; la corrección es para la especificación, no para los tests.

## 2. Documentos compartidos

- `docs/changes/tope-de-bytes.md`: M02 contribuye a **RC-11** (convivencia del corte de `show` con el tope de 60.000 caracteres, `failed[]` y `not_delivered[]`) y **RC-16** (AC-114 y la parte `show` de AC-115). Ambas filas siguen en `pendiente`: M02 no las completa sola (M03/M04 y la integración del lote también contribuyen). No se propone cambiar su estado.
- `docs/tests/search.md`: la definición de `UT-SR-22` (encabezado en la línea 251 y tabla de casos) ya no lleva la marca `[pendiente]` en el commit base; no hace falta quitarla. Los seis casos quedan cubiertos por los métodos `test_ut_sr_22_01`…`test_ut_sr_22_06` de `tests/test_search.py`.
- `docs/tests/acceptance-matrix.md`: sin cambios; ya referencia `UT-SR-22` para AC-114 y `UT-SR-22.06` para AC-115.