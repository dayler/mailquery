<#
.SYNOPSIS
    Create project symlinks in .claude\skills pointing to .agents\skills.

.DESCRIPTION
    Discovers skills under <repo>\.agents\skills\<name>\SKILL.md and creates
    relative directory symlinks under <repo>\.claude\skills\<name> so tools that
    only read .claude\skills share the same skill definitions without copying.

    Verifies prerequisites first (source skills directory and, on Windows,
    Developer Mode or Administrator privileges required for symlinks), then asks
    for confirmation before modifying the project directory.

.PARAMETER Yes
    Create (or remove with -Remove) symlinks without prompting.

.PARAMETER Force
    Replace an existing conflicting file, directory, or symlink.

.PARAMETER DryRun
    Show planned actions without modifying the filesystem.

.PARAMETER Remove
    Remove symlinks in .claude\skills that point to .agents\skills.

.PARAMETER Help
    Show this help message and exit.

.EXAMPLE
    .\scripts\install-agents.ps1

.EXAMPLE
    .\scripts\install-agents.ps1 -Yes
#>
[CmdletBinding()]
param(
    [switch]$Yes,
    [switch]$Force,
    [switch]$DryRun,
    [switch]$Remove,
    [switch]$Help
)

$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
$SrcRoot = Join-Path (Join-Path $RepoRoot ".agents") "skills"
$TargetRoot = Join-Path (Join-Path $RepoRoot ".claude") "skills"
$IsWindowsHost = ($env:OS -eq "Windows_NT")

function Show-Usage {
    Write-Host @'
Usage: powershell -NoProfile -ExecutionPolicy Bypass -File scripts\install-agents.ps1 [options]

Create project symlinks in .\.claude\skills pointing to .\.agents\skills.

Options:
  -Yes       Create (or remove with -Remove) without prompting.
  -Force     Replace an existing conflicting file, directory, or symlink.
  -DryRun    Show planned actions without modifying the filesystem.
  -Remove    Remove symlinks in .\.claude\skills that point to .\.agents\skills.
  -Help      Show this help and exit.

Exit codes: 0 success or cancelled by user, 1 dependency/filesystem error.
'@
}

if ($Help) {
    Show-Usage
    exit 0
}

function Test-WindowsSymlinkCapability {
    if (-not $IsWindowsHost) {
        return $true
    }
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = [Security.Principal.WindowsPrincipal]::new($identity)
    if ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        return $true
    }
    try {
        $regPath = "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\AppModelUnlock"
        $val = Get-ItemPropertyValue -Path $regPath -Name "AllowDevelopmentWithoutDevLicense" -ErrorAction Stop
        if ($val -eq 1) {
            return $true
        }
    } catch {
        # Developer Mode registry value is absent when Developer Mode is disabled.
    }
    return $false
}

function Assert-Dependencies {
    if (-not $Remove -and -not (Test-Path -LiteralPath $SrcRoot -PathType Container)) {
        Write-Host "error: source skills directory not found: $SrcRoot" -ForegroundColor Red
        exit 1
    }
    if (-not $Remove -and -not $DryRun -and -not (Test-WindowsSymlinkCapability)) {
        Write-Host "error: Windows requires Developer Mode or an Administrator shell to create symlinks." -ForegroundColor Red
        Write-Host "Enable Developer Mode in Settings -> System -> For developers, or run an elevated terminal."
        exit 1
    }
}

function Get-Skills {
    $items = @()
    foreach ($dir in (Get-ChildItem -LiteralPath $SrcRoot -Directory | Sort-Object Name)) {
        $skillFile = Join-Path $dir.FullName "SKILL.md"
        if (Test-Path -LiteralPath $skillFile -PathType Leaf) {
            $items += $dir.Name
        }
    }
    return $items
}

function Confirm-Action {
    param([string]$PromptText)
    if ($Yes) {
        return $true
    }
    try {
        $reply = Read-Host -Prompt $PromptText
    } catch {
        Write-Host "Non-interactive input detected without -Yes. Aborted."
        return $false
    }
    return ($reply -match '^(y|yes)$')
}

function Get-RelativeLinkTarget {
    param([string]$Name)
    if ($IsWindowsHost) {
        return "..\..\.agents\skills\$Name"
    }
    return "../../.agents/skills/$Name"
}

