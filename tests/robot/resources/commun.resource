*** Settings ***
Library     SeleniumLibrary
Library     RequestsLibrary
Library     Collections
Library     String


*** Variables ***
# Valeurs lues dans l'environnement (alimente par lancer.py depuis .env).
${URL_BASE}             %{SEMISHOP_URL=http://localhost}
${NAVIGATEUR}           %{SEMISHOP_NAVIGATEUR=chrome}
${SANS_AFFICHAGE}       %{SEMISHOP_SANS_AFFICHAGE=true}
${ALIAS_API}            semishop
${ALIAS_RACINE}         semishop-racine


*** Keywords ***
Ouvrir Navigateur
    [Documentation]    Ouvre le navigateur choisi, sans affichage si SANS_AFFICHAGE vaut true.
    [Arguments]    ${url}=${URL_BASE}
    ${nav}=    Convert To Lower Case    ${NAVIGATEUR}
    ${sans}=    Convert To Lower Case    ${SANS_AFFICHAGE}
    IF    $sans == 'true' and $nav == 'firefox'
        Open Browser    ${url}    firefox    options=add_argument("-headless")
    ELSE IF    $sans == 'true'
        Open Browser    ${url}    ${nav}    options=add_argument("--headless=new")
    ELSE
        Open Browser    ${url}    ${nav}
    END
    Set Window Size    1366    768
    Set Selenium Timeout    10 seconds

Fermer Navigateur
    Close All Browsers

Ouvrir Session Api
    [Documentation]    Cree deux sessions HTTP : l'API (prefixe /api) et la racine de la passerelle (points de sante).
    Create Session    ${ALIAS_API}    ${URL_BASE}/api    headers=${{ {"Accept": "application/json"} }}
    Create Session    ${ALIAS_RACINE}    ${URL_BASE}    headers=${{ {"Accept": "application/json"} }}

Fermer Sessions Api
    Delete All Sessions
