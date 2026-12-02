@echo off
rem ==========================================================================
rem Project agent-skill symlink helper - Windows wrapper for install-agents.ps1
rem
rem Usage: scripts\install-agents.bat [options]
rem        (options are forwarded to install-agents.ps1: -Yes, -DryRun, -Remove)
rem ==========================================================================
setlocal
set "SCRIPT_DIR=%~dp0"

where pwsh.exe >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    pwsh.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT_DIR%install-agents.ps1" %*
    exit /b %ERRORLEVEL%
)

where powershell.exe >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT_DIR%install-agents.ps1" %*
    exit /b %ERRORLEVEL%
)

echo error: PowerShell ^(pwsh.exe or powershell.exe^) is required to run install-agents.ps1. 1>&2
exit /b 1
