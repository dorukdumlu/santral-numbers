# Asks for the two keys without showing them, then sends the turns. The keys stay in this PowerShell window only.
#   powershell -ExecutionPolicy Bypass -File streaming\run.ps1 -Data <data folder> [-Trial]
param([Parameter(Mandatory = $true)][string]$Data, [switch]$Trial)
$ErrorActionPreference = 'Stop'
foreach ($name in 'SONIOX_API_KEY', 'DEEPGRAM_API_KEY') {
    $typed = Read-Host "$name (hidden)" -AsSecureString
    $plain = (New-Object System.Net.NetworkCredential('', $typed)).Password.Trim()
    if (-not $plain) { throw "$name is empty" }
    Set-Item "env:$name" $plain
}
$env:SANTRAL_DATA = $Data
$extra = @(); if ($Trial) { $extra = @('--trial') }
python -X utf8 "$PSScriptRoot\client.py" @extra
exit $LASTEXITCODE
