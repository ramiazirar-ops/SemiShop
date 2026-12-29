<#
.SYNOPSIS
    Lance la plateforme SemiShop (Docker Compose).

.DESCRIPTION
    Enveloppe autour de docker compose : creation du .env, volume propre,
    construction des images, attente de l'etat "healthy" et affichage des adresses.

.PARAMETER Mode
    base : passerelle, boutique, catalogue, commandes et PostgreSQL (defaut)
    obs  : base + Prometheus + Grafana
    full : identique a obs

.PARAMETER Fresh
    Repart sur un volume propre (docker compose down -v). Recommande au premier lancement.

.PARAMETER Build
    (Re)construit les images avant de demarrer.

.PARAMETER Seed
    Charge le jeu de donnees etendu (262 produits) apres le demarrage, par .\init-data.ps1.

.PARAMETER Down
    Arrete la plateforme (avec -Fresh : supprime aussi les volumes) et s'arrete.

.EXAMPLE
    .\start.ps1 -Fresh -Build
    .\start.ps1 -Mode obs -Build -Seed
    .\start.ps1 -Down -Fresh
#>
[CmdletBinding()]
param(
    [ValidateSet('base', 'obs', 'full')]
    [string]$Mode = 'base',
    [switch]$Fresh,
    [switch]$Build,
    [switch]$Seed,
    [switch]$Down,
    [int]$WaitTimeout = 300
)

$ErrorActionPreference = 'Stop'
Set-Location -Path $PSScriptRoot

function Write-Step($msg) { Write-Host "==> $msg" -ForegroundColor Cyan }
function Write-Ok($msg)   { Write-Host "OK  $msg" -ForegroundColor Green }
function Write-Warn2($msg){ Write-Host "!!  $msg" -ForegroundColor Yellow }

# --- Pre-requis : Docker ---
$modeErreur = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
docker info *> $null
$dockerRepond = ($LASTEXITCODE -eq 0)
$ErrorActionPreference = $modeErreur
if (-not $dockerRepond) { throw "Docker ne repond pas. Demarrez Docker Desktop." }

# --- Fichiers compose selon le mode ---
$files = @('-f', 'docker-compose.yml', '-f', 'docker-compose.override.yml')
if ($Mode -in @('obs', 'full')) { $files += @('-f', 'docker-compose.observability.yml') }

# --- Arret demande ---
if ($Down) {
    Write-Step "Arret de la plateforme (Mode=$Mode)"
    if ($Fresh) { docker compose @files down -v --remove-orphans } else { docker compose @files down --remove-orphans }
    Write-Ok "Plateforme arretee."
    return
}

# --- .env ---
if (-not (Test-Path '.env')) {
    Copy-Item '.env.example' '.env'
    Write-Ok "Fichier .env cree depuis .env.example."
}

# --- Dossier des comptes de charge (monte dans la passerelle) ---
New-Item -ItemType Directory -Force -Path (Join-Path $PSScriptRoot 'donnees') | Out-Null

# --- Volume propre ---
if ($Fresh) {
    Write-Step "Volumes propres (down -v)"
    docker compose @files down -v --remove-orphans
}

# --- Demarrage ---
Write-Step "Demarrage de SemiShop (Mode=$Mode, Build=$($Build.IsPresent), attente ${WaitTimeout}s)"
$upArgs = @('up', '-d', '--wait', '--wait-timeout', "$WaitTimeout")
if ($Build) { $upArgs += '--build' }

docker compose @files @upArgs
$upExit = $LASTEXITCODE
if ($upExit -ne 0) {
    Write-Warn2 "Certains services ne sont pas 'healthy' dans le delai imparti (code $upExit). Consultez : docker compose logs <service>"
}

# --- Etat ---
Write-Step "Etat des conteneurs"
docker compose @files ps --format 'table {{.Name}}\t{{.Status}}'

# --- Jeu de donnees optionnel ---
if ($Seed) {
    Write-Step "Chargement du jeu de donnees etendu"
    & (Join-Path $PSScriptRoot 'init-data.ps1') -Jeu etendu
}

# --- Adresses ---
$port = 80
if (Test-Path '.env') {
    $ligne = Select-String -Path '.env' -Pattern '^HTTP_PORT=(\d+)' | Select-Object -First 1
    if ($ligne) { $port = [int]$ligne.Matches[0].Groups[1].Value }
}
$base = if ($port -eq 80) { 'http://localhost' } else { "http://localhost:$port" }
Write-Host ''
Write-Step "Acces"
Write-Host "  Boutique              : $base/" -ForegroundColor White
Write-Host "  API (passerelle)      : $base/api/..." -ForegroundColor White
Write-Host "  Catalogue (direct)    : http://localhost:8081/" -ForegroundColor White
Write-Host "  Commandes (direct)    : http://localhost:8082/" -ForegroundColor White
if ($Mode -in @('obs', 'full')) {
    $portGrafana = 3000
    if (Test-Path '.env') {
        $ligneGrafana = Select-String -Path '.env' -Pattern '^GRAFANA_PORT=(\d+)' | Select-Object -First 1
        if ($ligneGrafana) { $portGrafana = [int]$ligneGrafana.Matches[0].Groups[1].Value }
    }
    Write-Host "  Prometheus            : http://localhost:9090/" -ForegroundColor White
    Write-Host "  Grafana               : http://localhost:$portGrafana/" -ForegroundColor White
}
Write-Host ''
if ($upExit -eq 0) {
    Write-Ok "SemiShop demarre. Identifiants de recette : voir la fiche d'environnement."
} else {
    Write-Warn2 "SemiShop n'est pas entierement demarre (voir ci-dessus). Identifiants de recette : voir la fiche d'environnement."
    exit $upExit
}
