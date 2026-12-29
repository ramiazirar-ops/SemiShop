<#
.SYNOPSIS
    Remet SemiShop dans l'etat initial en une commande : recharge un jeu de donnees.

.DESCRIPTION
    Charge le jeu choisi dans metier_db puis dans referentiel_db (psql dans le conteneur
    PostgreSQL). Chaque fichier vide ses tables, remet les identites et la sequence des
    references de commande, puis insere. L'operation est repetable ; elle ne supprime ni
    conteneur ni volume et ne redemarre aucun service.

.PARAMETER Jeu
    standard   : 12 produits, 2 clients, aucune commande (etat initial, defaut)
    etendu     : 262 produits, 2 clients, 20 commandes
    volumineux : 2 000 produits, 3 000 clients, 30 000 commandes (genere au besoin ;
                 mot de passe commun des comptes de charge : la variable d'environnement
                 MOT_DE_PASSE_CHARGE, ou Recette-Charge-2026 si elle est vide)

.EXAMPLE
    .\reinitialiser.ps1
    .\reinitialiser.ps1 -Jeu etendu
#>
[CmdletBinding()]
param(
    [ValidateSet('standard', 'etendu', 'volumineux')]
    [string]$Jeu = 'standard',
    [string]$Container = 'semishop-postgres',
    [string]$DbUser = 'semishop'
)

$ErrorActionPreference = 'Stop'
Set-Location -Path $PSScriptRoot

function Write-Step($msg) { Write-Host "==> $msg" -ForegroundColor Cyan }

# --- 1. La pile doit tourner ---
$modeErreur = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
docker info *> $null
$dockerRepond = ($LASTEXITCODE -eq 0)
$ErrorActionPreference = $modeErreur
if (-not $dockerRepond) {
    Write-Host "Docker ne repond pas. Demarrez Docker Desktop, puis lancez : .\start.ps1"
    exit 1
}
$running = docker ps --filter "name=^${Container}$" --format '{{.Names}}'
if (-not $running) {
    Write-Host "La pile n'est pas demarree. Lancez d'abord : .\start.ps1"
    exit 1
}

# --- 3. Jeu volumineux : generation si absent ---
$dossierJeu = Join-Path $PSScriptRoot "infra/postgres/jeux/$Jeu"
$fichierComptes = Join-Path $PSScriptRoot 'donnees/utilisateurs-charge.json'
if ($Jeu -eq 'volumineux' -and -not ((Test-Path (Join-Path $dossierJeu 'metier.sql')) -and (Test-Path $fichierComptes))) {
    if (-not $env:MOT_DE_PASSE_CHARGE) {
        $env:MOT_DE_PASSE_CHARGE = 'Recette-Charge-2026'
        Write-Host "  MOT_DE_PASSE_CHARGE absent : mot de passe des comptes de charge = $env:MOT_DE_PASSE_CHARGE"
    }
    Write-Step "Generation du jeu volumineux"
    python (Join-Path $PSScriptRoot 'outils/generer_jeu_volumineux.py')
    if ($LASTEXITCODE -ne 0) { throw "Echec de la generation du jeu volumineux (code $LASTEXITCODE)." }
}

# --- 2. Chargement : metier puis referentiel ---
function Import-Jeu([string]$Base, [string]$Fichier) {
    $source = Join-Path $dossierJeu $Fichier
    if (-not (Test-Path $source)) { throw "Fichier de jeu introuvable : $source" }
    Write-Step "Chargement de $Fichier dans $Base"
    docker cp $source "${Container}:/tmp/jeu.sql"
    if ($LASTEXITCODE -ne 0) { throw "Copie impossible vers le conteneur (code $LASTEXITCODE)." }
    docker exec $Container psql -q -o /dev/null -v ON_ERROR_STOP=1 -U $DbUser -d $Base -f /tmp/jeu.sql
    $code = $LASTEXITCODE
    docker exec $Container rm -f /tmp/jeu.sql | Out-Null
    if ($code -ne 0) { throw "Echec du chargement de $Fichier (psql code $code)." }
}

Import-Jeu 'metier_db' 'metier.sql'
Import-Jeu 'referentiel_db' 'referentiel.sql'

# --- 4. Comptages ---
$produits = (docker exec $Container psql -tAq -U $DbUser -d referentiel_db -c "SELECT count(*) FROM produit").Trim()
$clients = (docker exec $Container psql -tAq -U $DbUser -d metier_db -c "SELECT count(*) FROM client").Trim()
$commandes = (docker exec $Container psql -tAq -U $DbUser -d metier_db -c "SELECT count(*) FROM commande").Trim()
Write-Host "  produits : $produits ; clients : $clients ; commandes : $commandes"
Write-Host "Etat initial retabli : jeu $Jeu." -ForegroundColor Green
