[CmdletBinding()]
param(
    [switch] $InstallExtensions,
    [string] $ProfileName = $env:DS_VSCODE_PROFILE,
    [switch] $SkipExtensions
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'tools/common.ps1')
Push-Location -LiteralPath $PSScriptRoot
try {
    $uv = Find-DsProgram 'uv'
    if (-not $uv) {
        Write-Host 'uv is missing. Installing astral-sh.uv with winget before creating the Python 3.12 environment.'
        $winget = Find-DsProgram 'winget'
        if (-not $winget) { throw 'Install App Installer (winget) and restart the terminal.' }
        & $winget install --id astral-sh.uv --exact --source winget
        if ($LASTEXITCODE -ne 0) { throw 'winget did not install uv. Check the output and retry.' }
        if ($env:OS -eq 'Windows_NT') {
            $env:Path = @($env:Path, [Environment]::GetEnvironmentVariable('Path','User'),
                [Environment]::GetEnvironmentVariable('Path','Machine'),
                (Join-Path $env:LOCALAPPDATA 'Microsoft/WinGet/Links')) -join ';'
        }
        $uv = Find-DsProgram 'uv'
        if (-not $uv) { throw 'Restart the VS Code terminal so it sees uv, then rerun bootstrap.ps1.' }
    }
    $pin = (Get-Content -Raw .python-version).Trim()
    if ($pin -ne '3.12') { throw 'Restore .python-version to 3.12.' }
    if ($env:UV_PROJECT_ENVIRONMENT) { throw 'Unset UV_PROJECT_ENVIRONMENT in this terminal so uv uses local .venv.' }
    if (Test-Path -LiteralPath '.venv') {
        if (-not (Test-Path '.venv/pyvenv.cfg') -or
            -not (Select-String -Quiet -Path .venv/pyvenv.cfg -Pattern '^uv =') -or
            -not (Select-String -Quiet -Path .venv/pyvenv.cfg -Pattern '^version_info = 3\.12(\.|$)')) {
            throw 'This .venv is not a uv 3.12 environment. Move it aside and retry. Nothing was removed.'
        }
    }
    & $uv python install $pin --no-bin
    if ($LASTEXITCODE -ne 0) { throw 'uv could not install its managed Python 3.12 interpreter.' }
    & $uv sync --managed-python --python $pin --locked --no-build
    if ($LASTEXITCODE -ne 0) { throw 'uv sync failed. Check uv.lock, connectivity and wheel support.' }
    $python = Get-DsPython
    & $python -B -c "from doctor import check_runtime; print(check_runtime())"
    if ($LASTEXITCODE -ne 0) { throw 'Managed .venv check failed. Check the Python version and uv installation directory.' }
    if (-not (Test-Path -LiteralPath '.env')) {
        [IO.File]::Copy((Join-Path $PSScriptRoot '.env.example'), (Join-Path $PSScriptRoot '.env'), $false)
        Write-Host 'Created .env with the 8 GB machine defaults.'
    }
    if ($InstallExtensions -and $SkipExtensions) { throw 'Choose only one extension flag.' }
    if ($InstallExtensions) {
        Write-Host "NEEDS-DEVICE-CHECK: code --install-extension ... --profile $DsProfile. Check the imported profile."
        $installed = @(Get-DsInstalled)
        $missing = @($DsManifest.core | Where-Object { $installed -notcontains $_ })
        if ($missing.Count -gt 0) {
            foreach ($id in $missing) { Install-DsExtension $id }
            $installed = @(Get-DsInstalled)
            $missing = @($DsManifest.core | Where-Object { $installed -notcontains $_ })
            if ($missing.Count -gt 0) { throw "Not in $DsProfile after installation: $($missing -join ', ')" }
        } else { Write-Host 'Core extensions already listed. No install calls.' }
    }
    if (-not $InstallExtensions) { Write-Host 'Python-only setup. No VS Code CLI calls.' }
    Write-Host 'Next: run .\doctor.ps1 and follow SMOKE_TEST.md.'
} finally {
    Pop-Location
}
