# Estructura de la documentación

#### DOC-14 — Estructura del PRD

Requisitos: — (estructura de la documentación) · Archivo: `tests/test_prd_structure.py`

**Tabla: Casos de DOC-14**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | B | Ningún archivo de `docs/prd/` supera 300 líneas. |
| .02 | P | Cada sección del Índice de la portada tiene un solo encabezado, en el archivo de su prefijo. |
| .03 | P | Los IDs O, CU, RF, RNF, ADR y AC son únicos y sin huecos en su capítulo dueño, y la portada tiene los próximos libres. |
| .04 | P | Toda referencia de sección de los capítulos corresponde a un encabezado. |
| .05 | P | Todo enlace relativo de `docs/prd/` apunta a un archivo existente y no lleva ancla. |
| .06 | P | La portada enlaza a todos los archivos de `docs/prd/`. |
| .07 | P | Toda tabla tiene su línea `**Tabla: …**`. |
| .08 | N | Ningún archivo de `docs/prd/` cita un plan. |
| .09 | P | Todo archivo de `docs/prd/` tiene frontmatter con `aliases` y la etiqueta `prd`. |
| .10 | P | Los términos del glosario están en orden alfabético dentro de cada grupo. |
| .11 | N | Ningún archivo de `docs/prd/` empieza por BOM. |


#### DOC-15 — Estructura de las unidades de cambio

Requisitos: — (estructura de la documentación) · Archivo: `tests/test_changes_structure.py`

**Tabla: Casos de DOC-15**

| Caso | Tipo | Verifica |
|---|---|---|
| .01 | P | `docs/changes/` no tiene subcarpetas; los nombres de archivo de las unidades son válidos; las unidades y la plantilla tienen frontmatter con `aliases` y la etiqueta `cambio`, sin BOM. |
| .02 | P | Las unidades y la plantilla tienen título y un valor por campo de la cabecera (Tipo, Base, Fecha, Aprobación, Paquete); en las unidades, cada valor tiene su formato (la versión del paquete, sin sufijo de pre-release) y la clase del paquete es una de las que la tabla "Clases de cambio del paquete" del protocolo admite para el tipo de la unidad; las dos tablas de tipos del protocolo y la plantilla nombran los mismos tipos. |
| .03 | P | Las unidades y la plantilla tienen exactamente las secciones del protocolo, en su orden. |
| .04 | P | El estado de cada unidad tiene una forma válida; un borrador no tiene aprobación y los demás estados tienen quién aprobó y la fecha; una errata nunca está `implementado`; la plantilla es un borrador sin aprobación. |
| .05 | P | La sección "IDs" tiene las líneas "Crea" y "Elimina", con rangos válidos; los borradores solo crean marcadores y las demás unidades no tienen marcadores; en una unidad abierta, los IDs de "Crea" son exactamente los IDs nuevos que la unidad define con un párrafo que empieza por el ID en negrita, los criterios de aceptación en "Criterios de aceptación" y los demás en "Requerimiento", sin contar los que crea una unidad abierta de la que depende; en una unidad abierta sin dependencias abiertas, cada ID de "Elimina" está definido en el PRD; la plantilla tiene las dos líneas; los IDs reservados continúan desde los próximos libres de la portada, sin huecos ni repetidos. |
| .06 | P | "Dependencias" es `Ninguna` o una lista de nombres de unidad; una unidad abierta solo depende de unidades que existen, distintas de ella y sin ciclos. |
| .07 | P | Las unidades y la plantilla tienen contenido en "Requerimiento" y en "Criterios de aceptación", y ninguna línea cita un plan. |
| .08 | P | "Conciliación con el PRD" es `Ninguna`, solo en una unidad de tipo `defecto`, o la tabla "Conciliación con el PRD" con las columnas del protocolo (ID, Contrato, Archivo, Ancla, Qué cambia, Estado), al menos una fila, IDs `RC-01`… sin huecos y contrato y cambio sin vaciar; el estado de cada fila es uno de los que el protocolo admite para el estado de la unidad; en una unidad abierta, cada fila nombra un archivo del PRD entre comillas invertidas y al menos un ancla, y la fila de un archivo `(nuevo)` lleva `—`; en una unidad abierta sin dependencias abiertas, el archivo existe y cada ancla selecciona exactamente una línea suya (un ID, la línea que lo define; un texto, la línea que empieza por él o cuya primera celda empieza por él), y un archivo `(nuevo)` aún no existe. La plantilla trae la tabla con una fila `pendiente`. |
| .09 | P | "Checklist de conciliación" tiene la tabla con sus columnas, IDs `CL-01`… sin huecos, ninguna celda vacía y estados válidos; empieza por los ítems de la tabla "Ítems comunes del checklist de conciliación" del protocolo, en su orden; ningún ítem está `pendiente` en una unidad conciliada. La plantilla lista exactamente los ítems comunes. |
| .10 | P | "Documentos consumidores" es `Ninguno` o una lista con estados válidos, y ninguno está `pendiente` en una unidad implementada o conciliada. |
| .11 | P | Toda tabla del protocolo, de la plantilla y de las unidades tiene su línea `**Tabla: …**`. |
| .12 | P | Unidades de ejemplo válidas de cada forma (aprobada con IDs nuevos y decisiones, que depende de una conciliada que creó el mismo ID en su época; dependiente que define más IDs, dependiente con un ancla en un ID de su dependencia, borrador con marcadores, criterio de aceptación con ID, eliminación de un ID del PRD, filas en distinto estado, ancla de texto y contenido nuevo, archivo nuevo, implementada, sin documentos consumidores, errata, versión de parche, defecto sin conciliación, checklist con ítems propios o que no aplican, y conciliada) no producen ningún problema. |
| .13 | N | Cada defecto de estructura de una unidad de ejemplo lo informa su comprobación. |

