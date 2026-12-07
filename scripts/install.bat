@echo off
rem ==========================================================================
rem mailquery deployment helper - Windows wrapper for install.ps1
rem
rem Usage: scripts\install.bat [options]
rem        (options are forwarded to install.ps1: -DryRun, -NoConfig, ...)
rem ==========================================================================
setlocal
echo warning: this installer is deprecated. 1>&2
echo   Install mailquery from PyPI with "pipx install mailquery" or "uv tool install mailquery", 1>&2
echo   then use "mailquery init", "mailquery mcp install" and "mailquery skill install". 1>&2
set "MAILQUERY_DEPRECATION_SHOWN=1"
set "SCRIPT_DIR=%~dp0"
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT_DIR%install.ps1" %*
exit /b %ERRORLEVEL%
