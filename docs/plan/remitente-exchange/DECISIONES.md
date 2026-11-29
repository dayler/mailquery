# Decisiones, riesgos y respuestas del dueño — remitente-exchange

## Decisiones abiertas

Ninguna.

## Decisiones aplicadas

- **D-01.** La unidad `docs/changes/remitente-exchange.md` no crea IDs `AC-<n>` en el PRD (`IDs: Crea: —`), pero define once criterios de aceptación en lista. El plan les asigna los identificadores internos `CR-01` a `CR-11` en el mismo orden, solo para trazabilidad dentro de `docs/plan/remitente-exchange/`. No pasan al PRD ni a los comentarios de código ni de tests.
- **D-02.** `src/mailquery/__init__.py` no cambia: `develop` ya anuncia `3.0.0a4` (sin publicar) y la unidad es `3.0.0 (menor)`, por lo que se suma a la versión en curso según `docs/changes/PROTOCOLO.md`.
- **D-03.** `.github/workflows/tests.yml` no cambia: ya corre solo en `pull_request` y `push` a `develop`, con `concurrency: cancel-in-progress: true` y `timeout-minutes` de 20 y 15 minutos.
- **D-04.** Los nuevos casos de test se añaden a los grupos existentes `OL-01` (`docs/tests/outlook-runtime.md`) y `OL-16` (`docs/tests/outlook-data.md`), y no como grupos paralelos, siguiendo la regla "Un ID, un comportamiento" de `docs/tests/TEST-CATALOG.md`. Ambos archivos quedan por debajo del tope de 300 líneas.
- **D-05.** Los tres milestones se ejecutan en serie en un único lote (`feature/remitente-exchange-lote-1`): M02 depende del proxy y del doble de M01, M03 valida el driver completo de M02, y los tres tocan `tests/test_outlook.py`.
- **D-06.** Normalización de EntryID en el driver: `PR_SENDER_ENTRYID` llega como binario (`bytes`/`bytearray`/`memoryview`) desde la tabla y desde `PropertyAccessor` (o como `str`), mientras que `Account.CurrentUser.EntryID`, `Recipient.EntryID` y los parámetros de `NameSpace.CompareEntryIDs` son cadenas hexadecimales. El driver normaliza ambos casos con `_entry_key` (`outlook.py`): un valor binario pasa a hexadecimal en mayúsculas y un valor de texto se recorta y se pasa a mayúsculas. Se usa `_entry_key` y no `_hex` porque `_hex` solo convierte binarios y devolvería `""` para un EntryID que llegue como texto, el mismo valor que un EntryID ausente: la regla 2 se saltaría en silencio. Esa cadena normalizada es la clave de la caché en memoria por comando, y un EntryID vacío no dispara la regla 2.
- **D-07.** Tratamiento de errores COM en la regla 2: al leer `Account.CurrentUser` / `CurrentUser.EntryID` / `Account.SmtpAddress`, al leer `Recipient.EntryID` y al llamar a `NameSpace.CompareEntryIDs`, el driver captura `outlook_com.ComCallError` y trata ese elemento como "sin coincidencia" (sin error ni warning). `E_CLIENT_TIMEOUT` (RF-31) y `E_INTERNAL` (violación de lista blanca) no son `ComCallError` y siguen propagándose.
- **D-08.** Solo cuentan las cuentas Exchange (`AccountType == OL_EXCHANGE`) con `SmtpAddress` no vacía y `CurrentUser.EntryID` legible y no vacío. Las identidades se cargan en el orden de `session.Accounts` una única vez por comando y solo la primera vez que un remitente o destinatario sin dirección SMTP y con EntryID necesita la regla 2. Al comparar, se detiene en la primera cuenta que coincide.
- **D-09.** Modelado de `CompareEntryIDs` en el doble (`tests/fakes/outlook.py`): el doble admite que un mismo usuario tenga formas distintas de EntryID (por ejemplo, la de `Account.CurrentUser.EntryID` y una forma alternativa en `PR_SENDER_ENTRYID` o `Recipient.EntryID`, tal como observó la captura real) mediante una relación de equivalencia configurable en `FakeOutlook`, además de la igualdad hexadecimal sin distinción de mayúsculas.

## Riesgos

- **R-01. Aviso de Object Model Guard al leer `Account.CurrentUser`.** `Account.CurrentUser` es una lectura de direcciones vigilada por el Object Model Guard. Mitigación: ya cubierta por el chequeo `object_model_guard` de `doctor`, el timeout de RF-31 y la carga perezosa (solo cuando hace falta la regla 2).
- **R-02. Coincidencia falsa en `OL-16.03` o en goldens existentes.** Si el doble asignara por defecto `sender_entry_id` igual al del usuario de la cuenta a items que antes probaban `address: ""` (como `no_smtp` en `item_matrix`), cambiarían los resultados existentes. Mitigación: `ItemSpec.sender_entry_id` y `RecipientSpec.entry_id` son `None` por defecto; solo los casos nuevos los rellenan.
- **R-03. Desfase entre `READONLY_MEMBERS` y `OOM_MEMBERS`.** `test_ol_01_01` exige igualdad exacta entre `outlook_com.READONLY_MEMBERS` y `tests.fakes.outlook.OOM_MEMBERS`, y entre `READONLY_METHODS` y `_METHODS` de cada clase del doble. Mitigación: ambos cambios van juntos en M01.
- **R-04. Regresión en el barrido `OL-30`.** Añadir miembros nuevos a la lista blanca no debe abrir ningún miembro de la libreta de direcciones ni introducir asignaciones o mutaciones. Mitigación: M03 extiende el barrido de `OL-30` con un item que dispara la regla 2 y comprueba 0 mutaciones, 0 asignaciones y miembros invocados ⊆ lista blanca.

- **R-05. Forma normalizada de EntryID solo verificada contra el doble.** Nadie ejecutó `NameSpace.CompareEntryIDs` contra un Outlook real en esta implementación: los grupos `SMOKE` están saltados porque la máquina es macOS y no hay Outlook clásico ni COM. Que el EntryID en mayúsculas que produce `_entry_key` sea el que `CompareEntryIDs` acepta está verificado solo contra el doble y contra la captura de solo lectura de la unidad, no contra una llamada real. Riesgo aceptado por el lead (pregunta I-09 de la revisión): antes de dar la unidad por cerrada en Windows hay que ejecutar un `SMOKE` en un host Windows con Outlook clásico; queda anotado como deuda en `REGISTRO.md`.

## Respuestas del dueño

Ninguna por ahora.
