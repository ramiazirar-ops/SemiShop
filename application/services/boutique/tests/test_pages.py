import html

from fastapi.testclient import TestClient

from tests.conftest import se_connecter
from tests.fausse_passerelle import EtatFaux


def test_accueil_titre_et_selection(navigateur: TestClient):
    reponse = navigateur.get("/")
    assert reponse.status_code == 200
    assert "<title>SemiShop</title>" in reponse.text
    assert reponse.text.count('data-testid="btn-ajouter"') == 4
    assert "Selection du moment" in reponse.text


def test_alt_de_la_photo_est_le_libelle(navigateur: TestClient):
    texte = navigateur.get("/catalogue").text
    assert 'alt="Produit numero 1"' in texte


def test_page_inconnue_rendue_en_200(navigateur: TestClient):
    reponse = navigateur.get("/nimporte-quoi")
    assert reponse.status_code == 200
    assert "Page introuvable" in reponse.text


def test_fichier_statique_absent_est_un_404(navigateur: TestClient):
    assert navigateur.get("/static/css/absent.css").status_code == 404


def test_css_et_photo_servis_localement(navigateur: TestClient):
    assert navigateur.get("/static/css/app.css").status_code == 200
    assert navigateur.get("/products/3155b56fd25eb363.jpg").status_code == 200
    assert navigateur.get("/favicon.svg").status_code == 200


def test_sante(navigateur: TestClient):
    assert navigateur.get("/actuator/health").json() == {"status": "UP"}


def test_catalogue_pagination(navigateur: TestClient):
    texte = navigateur.get("/catalogue").text
    assert texte.count('<article class="ns-card">') == 12
    assert 'aria-label="Page suivante"' in texte
    assert 'role="search"' in texte


def test_catalogue_sans_resultat(navigateur: TestClient):
    texte = navigateur.get("/catalogue?q=zzzz").text
    assert "Aucun produit ne correspond a votre recherche." in texte


def test_produit_indisponible_bouton_desactive(navigateur: TestClient):
    texte = navigateur.get("/produits/4").text
    assert "Ce produit est actuellement indisponible" in texte
    assert "disabled" in texte


def test_produit_inconnu_alerte_seule(navigateur: TestClient):
    texte = html.unescape(navigateur.get("/produits/999").text)
    assert "Produit introuvable pour l'identifiant 999." in texte
    assert "ns-fiche" not in texte


def test_visiteur_panier_message(navigateur: TestClient):
    texte = navigateur.get("/panier").text
    assert "Connectez-vous pour consulter votre panier." in texte


def test_visiteur_redirige_vers_connexion(navigateur: TestClient):
    for chemin, retour in (
        ("/checkout", "%2Fcheckout"),
        ("/mes-commandes", "%2Fmes-commandes"),
        ("/admin", "%2Fadmin"),
    ):
        reponse = navigateur.get(chemin)
        assert reponse.status_code == 303
        assert reponse.headers["location"] == "/connexion?retour=" + retour


def test_ajout_visiteur_vers_connexion(navigateur: TestClient):
    reponse = navigateur.post(
        "/panier/ajouter", data={"produitId": "1", "retour": "/catalogue?page=1"}
    )
    assert reponse.headers["location"] == "/connexion?retour=%2Fcatalogue"


def test_connexion_refusee_reaffiche_la_page(navigateur: TestClient):
    reponse = navigateur.post("/connexion", data={"email": "x@exemple.test", "password": "non"})
    assert reponse.status_code == 200
    assert "Email ou mot de passe incorrect." in reponse.text
    assert 'value="x@exemple.test"' in reponse.text


def test_connexion_client_puis_parcours_achat(navigateur: TestClient, etat: EtatFaux):
    se_connecter(navigateur)
    assert "semishop_token" in navigateur.cookies

    reponse = navigateur.post(
        "/panier/ajouter",
        data={
            "produitId": "1",
            "quantite": "2",
            "retour": "/catalogue",
            "libelle": "Produit numero 1",
        },
    )
    assert reponse.headers["location"] == "/catalogue"
    page = navigateur.get("/catalogue").text
    assert "Produit numero 1 a ete ajoute au panier." in page
    assert 'data-testid="panier-compteur">2<' in page
    assert 'aria-label="Panier, 2 article(s)"' in page
    assert "a ete ajoute au panier." not in navigateur.get("/catalogue").text

    panier = navigateur.get("/panier").text
    assert 'data-testid="ligne-panier"' in panier
    assert "Total TTC" in panier

    checkout = navigateur.get("/checkout").text
    assert 'id="donnees-checkout"' in checkout
    assert 'id="ad-nom"' in checkout


def test_ajout_produit_indisponible_affiche_le_message_de_l_api(navigateur: TestClient):
    se_connecter(navigateur)
    reponse = navigateur.post("/panier/ajouter", data={"produitId": "4", "retour": "/catalogue"})
    page = navigateur.get(reponse.headers["location"]).text
    assert "Produit 4 indisponible a la vente." in page


def test_modifier_et_retirer_une_ligne(navigateur: TestClient, etat: EtatFaux):
    se_connecter(navigateur)
    navigateur.post("/panier/ajouter", data={"produitId": "1", "quantite": "1", "retour": "/"})
    ligne = etat.paniers[1][0]["id"]
    navigateur.post(f"/panier/lignes/{ligne}/quantite", data={"quantite": "5"})
    assert etat.paniers[1][0]["quantite"] == 5
    navigateur.post(f"/panier/lignes/{ligne}/supprimer")
    assert etat.paniers[1] == []


