*** Settings ***
Documentation       Exemples d'API : le catalogue renvoie une liste, la passerelle est en bonne sante.
Resource            ../resources/commun.resource
Suite Setup         Ouvrir Session Api
Suite Teardown      Fermer Sessions Api


*** Test Cases ***
Le catalogue renvoie une liste de produits
    [Tags]    api    exemple
    ${reponse}=    GET On Session    ${ALIAS_API}    /catalogue/produits    params=page=0&taille=5    expected_status=200
    ${corps}=    Set Variable    ${reponse.json()}
    Dictionary Should Contain Key    ${corps}    contenu
    ${est_liste}=    Evaluate    isinstance($corps["contenu"], list)
    Should Be True    ${est_liste}

La sante de la passerelle repond
    [Tags]    api    exemple
    ${reponse}=    GET On Session    ${ALIAS_RACINE}    /actuator/health    expected_status=200
    ${corps}=    Set Variable    ${reponse.json()}
    Should Be Equal    ${corps}[status]    UP