function New-DirectorySymlink {
    param(
        [string]$Path,
        [string]$Target
    )
    if ($IsWindowsHost) {
        $output = & cmd.exe /c "mklink /D `"$Path`" `"$Target`"" 2>&1
        if ($LASTEXITCODE -ne 0) {
            throw ($output -join [Environment]::NewLine)
        }
        return
    }
    New-Item -ItemType SymbolicLink -Path $Path -Target $Target | Out-Null
}

function Remove-ExistingEntry {
    param([IO.FileSystemInfo]$Item)
    if ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
        if ($Item.PSIsContainer) {
            [IO.Directory]::Delete($Item.FullName)
        } else {
            [IO.File]::Delete($Item.FullName)
        }
        return
    }
    Remove-Item -LiteralPath $Item.FullName -Recurse -Force
}

function Invoke-RemoveSymlinks {
    if (-not (Test-Path -LiteralPath $TargetRoot -PathType Container)) {
        Write-Host "Nothing to remove: $TargetRoot does not exist."
        return
    }
    if (-not $DryRun) {
        if (-not (Confirm-Action "Remove project skill symlinks from $TargetRoot? [y/N]")) {
            Write-Host "Aborted. No symlinks removed."
            return
        }
    }

    $removed = 0
    foreach ($item in (Get-ChildItem -LiteralPath $TargetRoot -Force)) {
        if (-not ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            continue
        }
        $target = $item.Target
        if ($target -is [array]) { $target = $target[0] }
        if ($target -like "*\.agents\skills\*" -or $target -like "*/.agents/skills/*") {
            if ($DryRun) {
                Write-Host "would remove: $($item.FullName) -> $target"
            } else {
                Remove-ExistingEntry -Item $item
                Write-Host "removed: $($item.FullName)"
            }
            $removed++
        }
    }

    if (-not $DryRun) {
        $claudeDir = Join-Path $RepoRoot ".claude"
        if ((Test-Path -LiteralPath $TargetRoot) -and @(Get-ChildItem -LiteralPath $TargetRoot -Force).Count -eq 0) {
            Remove-Item -LiteralPath $TargetRoot -Force
        }
        if ((Test-Path -LiteralPath $claudeDir) -and @(Get-ChildItem -LiteralPath $claudeDir -Force).Count -eq 0) {
            Remove-Item -LiteralPath $claudeDir -Force
        }
    }

    if ($removed -eq 0) {
        Write-Host "No matching symlinks found in $TargetRoot."
    }
}

function Invoke-InstallSymlinks {
    $skills = Get-Skills
    if ($skills.Count -eq 0) {
        Write-Host "error: no skills with SKILL.md found under $SrcRoot" -ForegroundColor Red
        exit 1
    }

    Write-Host "Source skills: $SrcRoot"
    Write-Host "Target path:   $TargetRoot"
    Write-Host "Skills found:"
    foreach ($name in $skills) {
        $rel = Get-RelativeLinkTarget $name
        Write-Host "  - $name ($rel)"
    }

    if (-not $DryRun) {
        if (-not (Confirm-Action "Create symlinks in $TargetRoot for this project? [y/N]")) {
            Write-Host "Aborted. No symlinks created."
            return
        }
        if (-not (Test-Path -LiteralPath $TargetRoot -PathType Container)) {
            New-Item -ItemType Directory -Path $TargetRoot -Force | Out-Null
        }
    }

    foreach ($name in $skills) {
        $dest = Join-Path $TargetRoot $name
        $relTarget = Get-RelativeLinkTarget $name
        $existing = Get-Item -LiteralPath $dest -Force -ErrorAction SilentlyContinue

        if ($null -ne $existing) {
            $isReparse = [bool]($existing.Attributes -band [IO.FileAttributes]::ReparsePoint)
            if ($isReparse) {
                $current = $existing.Target
                if ($current -is [array]) { $current = $current[0] }
                if ($current -eq $relTarget) {
                    Write-Host "ok:      $dest -> $relTarget (already linked)"
                    continue
                }
            }
            if (-not $Force) {
                Write-Host "skip:    $dest already exists (use -Force to replace)"
                continue
            }
            if ($DryRun) {
                Write-Host "would replace: $dest -> $relTarget"
                continue
            }
            Remove-ExistingEntry -Item $existing
        }

        if ($DryRun) {
            Write-Host "would link: $dest -> $relTarget"
        } else {
            New-DirectorySymlink -Path $dest -Target $relTarget
            Write-Host "linked:  $dest -> $relTarget"
        }
    }
}

Assert-Dependencies
if ($Remove) {
    Invoke-RemoveSymlinks
} else {
    Invoke-InstallSymlinks
}