def test_mes_commandes_vide(navigateur: TestClient):
    se_connecter(navigateur)
    assert "Vous n'avez pas encore de commande." in navigateur.get("/mes-commandes").text


def test_commande_inconnue_introuvable(navigateur: TestClient):
    se_connecter(navigateur)
    texte = navigateur.get("/mes-commandes/NS-2026-000009").text
    assert "Commande NS-2026-000009 introuvable." in texte
    assert "Retour a mes commandes" in texte


def test_client_refuse_au_back_office(navigateur: TestClient):
    se_connecter(navigateur)
    reponse = navigateur.get("/admin/produits")
    assert reponse.status_code == 200
    assert "Acces refuse : cette section est reservee aux gestionnaires." in reponse.text
    assert "ns-footer" not in reponse.text


def test_gestionnaire_connexion_vers_admin(navigateur: TestClient):
    reponse = navigateur.post(
        "/connexion", data={"email": "gestion@exemple.test", "password": "motdepasse"}
    )
    assert reponse.headers["location"] == "/admin"


def test_admin_route_inconnue_redirige(navigateur: TestClient):
    se_connecter(navigateur, "gestion@exemple.test")
    reponse = navigateur.get("/admin/inconnue/chemin")
    assert reponse.headers["location"] == "/admin"


def test_admin_produits_liste_et_filtres(navigateur: TestClient):
    se_connecter(navigateur, "gestion@exemple.test")
    texte = navigateur.get("/admin/produits").text
    assert 'id="ap-q"' in texte and 'id="ap-grade"' in texte and 'id="ap-actif"' in texte
    assert "Supprimer" in texte
    inactifs = navigateur.get("/admin/produits?actif=non").text
    assert inactifs.count("ns-ligne--inactive") == 1


def test_admin_formulaire_produit_erreurs_ensemble(navigateur: TestClient, etat: EtatFaux):
    se_connecter(navigateur, "gestion@exemple.test")
    reponse = navigateur.post(
        "/admin/produits/nouveau", data={"sku": "", "libelle": "", "grade": "A"}
    )
    assert reponse.status_code == 200
    assert "Le SKU est obligatoire." in reponse.text
    assert "Le libelle est obligatoire." in reponse.text
    assert "Prix HT invalide." in reponse.text
    assert len(etat.produits) == 15


def test_admin_creation_produit_et_conflit_de_sku(navigateur: TestClient, etat: EtatFaux):
    se_connecter(navigateur, "gestion@exemple.test")
    donnees = {"sku": "NEUF-1", "libelle": "Nouveau", "grade": "B", "prixHt": "99.5", "stock": "2"}
    reponse = navigateur.post("/admin/produits/nouveau", data=donnees)
    assert reponse.headers["location"] == "/admin/produits"
    assert etat.produits[-1]["prixHt"] == 99.5
    conflit = navigateur.post("/admin/produits/nouveau", data=donnees)
    assert "Conflit : ce SKU existe deja." in conflit.text


def test_admin_suppression_message(navigateur: TestClient, etat: EtatFaux):
    se_connecter(navigateur, "gestion@exemple.test")
    reponse = navigateur.post("/admin/produits/1/supprimer")
    assert reponse.headers["location"] == "/admin/produits"
    assert "Produit supprime." in navigateur.get("/admin/produits").text


def test_admin_categories_validation_et_creation(navigateur: TestClient):
    se_connecter(navigateur, "gestion@exemple.test")
    vide = navigateur.post("/admin/categories", data={"libelle": "", "slug": ""})
    assert "Le libelle et le slug sont obligatoires." in vide.text
    creee = navigateur.post("/admin/categories", data={"libelle": "Souris", "slug": "souris"})
    assert creee.headers["location"] == "/admin/categories"
    assert "Categorie creee." in navigateur.get("/admin/categories").text
    doublon = navigateur.post("/admin/categories", data={"libelle": "Souris", "slug": "souris"})
    assert "Ce slug existe deja." in doublon.text


def test_deconnexion_efface_les_cookies(navigateur: TestClient):
    se_connecter(navigateur)
    reponse = navigateur.post("/deconnexion")
    assert reponse.headers["location"] == "/"
    assert "semishop_token" not in navigateur.cookies


def test_passerelle_injoignable(etat: EtatFaux):
    import httpx
    from fastapi.testclient import TestClient as Client

    from boutique.config import lire_reglages
    from boutique.main import creer_application

    def refuse(_: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("injoignable")

    http = httpx.Client(transport=httpx.MockTransport(refuse), base_url="http://passerelle/api")
    page = Client(creer_application(lire_reglages(), http=http)).get("/catalogue").text
    assert "Service indisponible. Verifiez que la stack est demarree." in page


def test_checkout_ne_rend_que_l_etape_adresse(navigateur: TestClient):
    se_connecter(navigateur)
    navigateur.post("/panier/ajouter", data={"produitId": "1", "quantite": "1", "retour": "/"})
    page = navigateur.get("/checkout").text
    assert 'data-etape="0"' in page
    assert page.index('<template id="modele-recap">') < page.index('data-etape="1"')
    assert 'data-etape="2"' not in page
    assert 'data-etape="3"' not in page
    assert 'id="form-adresse"' in page
    assert 'id="stepper"' in page
    assert 'id="zone-alerte"' in page
    assert "display:none" not in page
    assert "Merci, votre commande est confirmee." not in page
    for absent in ("form-paiement", "bloc-carte", "cb-num", "cb-exp", "cb-cvc", "btn-payer"):
        assert absent not in page
