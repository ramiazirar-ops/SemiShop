"""Double de la passerelle : l'API `/api` de SemiShop avec des donnees en memoire."""

from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response

JETON_CLIENT = "jeton-client"
JETON_GESTIONNAIRE = "jeton-gestionnaire"

COMPTES = {
    "client.un@exemple.test": ("motdepasse", "CLIENT", 1, "Dupont", "Claire", JETON_CLIENT),
    "gestion@exemple.test": (
        "motdepasse",
        "GESTIONNAIRE",
        999999,
        "Martin",
        "Marc",
        JETON_GESTIONNAIRE,
    ),
}

CATEGORIES = [
    {"id": 1, "libelle": "Ordinateurs portables", "slug": "portables", "parentId": None},
    {"id": 2, "libelle": "Ecrans", "slug": "ecrans", "parentId": 1},
]


def produits_initiaux() -> list[dict[str, Any]]:
    produits = []
    for numero in range(1, 16):
        produits.append(
            {
                "id": numero,
                "sku": f"SKU-{numero:03d}",
                "libelle": f"Produit numero {numero}",
                "description": None if numero % 5 == 0 else f"Description du produit {numero}.",
                "categorieId": 1 if numero % 2 else 2,
                "grade": "ABC"[numero % 3],
                "prixHt": 100.0 + numero * 50,
                "tauxTva": 0.2 if numero != 3 else 0.055,
                "stock": 0 if numero == 4 else 7,
                "actif": numero != 6,
                "garantieMois": 12,
                "imageHash": "3155b56fd25eb363" if numero % 2 else None,
            }
        )
    return produits


def erreur(statut: int, code: str, message: str) -> JSONResponse:
    return JSONResponse({"code": code, "message": message, "details": []}, status_code=statut)


class EtatFaux:
    """Donnees du double, modifiables par les tests."""

    def __init__(self) -> None:
        self.produits = produits_initiaux()
        self.paniers: dict[int, list[dict[str, Any]]] = {}
        self.commandes: list[dict[str, Any]] = []
        self.appels: list[tuple[str, str]] = []
        self.suite_id = 1

    def totaux(self, lignes: list[dict[str, Any]]) -> dict[str, Any]:
        ht = round(sum(ligne["prixUnitaireHt"] * ligne["quantite"] for ligne in lignes), 2)
        tva = round(ht * 0.2, 2)
        return {"montantHt": ht, "montantTva": tva, "montantTtc": round(ht + tva, 2)}

    def panier(self, client: int) -> dict[str, Any]:
        lignes = self.paniers.get(client, [])
        return {"reference": "", "statut": "PANIER", **self.totaux(lignes), "lignes": lignes}


