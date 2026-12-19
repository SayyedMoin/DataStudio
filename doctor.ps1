[CmdletBinding()]
param([switch] $Portable, [string] $ProfileName = $env:DS_VSCODE_PROFILE)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'tools/common.ps1')
$python = Get-DsPython
if (-not (Find-DsProgram 'uv')) {
    Write-Host 'FAIL  uv | Fix: run .\bootstrap.ps1 to install uv via winget.'
    exit 1
}
if (-not (Test-Path -LiteralPath $python)) {
    Write-Host 'FAIL  uv environment | Fix: run .\bootstrap.ps1 to create .venv. System Python is never used.'
    exit 1
}
$flags = @('--profile', $DsProfile)
if ($Portable) { $flags += '--portable' }
& $python -B (Join-Path $PSScriptRoot 'doctor.py') @flags
exit $LASTEXITCODE
