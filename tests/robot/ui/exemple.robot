*** Settings ***
Documentation       Exemples d'interface : l'accueil s'affiche, la page de connexion expose ses champs.
Resource            ../resources/commun.resource
Test Setup          Ouvrir Navigateur
Test Teardown       Fermer Navigateur


*** Test Cases ***
La page d'accueil s'affiche
    [Tags]    ui    exemple
    Title Should Be    SemiShop
    Wait Until Element Is Visible    css:h1
    Page Should Contain Element    id:ns-nav

La page de connexion expose ses champs
    [Tags]    ui    exemple
    Go To    ${URL_BASE}/connexion
    Wait Until Element Is Visible    id:email
    Page Should Contain Element    id:password
    Page Should Contain Element    css:[data-testid="btn-connexion"]
