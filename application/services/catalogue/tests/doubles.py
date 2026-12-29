"""Depots en memoire : ils remplacent PostgreSQL dans les tests unitaires."""

from decimal import Decimal

from catalogue.depot_produits import vers_disponibilite
from catalogue.schemas import Categorie, DonneesCategorie, FicheProduit, Produit, produit_avec_id


class DepotCategoriesMemoire:
    def __init__(self, categories: list[Categorie] | None = None) -> None:
        self.categories = list(categories or [])

    def lister(self) -> list[Categorie]:
        return sorted(self.categories, key=lambda c: c.id)

    def identifiant_du_slug(self, slug: str) -> int | None:
        for categorie in self.categories:
            if categorie.slug == slug:
                return categorie.id
        return None

    def slug_existe(self, slug: str) -> bool:
        return self.identifiant_du_slug(slug) is not None

    def existe(self, identifiant: int) -> bool:
        return any(c.id == identifiant for c in self.categories)

    def inserer(self, donnees: DonneesCategorie) -> int:
        identifiant = max([c.id for c in self.categories], default=0) + 1
        self.categories.append(
            Categorie(identifiant, donnees.libelle, donnees.slug, donnees.parent_id)
        )
        return identifiant


class DepotProduitsMemoire:
    def __init__(self, produits: list[Produit] | None = None) -> None:
        self.produits = list(produits or [])
        self.ecritures_stock: list[tuple[int, int]] = []
        self.dernier_filtre: tuple[int | None, str | None, str | None, int, int] | None = None

    def _filtrer(
        self, categorie_id: int | None, grade: str | None, motif: str | None
    ) -> list[Produit]:
        resultat = []
        for p in sorted(self.produits, key=lambda x: x.id):
            if categorie_id is not None and p.categorie_id != categorie_id:
                continue
            if grade is not None and p.grade != grade:
                continue
            if motif is not None:
                texte = motif.strip("%")
                if texte not in p.libelle.lower() and texte not in (p.description or "").lower():
                    continue
            resultat.append(p)
        return resultat

    def lister(
        self, categorie_id: int | None, grade: str | None, motif: str | None, taille: int, page: int
    ) -> list[Produit]:
        self.dernier_filtre = (categorie_id, grade, motif, taille, page)
        tous = self._filtrer(categorie_id, grade, motif)
        return tous[page * taille : (page + 1) * taille]

    def compter(self, categorie_id: int | None, grade: str | None, motif: str | None) -> int:
        return len(self._filtrer(categorie_id, grade, motif))

    def trouver(self, identifiant: int) -> Produit | None:
        for produit in self.produits:
            if produit.id == identifiant:
                return produit
        return None

    def sku_existe(self, sku: str) -> bool:
        return any(p.sku == sku for p in self.produits)

    def inserer(self, fiche: FicheProduit) -> int:
        identifiant = max([p.id for p in self.produits], default=0) + 1
        self.produits.append(produit_avec_id(identifiant, fiche))
        return identifiant

    def remplacer(self, identifiant: int, fiche: FicheProduit) -> None:
        self.produits = [
            produit_avec_id(identifiant, fiche) if p.id == identifiant else p for p in self.produits
        ]

    def supprimer(self, identifiant: int) -> None:
        self.produits = [p for p in self.produits if p.id != identifiant]

    def ecrire_stock(self, identifiant: int, stock: int) -> None:
        self.ecritures_stock.append((identifiant, stock))
        ancien = self.trouver(identifiant)
        assert ancien is not None
        disponibilite = vers_disponibilite(ancien, stock)
        self.produits = [
            produit_avec_id(identifiant, _avec_stock(p, disponibilite.stock))
            if p.id == identifiant
            else p
            for p in self.produits
        ]


def _avec_stock(p: Produit, stock: int) -> FicheProduit:
    return FicheProduit(
        sku=p.sku,
        libelle=p.libelle,
        description=p.description,
        categorie_id=p.categorie_id,
        grade=p.grade,
        prix_ht=p.prix_ht,
        taux_tva=p.taux_tva,
        stock=stock,
        actif=p.actif,
        garantie_mois=p.garantie_mois,
        image_hash=p.image_hash,
    )


def un_produit(
    identifiant: int = 1,
    sku: str = "TST-0001",
    libelle: str = "Portable de test",
    categorie_id: int = 1,
    grade: str = "A",
    prix: str = "549.00",
    stock: int = 5,
    actif: bool = True,
    description: str | None = "Description de test",
) -> Produit:
    return Produit(
        id=identifiant,
        sku=sku,
        libelle=libelle,
        description=description,
        categorie_id=categorie_id,
        grade=grade,
        prix_ht=Decimal(prix),
        taux_tva=Decimal("0.200"),
        stock=stock,
        actif=actif,
        garantie_mois=12,
        image_hash=None,
    )
