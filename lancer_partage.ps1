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

if (-not $env:PORT) {
    $env:PORT = "5000"
}

$alreadyRunning = Get-NetTCPConnection -LocalPort ([int]$env:PORT) -State Listen -ErrorAction SilentlyContinue

if ($alreadyRunning) {
    Write-Host ""
    Write-Host "Un serveur ecoute deja sur le port $($env:PORT), il est reutilise."
}
else {
    if (-not $env:APP_PASSWORD) {
        $password = Read-Host "Mot de passe pour l'acces web (laisser vide pour aucun)"
        $env:APP_PASSWORD = $password
    }

    Write-Host ""
    Write-Host "Demarrage du serveur d'inventaire (en arriere-plan)..."
    $server = Start-Process -FilePath python -ArgumentList "app.py" -WorkingDirectory $scriptDir -WindowStyle Hidden -PassThru

    $ready = $false
    for ($i = 0; $i -lt 10; $i++) {
        Start-Sleep -Milliseconds 500
        try {
            $response = Invoke-WebRequest -Uri "http://127.0.0.1:$($env:PORT)/" -UseBasicParsing -TimeoutSec 2
            if ($response.StatusCode -eq 200) {
                $ready = $true
                break
            }
        }
        catch {
        }
    }

    if (-not $ready) {
        Write-Host "Le serveur ne repond pas sur le port $($env:PORT). Consultez serveur.log."
        exit 1
    }
    Write-Host "Serveur pret (PID $($server.Id))."
}

Write-Host ""
Write-Host "Demarrage du tunnel ngrok..."
Write-Host "Le lien public sera affiche ci-dessous (https://....ngrok-free.dev)."
Write-Host "Partagez ce lien avec les personnes hors du reseau."
Write-Host "Le serveur reste actif meme si vous fermez cette fenetre."
Write-Host "Pour tout arreter : powershell -ExecutionPolicy Bypass -File .\arreter_serveur.ps1"
Write-Host ""

& $ngrokPath http "127.0.0.1:$($env:PORT)"
