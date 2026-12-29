---
aliases: ["Sección 13", "Despliegue e instalación"]
tags: [prd]
---

## 13. Despliegue e instalación

### 13.1 Requisitos

**Tabla: Requisitos de instalación por plataforma**

| Requisito | macOS | Windows |
|-----------|-------|---------|
| Sistema | macOS con Apple Mail (store `V9`/`V10`/`V11`; `V10` validada) | Windows 10/11 x64 |
| Cliente | Apple Mail; no necesita estar abierto | Outlook **clásico** 16.0 (x86 o x64), en ejecución y con un perfil cargado; cuentas Exchange en modo caché y las demás con su archivo de datos en un disco local (§15.7) |
| Python | ≥ 3.11 (el intérprete que use `pipx`) | ≥ 3.11 (el intérprete que use `pipx`) |
| `pipx` | Instalado (instrucciones en el README) | Instalado (instrucciones en el README) |
| Dependencias de runtime | `css-inline` `~=0.23.1` (ADR-33; la instala `pipx`) | `css-inline` `~=0.23.1` (ADR-33) y `pywin32` (ADR-14); las instala `pipx` |
| Permisos | **Acceso total al disco (FDA)** para la app que ejecuta la CLI (§16.1) | Misma sesión interactiva y mismo nivel de integridad que Outlook: un proceso elevado o un servicio de Windows no ve el Outlook del usuario y obtiene `E_CLIENT_NOT_RUNNING`; Object Model Guard sin avisos (§12.8) |
| Plugins por defecto | `apple_mail` y `outlook` se instalan con `mailquery` como plugins independientes registrados por entry points `mailquery.backends`; cualquier otro plugin se añade con `pipx inject mailquery <paquete>` | `apple_mail` y `outlook` se instalan con `mailquery` como plugins independientes registrados por entry points `mailquery.backends`; cualquier otro plugin se añade con `pipx inject mailquery <paquete>` |

### 13.2 Instalación

El canal principal de distribución es PyPI: se instala con `pipx install mailquery` o `uv tool install mailquery` en ambas plataformas (ADR-08). La instalación desde el repositorio clonado con `pipx install .` queda como opción de desarrollo. El paquete instala por defecto los plugins `apple_mail` y `outlook` y los registra, como a cualquier otro, en el grupo de entry points `mailquery.backends` (RF-33, RF-113); cualquier otro plugin se añade al mismo entorno con `pipx inject mailquery <paquete>`; cualquier comando crea `~/.mailquery` y sus subdirectorios si no existen (los instaladores ya lo crean al sembrar `config.toml`); `mailquery doctor` valida el entorno.

El paquete Python incluye como recursos embebidos accesibles en ejecución mediante `importlib.resources` la plantilla de configuración (`config.example.toml`) y la skill del harness (`SKILL.md`), sincronizadas con `docs/config.example.toml` y `skills/mailquery/SKILL.md` respectivamente (RF-101). Estos recursos permiten que `mailquery init`, `mailquery mcp install` y `mailquery skill install` funcionen sin el repositorio clonado.

Los scripts de instalación del repositorio —`scripts/install.sh`, `scripts/install.ps1`, `scripts/install.bat`, `skills/install.sh` y `skills/install.ps1`— se mantienen funcionales y actualizados, pero quedan **deprecados**: muestran un aviso en su salida indicando que el método recomendado es instalar desde PyPI y usar `mailquery init`, `mailquery mcp install` y `mailquery skill install` (RF-101).

Al terminar, `install.ps1` comprueba que `pywin32` quedó instalado y que `mailquery -v` muestra `outlook` en `drivers:`; si la comprobación falla, muestra el problema con el hint `pipx reinstall mailquery` y termina con un código distinto de 0.

Después de instalar, ejecuta `mailquery init` para crear `~/.mailquery/config.toml` de forma guiada, declarar al menos una cuenta y validar el entorno. Usa `mailquery config` para gestionar cuentas, carpetas adicionales y opciones sin editar TOML a mano (§15, RF-105, RF-106).

### 13.3 Actualización y desinstalación

Se actualiza con `pipx reinstall mailquery` o `pipx upgrade mailquery` (o `uv tool upgrade mailquery`) y se desinstala con `pipx uninstall mailquery`. Desinstalar no borra `~/.mailquery` (estado, logs, caché de adjuntos, caché de ids nativos y configuración); el usuario puede borrarlo a mano o con `scripts/install.sh --uninstall --purge` (macOS/Linux) o `scripts\install.ps1 -Uninstall -Purge` (Windows).

Actualizar un plugin dentro de la API 1 no cambia `config.toml`, `state.json` ni la caché de adjuntos. Desinstalarlo deja sus bloques `[scope]` en `E_DRIVER_UNKNOWN`, pero su cursor en `cursors` y su anillo se conservan intactos, sin error; la caché de adjuntos y sus filas de la caché de ids nativos se conservan (§11.2, RF-115). Si están declarados los plugins estándar `apple_mail` u `outlook`, ambos se actualizan con `mailquery`.

**Actualización de seguridad de `css-inline`** (contenido de los README, RF-65). Ante un aviso de seguridad de `css-inline`, el usuario sigue estos pasos. La fuente de los avisos es la página de avisos del repositorio (<https://github.com/Stranger6667/css-inline/security/advisories>), y la versión que corrige cada uno, la sección "Security" del changelog (<https://github.com/Stranger6667/css-inline/blob/master/CHANGELOG.md>): un aviso del repositorio puede no aparecer en PyPI ni en las bases de vulnerabilidades que consulta `pip-audit`, y puede no indicar la versión corregida.

1. **Ver la versión instalada** (línea `Version:`):

   ```bash
   pipx runpip mailquery show css-inline
   ```

2. **Comparar** esa versión con las versiones afectadas y la corregida que indica el aviso. Si la instalada no está afectada, no hay que hacer nada.
3. **Si la corrección es un parche dentro del rango de `mailquery`** (`0.23.x`), instalarlo sin reinstalar `mailquery` y comprobar:

   ```bash
   pipx runpip mailquery install --upgrade "css-inline~=0.23.1"
   pipx runpip mailquery show css-inline
   mailquery show <uid>    # comprobar con un mensaje HTML
   ```

   `pipx reinstall mailquery` también instala el último parche permitido.
4. **Si la corrección solo existe en una versión menor posterior** (`0.24` o más), actualizar `mailquery` cuando una versión amplíe el rango (`git pull` y después `pipx reinstall mailquery`). Si el aviso es crítico y no se puede esperar, se puede forzar la versión corregida, sabiendo que esa combinación no está probada y que `pip` mostrará un aviso de conflicto de dependencias:

   ```bash
   pipx runpip mailquery install "css-inline==<versión corregida>"
   mailquery show <uid>    # comprobar con un mensaje HTML
   ```

   Si `css-inline` falla, `mailquery` sigue funcionando: convierte el HTML sin pasar las hojas `<style>` a línea (RF-53), así que solo se pierde la omisión del texto oculto por hojas de estilo. La próxima `pipx reinstall mailquery` vuelve a una versión dentro del rango.
5. **Volver atrás** si una versión nueva da problemas:

   ```bash
   pipx runpip mailquery install "css-inline==<versión anterior>"
   ```

### 13.4 Notas de permisos

Permisos: §13.1 y §16.1. En ambos casos, verificar con `mailquery doctor` tras actualizar el intérprete, el sistema o el cliente.

---
