# Añade el monitor al inicio del usuario de Windows.
# Ejecútalo una vez desde PowerShell: .\install_autostart.ps1
$projectPath = Split-Path -Parent $PSCommandPath
$pythonPath = (Get-Command python -ErrorAction Stop).Source
$startupPath = [Environment]::GetFolderPath('Startup')
$launcherPath = Join-Path $startupPath 'PolitiSignal AI Monitor.vbs'
$workerPath = Join-Path $projectPath 'monitor_worker.py'

function Escape-VbsString([string]$value) {
    return $value.Replace('"', '""')
}

$command = '"{0}" "{1}"' -f $pythonPath, $workerPath
$vbs = @"
Set shell = CreateObject("WScript.Shell")
shell.CurrentDirectory = "$(Escape-VbsString $projectPath)"
shell.Run "$(Escape-VbsString $command)", 0, False
"@
Set-Content -LiteralPath $launcherPath -Value $vbs -Encoding ASCII -ErrorAction Stop
Write-Host "Monitor configurado para iniciarse automáticamente al entrar en Windows."