def creer_fausse_passerelle(etat: EtatFaux | None = None) -> FastAPI:
    etat = etat or EtatFaux()
    app = FastAPI()
    app.state.etat = etat

    def identifier(request: Request) -> tuple[str, int, str] | None:
        autorisation = request.headers.get("authorization", "")
        for adresse, (_, role, client, _nom, _prenom, jeton) in COMPTES.items():
            if autorisation == "Bearer " + jeton:
                return adresse, client, role
        return None

    @app.middleware("http")
    async def tracer(request: Request, suite: Any) -> Response:
        etat.appels.append((request.method, request.url.path))
        if request.url.path.startswith("/api/admin") or request.url.path in (
            "/api/panier",
            "/api/auth/me",
        ):
            qui = identifier(request)
            if qui is None:
                return erreur(401, "NON_AUTHENTIFIE", "Authentification requise.")
            if request.url.path.startswith("/api/admin") and qui[2] != "GESTIONNAIRE":
                return erreur(403, "ACCES_REFUSE", "Vous n'avez pas les droits requis.")
        return await suite(request)  # type: ignore[no-any-return]

    @app.post("/api/auth/login")
    async def connexion(request: Request) -> Response:
        corps = await request.json()
        compte = COMPTES.get(str(corps.get("email", "")).lower())
        if compte is None or compte[0] != corps.get("password"):
            return erreur(401, "IDENTIFIANTS_INVALIDES", "Identifiants invalides.")
        return JSONResponse({"token": compte[5], "role": compte[1]})

    @app.get("/api/auth/me")
    async def moi(request: Request) -> Response:
        adresse, client, role = identifier(request)  # type: ignore[misc]
        compte = COMPTES[adresse]
        return JSONResponse(
            {
                "email": adresse,
                "role": role,
                "clientId": client,
                "nom": compte[3],
                "prenom": compte[4],
            }
        )

    @app.post("/api/auth/logout")
    async def deconnexion() -> Response:
        return Response(status_code=204)

    @app.get("/api/catalogue/categories")
    async def categories() -> Response:
        return JSONResponse(CATEGORIES)

    @app.get("/api/catalogue/produits")
    async def liste_produits(request: Request) -> Response:
        q = request.query_params.get("q", "").lower()
        categorie = request.query_params.get("categorie", "")
        grade = request.query_params.get("grade", "")
        page = max(0, int(request.query_params.get("page", "0")))
        taille = min(int(request.query_params.get("taille", "20")), 100)
        ids = {c["slug"]: c["id"] for c in CATEGORIES}
        retenus = [
            p
            for p in etat.produits
            if (not q or q in p["libelle"].lower())
            and (not categorie or p["categorieId"] == ids.get(categorie, -1))
            and (not grade or p["grade"] == grade)
        ]
        contenu = retenus[page * taille : (page + 1) * taille]
        return JSONResponse(
            {"contenu": contenu, "page": page, "taille": taille, "total": len(retenus)}
        )

    def trouver(identifiant: int) -> dict[str, Any] | None:
        return next((p for p in etat.produits if p["id"] == identifiant), None)

    @app.get("/api/catalogue/produits/{identifiant}")
    async def un_produit(identifiant: str) -> Response:
        if not identifiant.isdigit():
            return erreur(400, "VALIDATION", "Parametre de type invalide.")
        produit = trouver(int(identifiant))
        if produit is None:
            return erreur(
                404, "PRODUIT_INTROUVABLE", f"Produit introuvable pour l'identifiant {identifiant}."
            )
        return JSONResponse(produit)

    @app.get("/api/panier")
    async def lire_panier(request: Request) -> Response:
        _, client, _ = identifier(request)  # type: ignore[misc]
        if client == 999999:
            return erreur(404, "CLIENT_INTROUVABLE", "Client 999999 inconnu.")
        return JSONResponse(etat.panier(client))

    @app.post("/api/panier/lignes")
    async def ajouter(request: Request) -> Response:
        qui = identifier(request)
        if qui is None:
            return erreur(401, "NON_AUTHENTIFIE", "Authentification requise.")
        if qui[1] == 999999:
            return erreur(404, "CLIENT_INTROUVABLE", "Client 999999 inconnu.")
        corps = await request.json()
        produit = trouver(corps["produitId"])
        if produit is None:
            return erreur(
                404,
                "PRODUIT_INTROUVABLE",
                f"Produit {corps['produitId']} introuvable au catalogue.",
            )
        if not produit["actif"] or produit["stock"] <= 0:
            return erreur(
                422, "PRODUIT_INDISPONIBLE", f"Produit {produit['id']} indisponible a la vente."
            )
        lignes = etat.paniers.setdefault(qui[1], [])
        existante = next((x for x in lignes if x["produitId"] == produit["id"]), None)
        if existante:
            existante["quantite"] += corps["quantite"]
        else:
            etat.suite_id += 1
            lignes.append(
                {
                    "id": etat.suite_id,
                    "produitId": produit["id"],
                    "libelleProduit": produit["libelle"],
                    "prixUnitaireHt": produit["prixHt"],
                    "quantite": corps["quantite"],
                }
            )
        return JSONResponse(etat.panier(qui[1]), status_code=201)

    @app.put("/api/panier/lignes/{identifiant}")
    async def modifier(identifiant: int, request: Request) -> Response:
        qui = identifier(request)
        corps = await request.json()
        for ligne in etat.paniers.get(qui[1] if qui else 0, []):
            if ligne["id"] == identifiant:
                ligne["quantite"] = corps["quantite"]
                return JSONResponse(etat.panier(qui[1] if qui else 0))
        return erreur(404, "LIGNE_INTROUVABLE", f"Ligne {identifiant} absente du panier.")

    @app.delete("/api/panier/lignes/{identifiant}")
    async def retirer(identifiant: int, request: Request) -> Response:
        qui = identifier(request)
        lignes = etat.paniers.get(qui[1] if qui else 0, [])
        restantes = [x for x in lignes if x["id"] != identifiant]
        if len(restantes) == len(lignes):
            return erreur(404, "LIGNE_INTROUVABLE", f"Ligne {identifiant} absente du panier.")
        etat.paniers[qui[1] if qui else 0] = restantes
        return Response(status_code=204)

    @app.post("/api/commandes")
    async def valider(request: Request) -> Response:
        qui = identifier(request)
        client = qui[1] if qui else 0
        lignes = etat.paniers.get(client, [])
        if not lignes:
            return erreur(422, "PANIER_VIDE", "Aucun panier a valider.")
        commande = {
            "reference": f"NS-2026-{len(etat.commandes) + 1:06d}",
            "statut": "VALIDEE",
            **etat.totaux(lignes),
            "dateCreation": "2026-12-04T10:15:30Z",
            "dateMaj": "2026-12-04T10:15:30Z",
            "lignes": lignes,
            "client": client,
        }
        etat.commandes.append(commande)
        etat.paniers[client] = []
        return JSONResponse(commande, status_code=201)

    def vue(commande: dict[str, Any]) -> dict[str, Any]:
        return {cle: valeur for cle, valeur in commande.items() if cle != "client"}

    @app.get("/api/commandes")
    async def mes_commandes(request: Request) -> Response:
        qui = identifier(request)
        return JSONResponse([vue(c) for c in etat.commandes if qui and c["client"] == qui[1]])

    @app.get("/api/commandes/{reference}")
    async def detail(reference: str, request: Request) -> Response:
        qui = identifier(request)
        for commande in etat.commandes:
            if commande["reference"] == reference and qui and commande["client"] == qui[1]:
                return JSONResponse(vue(commande))
        return erreur(404, "COMMANDE_INTROUVABLE", f"Commande {reference} introuvable.")

    @app.post("/api/commandes/{reference}/paiement")
    async def payer(reference: str, request: Request) -> Response:
        corps = await request.json()
        for commande in etat.commandes:
            if commande["reference"] == reference:
                commande["statut"] = "PAYEE"
                return JSONResponse(
                    {
                        "moyen": corps["moyen"],
                        "montantTtc": commande["montantTtc"],
                        "statutPaiement": "ACCEPTE",
                        "commande": vue(commande),
                    }
                )
        return erreur(404, "COMMANDE_INTROUVABLE", f"Commande {reference} introuvable.")

    @app.get("/api/admin/commandes")
    async def commandes_admin(request: Request) -> Response:
        statut = request.query_params.get("statut", "")
        return JSONResponse([vue(c) for c in etat.commandes if not statut or c["statut"] == statut])

    @app.put("/api/admin/commandes/{reference}/statut")
    async def changer(reference: str, request: Request) -> Response:
        corps = await request.json()
        for commande in etat.commandes:
            if commande["reference"] == reference:
                if commande["statut"] in ("LIVREE", "ANNULEE"):
                    return erreur(409, "TRANSITION_INVALIDE", "Transition interdite.")
                commande["statut"] = corps["statut"]
                return JSONResponse(vue(commande))
        return erreur(404, "COMMANDE_INTROUVABLE", f"Commande {reference} introuvable.")

    @app.post("/api/admin/produits")
    async def creer(request: Request) -> Response:
        corps = await request.json()
        if any(p["sku"] == corps.get("sku") for p in etat.produits):
            return erreur(409, "SKU_EXISTANT", "Un produit avec ce sku existe deja.")
        produit = {"id": max(p["id"] for p in etat.produits) + 1, "imageHash": None, **corps}
        etat.produits.append(produit)
        return JSONResponse(produit, status_code=201)

    @app.put("/api/admin/produits/{identifiant}")
    async def remplacer(identifiant: int, request: Request) -> Response:
        corps = await request.json()
        produit = trouver(identifiant)
        if produit is None:
            return erreur(
                404, "PRODUIT_INTROUVABLE", f"Produit introuvable pour l'identifiant {identifiant}."
            )
        produit.update(corps)
        return JSONResponse(produit)

    @app.delete("/api/admin/produits/{identifiant}")
    async def supprimer(identifiant: int) -> Response:
        produit = trouver(identifiant)
        if produit is None:
            return erreur(
                404, "PRODUIT_INTROUVABLE", f"Produit introuvable pour l'identifiant {identifiant}."
            )
        etat.produits.remove(produit)
        return Response(status_code=204)

    @app.post("/api/admin/categories")
    async def creer_categorie(request: Request) -> Response:
        corps = await request.json()
        if any(c["slug"] == corps.get("slug") for c in CATEGORIES):
            return erreur(409, "SLUG_EXISTANT", "Une categorie avec ce slug existe deja.")
        categorie = {"id": len(CATEGORIES) + 1, **corps}
        CATEGORIES.append(categorie)
        return JSONResponse(categorie, status_code=201)

    return app


app = creer_fausse_passerelle()
