# Asks for the keys without showing them, then sends the turns. The keys stay in this PowerShell window only.
#   powershell -ExecutionPolicy Bypass -File streaming\run.ps1 -Data <data folder> [-Trial] [-Only deepgram|soniox]
param([Parameter(Mandatory = $true)][string]$Data, [switch]$Trial, [ValidateSet('soniox', 'deepgram')][string]$Only)
$ErrorActionPreference = 'Stop'
$keys = @{ soniox = 'SONIOX_API_KEY'; deepgram = 'DEEPGRAM_API_KEY' }; $arms = @{ soniox = @('soniox'); deepgram = @('nova', 'flux') }
$use = if ($Only) { @($Only) } else { 'soniox', 'deepgram' }
foreach ($name in $use | ForEach-Object { $keys[$_] }) {
    $typed = Read-Host "$name (hidden)" -AsSecureString
    $plain = (New-Object System.Net.NetworkCredential('', $typed)).Password.Trim()
    if (-not $plain) { throw "$name is empty" }
    Set-Item "env:$name" $plain
}
$env:SANTRAL_DATA = $Data
$extra = @('--arms') + @($use | ForEach-Object { $arms[$_] }); if ($Trial) { $extra += '--trial' }
python -X utf8 "$PSScriptRoot\client.py" @extra
exit $LASTEXITCODE
