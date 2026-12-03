---
aliases: ["Sección 20 (introducción)", "Introducción a los criterios de aceptación"]
tags: [prd]
---

#### Introducción a los criterios de aceptación

El producto se acepta cuando cumple todo lo siguiente:

1. **Solo lectura en macOS:** tras ejecutar todos los comandos sobre un store, ningún archivo del store cambia de contenido ni de `mtime` y no aparece ningún archivo nuevo en él.
2. **Solo lectura en Windows:** ningún comando modifica items, carpetas ni stores de Outlook, lo lanza ni provoca descargas; toda operación fuera de la lista blanca se rechaza antes de llegar a Outlook (§9.3); y tras ejecutar todos los comandos contra el Outlook real, los contadores de no leídos del alcance no cambian.
3. **Plugins, adjuntos, contenido no confiable, salida a medida, agrupación por conversación, servidor MCP, log JSON, reintento del lock, campos de `--fields` en el servidor MCP, varios mensajes por llamada en `show`, cuerpo sin texto citado, salida compacta y `mailbox` como cadena, tope de bytes por respuesta y filtros de exclusión en `search`:** los criterios AC-01…AC-122.