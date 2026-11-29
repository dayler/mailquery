# Registro de ejecución — tope-de-bytes

Solo lo escribe el orquestador. Se actualiza al cerrar cada milestone y cada lote, y en cada relanzamiento.

**Tabla: Registro de ejecución**

| Fecha | Milestone o lote | Estado anterior → nuevo | Resultado de la suite | Evidencia | HITL / notas |
|---|---|---|---|---|---|
| 2026-11-28 | Validación del plan (`--check`) | sin validar → bloqueado | — | — | Revisión 1/3: V-02..V-05 corregidos; V-01 (bloqueante) abierto por dependencias `show-varios-uid` y `salida-compacta` sin conciliar en `develop` (D-01). |
| 2026-11-29 | Validación del plan (resolución HITL de V-01) | bloqueado → listo | — | — | Dueño rechaza V-01 como bloqueante del plan (criterio de `salida-compacta`); fase 0 permanece 🔴 hasta conciliar `show-varios-uid` y `salida-compacta` en `develop` (D-01). |
| 2026-11-29 | Aprobación del plan (`--approve`) | sin aprobar → aprobado | — | — | Aprobado por Ariel Salazar Hinojosa. Fase 0 permanece 🔴 por D-01 (`show-varios-uid` y `salida-compacta` sin conciliar en `develop`). |
| 2026-11-29 | Cambio pedido por el dueño (D-02) | aprobado → aprobado | — | — | Añadida como última tarea de fase 3 subir `__version__` en `src/mailquery/__init__.py` a `3.0.0a5` (regla de pre-release de `PROTOCOLO.md`). |
