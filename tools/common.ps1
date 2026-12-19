# Shared PowerShell helpers. Keep ASCII source for Windows PowerShell 5.1.
$DsManifest = Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot 'extensions.json') | ConvertFrom-Json
$DsProfile = $DsManifest.profile
if (-not [string]::IsNullOrWhiteSpace($ProfileName)) { $DsProfile = $ProfileName }
if ($DsProfile -notmatch '^[\p{L}\p{N}][\p{L}\p{N} ._-]*$') {
    throw 'Use a simple profile name with letters, numbers, spaces, dots, hyphens or underscores.'
}

function Find-DsProgram([string] $Name) {
    $entry = Get-Command -Name $Name -CommandType Application -ErrorAction SilentlyContinue |
        Select-Object -First 1
    if ($entry) { return $entry.Source }
}

function Get-DsInstalled {
    $cli = Find-DsProgram 'code'
    if (-not $cli) { throw 'Missing code on PATH. Repair Microsoft VS Code PATH and restart the terminal.' }
    $ids = & $cli --list-extensions --profile $DsProfile
    if ($LASTEXITCODE -ne 0) { throw "Profile not found or not readable: $DsProfile. Import the profile first and use -ProfileName with the exact name." }
    return @($ids | ForEach-Object { $_.Trim() } | Where-Object { $_ -match '^[\w-]+\.[\w-]+$' })
}

function Install-DsExtension([string] $Id) {
    if (($DsManifest.core + $DsManifest.optional + $DsManifest.heavy) -notcontains $Id) {
        throw "Extension outside the manifest: $Id"
    }
    $cli = Find-DsProgram 'code'
    Write-Host "Installing $Id into $DsProfile"
    & $cli --install-extension $Id --profile $DsProfile
    if ($LASTEXITCODE -ne 0) { throw "Could not install $Id. Check the Marketplace and profile $DsProfile." }
}

function Get-DsPython {
    if ($env:OS -eq 'Windows_NT') { return (Join-Path $PSScriptRoot '../.venv/Scripts/python.exe') }
    return (Join-Path $PSScriptRoot '../.venv/bin/python')
}
