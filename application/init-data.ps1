<#
.SYNOPSIS
    Charge un jeu de donnees SemiShop (alias de reinitialiser.ps1).

.DESCRIPTION
    Meme script, meme comportement que .\reinitialiser.ps1 : les options sont transmises telles quelles.

.PARAMETER Jeu
    standard (defaut), etendu ou volumineux.

.EXAMPLE
    .\init-data.ps1 -Jeu etendu
#>
[CmdletBinding()]
param(
    [ValidateSet('standard', 'etendu', 'volumineux')]
    [string]$Jeu = 'standard',
    [string]$Container = 'semishop-postgres',
    [string]$DbUser = 'semishop'
)

$ErrorActionPreference = 'Stop'
& (Join-Path $PSScriptRoot 'reinitialiser.ps1') @PSBoundParameters
exit $LASTEXITCODE
