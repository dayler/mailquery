# Review fixes: proposed catalog rows

Propuestas de filas para `docs/tests/search.md` surgidas de la corrección revisada. El orquestador las aplica al conciliar.

## UT-SR-32 — filas nuevas

**Tabla: Casos propuestos para UT-SR-32**

| Caso | Tipo | Verifica |
|---|---|---|
| .14 | P | `search --since 7d --cursor <token>` por la CLI con un `s` de hace unos dos años y `commands.search.max_age = "1y"` ⇒ exit `4` y `E_TIME_OUT_OF_RANGE`; la prueba falla si el cursor no llega a `validate_time_window_max_age` desde `_enforce_search_max_age`. |
| .15 | P | `_max_bytes_length` sobre una página de varios cientos de filas que no cabe entera: el número de veces que se construye el payload candidato no supera `ceil(log2(n - 1)) + 2` y la longitud entregada queda entre `1` y `n - 1`, lo que distingue la búsqueda binaria del escaneo lineal. |
