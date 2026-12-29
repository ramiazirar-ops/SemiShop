<#
.SYNOPSIS
    Detruit la plateforme SemiShop : conteneurs, reseau, volumes.

.DESCRIPTION
    Arrete et supprime tous les services (avec ou sans supervision), le reseau et,
    par defaut, les volumes (donnees PostgreSQL, Prometheus et Grafana). Utilisez -KeepVolumes
    pour conserver les donnees.

.PARAMETER Images
    Supprime aussi les quatre images construites pour cette plateforme.

.PARAMETER KeepVolumes
    Conserve les volumes Docker.

.PARAMETER Yes
    Ne demande pas de confirmation (mode non interactif).

.EXAMPLE
    .\destroy.ps1
    .\destroy.ps1 -Images -Yes
    .\destroy.ps1 -KeepVolumes
#>
[CmdletBinding()]
param(
    [switch]$Images,
    [switch]$KeepVolumes,
    [switch]$Yes
)

# On poursuit meme si une etape n'a rien a supprimer.
$ErrorActionPreference = 'Continue'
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

# --- Confirmation ---
$volMsg = if ($KeepVolumes) { "les volumes seront CONSERVES" } else { "les volumes (bases de donnees) seront SUPPRIMES" }
$imgMsg = if ($Images) { " ; les images de la plateforme seront SUPPRIMEES" } else { "" }
if (-not $Yes) {
    Write-Warn2 "Destruction complete de SemiShop : $volMsg$imgMsg."
    $ans = Read-Host "Confirmer ? (tapez 'oui')"
    if ($ans -ne 'oui') { Write-Host "Annule."; return }
}

# --- Tous les fichiers compose, quel que soit le mode lance ---
$files = @(
    '-f', 'docker-compose.yml',
    '-f', 'docker-compose.observability.yml'
)

Write-Step "Arret et suppression des conteneurs et du reseau"
$downArgs = @('down', '--remove-orphans')
if (-not $KeepVolumes) { $downArgs += '-v' }
docker compose @files @downArgs
Write-Ok "docker compose down effectue."

# --- Conteneurs semishop-* residuels ---
$leftover = docker ps -aq --filter 'name=^semishop-(postgres|catalogue|commandes|passerelle|boutique|prometheus|grafana)$'
if ($leftover) {
    Write-Step "Suppression des conteneurs residuels de SemiShop"
    docker rm -f @($leftover) *> $null
    Write-Ok "Residuels supprimes."
}

# --- Images (optionnel) ---
if ($Images) {
    Write-Step "Suppression des images de la plateforme"
    $imgs = docker compose @files config --images | Where-Object { $_ -like 'semishop/*' } | Sort-Object -Unique
    if ($imgs) { docker rmi -f @($imgs) *> $null; Write-Ok "Images supprimees : $($imgs -join ', ')." }
    else { Write-Host "  (aucune image a supprimer)" }
}

Write-Host ''
Write-Ok "SemiShop detruit. Pour relancer : .\start.ps1 -Fresh -Build"
