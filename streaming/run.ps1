# Asks for the keys without showing them, then sends the turns. The keys stay in this PowerShell window only.
#   powershell -ExecutionPolicy Bypass -File streaming\run.ps1 -Data <data folder> [-Trial] [-Only deepgram|soniox] [-Clean]
param([Parameter(Mandatory = $true)][string]$Data, [switch]$Trial, [switch]$Clean, [ValidateSet('soniox', 'deepgram')][string]$Only)
$ErrorActionPreference = 'Stop'
$keys = @{ soniox = 'SONIOX_API_KEY'; deepgram = 'DEEPGRAM_API_KEY' }; $arms = @{ soniox = @('soniox'); deepgram = @('nova', 'flux', 'flux16') }
if ($Clean) { $Only = 'deepgram' }                                 # clean.py: Nova and Flux on FLEURS
$use = if ($Only) { @($Only) } else { 'soniox', 'deepgram' }
foreach ($name in $use | ForEach-Object { $keys[$_] }) {
    $typed = Read-Host "$name (hidden)" -AsSecureString
    $plain = (New-Object System.Net.NetworkCredential('', $typed)).Password.Trim()
    if (-not $plain) { throw "$name is empty" }
    Set-Item "env:$name" $plain
}
$env:SANTRAL_DATA = $Data
if ($Clean) { python -X utf8 "$PSScriptRoot\clean.py" send; exit $LASTEXITCODE }
$run = @('--arms') + @($use | ForEach-Object { $arms[$_] })
python -X utf8 "$PSScriptRoot\client.py" @run --trial          # ten turns per arm; does nothing when they are stored already
if ($Trial -or $LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
python -X utf8 "$PSScriptRoot\client.py" @run
exit $LASTEXITCODE
