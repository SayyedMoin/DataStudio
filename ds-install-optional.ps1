[CmdletBinding()]
param([string] $ProfileName = $env:DS_VSCODE_PROFILE)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'tools/common.ps1')
$installed = @(Get-DsInstalled)
foreach ($id in ($DsManifest.optional + $DsManifest.heavy)) {
    if ($installed -contains $id) { Write-Host "Already listed: $id"; continue }
    if ($DsManifest.heavy -contains $id) {
        Write-Warning "$id is not recommended on 8 GB."
        $answer = Read-Host "Type INSTALL to explicitly confirm $id, or Enter to skip"
        if ($answer -cne 'INSTALL') { continue }
    } else {
        $answer = Read-Host "Install $id into $($DsProfile)? [y/N]"
        if ($answer -notmatch '^(y|yes)$') { continue }
    }
    Install-DsExtension $id
    $installed = @(Get-DsInstalled)
    if ($installed -notcontains $id) { throw "Extension not listed in profile $DsProfile : $id" }
}
