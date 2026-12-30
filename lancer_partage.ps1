$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptDir

$envPath = [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path", "User")
$env:Path = $envPath

$ngrokCmd = Get-Command ngrok -ErrorAction SilentlyContinue
if (-not $ngrokCmd) {
    Write-Host "ngrok est introuvable. Installez-le avec :"
    Write-Host "  winget install --id Ngrok.Ngrok -e"
    exit 1
}

$ngrokPath = $ngrokCmd.Source

if (-not $env:APP_PASSWORD) {
    $password = Read-Host "Mot de passe pour l'acces web (laisser vide pour aucun)"
    if ($password) {
        $env:APP_PASSWORD = $password
    }
}

if (-not $env:PORT) {
    $env:PORT = "5000"
}

$alreadyRunning = Get-NetTCPConnection -LocalPort ([int]$env:PORT) -State Listen -ErrorAction SilentlyContinue
$server = $null

if ($alreadyRunning) {
    Write-Host ""
    Write-Host "Un serveur ecoute deja sur le port $($env:PORT), il est reutilise."
} else {
    Write-Host ""
    Write-Host "Demarrage du serveur d'inventaire..."
    $server = Start-Process -FilePath python -ArgumentList "app.py" -PassThru -NoNewWindow
}

try {
    if ($server) {
        Start-Sleep -Seconds 2
    }
    Write-Host ""
    Write-Host "Demarrage du tunnel ngrok..."
    Write-Host "Le lien public sera affiche ci-dessous (https://....ngrok-free.app)."
    Write-Host "Partagez ce lien avec les personnes hors du reseau."
    Write-Host "Appuyez sur Ctrl+C pour arreter."
    Write-Host ""
    & $ngrokPath http $env:PORT
}
finally {
    if ($server -and -not $server.HasExited) {
        Stop-Process -Id $server.Id -Force -ErrorAction SilentlyContinue
    }
    Write-Host ""
    Write-Host "Serveur arrete."
}
