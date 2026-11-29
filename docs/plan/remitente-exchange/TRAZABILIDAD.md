# Trazabilidad — remitente-exchange

Los IDs `CR-01` a `CR-11` numeran en orden los once criterios de aceptación de `docs/changes/remitente-exchange.md` (D-01). Ninguno es un ID del PRD.

**Tabla: Criterio → milestone → tests → estado**

| Criterio | Qué exige | Milestone | Tests | Estado |
|---|---|---|---|---|
| CR-01 | Item de Enviados con remitente `EX`, sin `PR_SENDER_SMTP_ADDRESS` y `PR_SENDER_ENTRYID` igual al del usuario de cuenta A ⇒ `from.address` de A con el `name` del item, en `search`, `new` y `show` | M02 (driver), M03 (CLI) | `OL-16.04`, `OL-16.10` | 🟢 |
| CR-02 | El mismo item en otra carpeta de A, en un PST y en el store de otra cuenta B da la dirección de A | M02 | `OL-16.05` | 🟢 |
| CR-03 | Item con `PR_SENDER_SMTP_ADDRESS` distinta de la dirección de la cuenta conserva la del item | M02 | `OL-16.06` (guarda del orden de reglas, emparejada con el mismo remitente sin dirección SMTP que sí resuelve) | 🟢 |
| CR-04 | Remitente `EX` sin dirección SMTP cuyo EntryID no es el de ningún usuario de cuenta ⇒ `address: ""` y conserva `name`; sin dirección interna de Exchange | M02 | `OL-16.03` | 🟢 |
| CR-05 | Destinatario `to` o `cc` de tipo `EX`, sin `PR_SMTP_ADDRESS` y con `EntryID` igual al del usuario de una cuenta ⇒ dirección de esa cuenta; sin coincidencia ⇒ `""` | M02 | `OL-16.07` | 🟢 |
| CR-06 | `search --from <dirección de A>` devuelve los items completados por la regla 2 y `--group-by domain` los cuenta en el dominio de A | M03 | `OL-16.11`, `OL-16.12` (`--to`, `--cc`, `--group-by from`) | 🟢 |
| CR-07 | Una cuenta cuya `CurrentUser` falla no completa direcciones; exit 0 y sin warnings nuevos | M02 (driver), M03 (CLI) | `OL-16.08`, `OL-16.10`, `OL-16.12` (cuenta sin dirección) | 🟢 |
| CR-08 | Un comando que no necesita la regla 2 no lee ninguna identidad, y cada EntryID distinto se compara como mucho una vez con cada identidad por comando | M02 | `OL-16.09`, `OL-16.12` (dos identidades) | 🟢 |
| CR-09 | El proxy acepta `Account.CurrentUser`, `Recipient.EntryID` y `NameSpace.CompareEntryIDs`, y rechaza con `E_INTERNAL` `AddressEntry`, `GetExchangeUser` y el resto de la libreta | M01 | `OL-01.01`, `OL-01.04`, `OL-01.05` | 🟢 |
| CR-10 | La salida en macOS no cambia | M03 | `UT-SR-*`, `TC-01`, `TC-02` (goldens de macOS intactos) | 🟢 |
| CR-11 | La suite completa pasa | M03 | Suite completa + `OL-30` + `TC-03` | 🟢 |
