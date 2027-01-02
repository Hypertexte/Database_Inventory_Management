$ErrorActionPreference = "Stop"

$pythonProcesses = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -like 'python*' -and $_.CommandLine -match 'app\.py' }

foreach ($process in $pythonProcesses) {
    Write-Host "Arret du serveur d'inventaire (PID $($process.ProcessId))..."
    Stop-Process -Id $process.ProcessId -Force -ErrorAction SilentlyContinue
}

$ngrokProcesses = Get-Process ngrok -ErrorAction SilentlyContinue
foreach ($process in $ngrokProcesses) {
    Write-Host "Arret de ngrok (PID $($process.Id))..."
    Stop-Process -Id $process.Id -Force -ErrorAction SilentlyContinue
}

if (-not $pythonProcesses -and -not $ngrokProcesses) {
    Write-Host "Rien a arreter."
}
