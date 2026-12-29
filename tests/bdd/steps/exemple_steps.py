"""Etapes de l'exemple : un contrat entre le .feature et le code Python."""

from behave import given, then, when

from config import parametres


@given("l'application joignable")
def etape_application_joignable(context):
    parametres.exiger("SEMISHOP_URL")


@when("je demande la premiere page du catalogue")
def etape_demander_catalogue(context):
    context.reponse = context.session.get(
        context.url_api + "/catalogue/produits",
        params={"page": 0, "taille": 5},
        timeout=context.delai,
    )


@then("la reponse a le statut {statut:d}")
def etape_verifier_statut(context, statut):
    assert context.reponse.status_code == statut, (
        "statut attendu %s, obtenu %s" % (statut, context.reponse.status_code)
    )


@then("la reponse contient une liste de produits")
def etape_verifier_liste(context):
    corps = context.reponse.json()
    assert isinstance(corps.get("contenu"), list), "champ 'contenu' absent ou non liste"
