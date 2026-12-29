"""Acces SQL aux tables commande et ligne_commande."""

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from psycopg import Connection
from psycopg.rows import DictRow

from commandes import statuts
from commandes.modeles import Commande, Ligne

COLONNES_COMMANDE = (
    "id, reference, client_id, statut, montant_ht, montant_tva, montant_ttc, "
    "date_creation, date_maj"
)


def en_instant(valeur: datetime | None) -> datetime | None:
    """Les horodatages de la base n'ont pas de fuseau : ils sont en UTC."""
    if valeur is None:
        return None
    return valeur.replace(tzinfo=UTC)


def en_horodatage_base(valeur: datetime) -> datetime:
    return valeur.astimezone(UTC).replace(tzinfo=None)


def ligne_depuis_base(ligne: dict[str, Any]) -> Ligne:
    return Ligne(
        id=ligne["id"],
        produit_id=ligne["produit_id"],
        libelle_produit=ligne["libelle_produit"],
        prix_unitaire_ht=ligne["prix_unitaire_ht"],
        quantite=ligne["quantite"],
    )


def commande_depuis_base(ligne: dict[str, Any], lignes: list[Ligne]) -> Commande:
    date_maj = en_instant(ligne["date_maj"])
    assert date_maj is not None
    return Commande(
        id=ligne["id"],
        reference=ligne["reference"],
        client_id=ligne["client_id"],
        statut=ligne["statut"],
        montant_ht=ligne["montant_ht"],
        montant_tva=ligne["montant_tva"],
        montant_ttc=ligne["montant_ttc"],
        date_creation=en_instant(ligne["date_creation"]),
        date_maj=date_maj,
        lignes=lignes,
    )


class DepotCommandes:
    """Lecture et ecriture des commandes et de leurs lignes."""

    def __init__(self, connexion: Connection[DictRow]) -> None:
        self.connexion = connexion

    def prochain_numero(self) -> int:
        ligne = self.connexion.execute("SELECT nextval('commande_ref_seq') AS numero").fetchone()
        assert ligne is not None
        return int(ligne["numero"])

    def lignes_des_commandes(self, ids: list[int]) -> dict[int, list[Ligne]]:
        resultat: dict[int, list[Ligne]] = {identifiant: [] for identifiant in ids}
        if not ids:
            return resultat
        lignes = self.connexion.execute(
            "SELECT id, commande_id, produit_id, libelle_produit, prix_unitaire_ht, quantite "
            "FROM ligne_commande WHERE commande_id = ANY(%s::bigint[]) ORDER BY id ASC",
            (ids,),
        ).fetchall()
        for ligne in lignes:
            resultat[ligne["commande_id"]].append(ligne_depuis_base(ligne))
        return resultat

    def construire(self, lignes_sql: list[dict[str, Any]]) -> list[Commande]:
        lignes = self.lignes_des_commandes([ligne["id"] for ligne in lignes_sql])
        return [commande_depuis_base(ligne, lignes[ligne["id"]]) for ligne in lignes_sql]

    def trouver_panier(self, client_id: int) -> Commande | None:
        trouvees = self.connexion.execute(
            f"SELECT {COLONNES_COMMANDE} FROM commande WHERE client_id = %s AND statut = %s",
            (client_id, statuts.PANIER),
        ).fetchall()
        if len(trouvees) > 1:
            raise ValueError("Resultat non unique pour le client " + str(client_id))
        commandes = self.construire(trouvees)
        return commandes[0] if commandes else None

    def trouver_par_reference(self, reference: str) -> Commande | None:
        trouvees = self.connexion.execute(
            f"SELECT {COLONNES_COMMANDE} FROM commande WHERE reference = %s",
            (reference,),
        ).fetchall()
        commandes = self.construire(trouvees)
        return commandes[0] if commandes else None

    def lister_du_client(self, client_id: int) -> list[Commande]:
        """Commandes du client hors panier, les plus recentes d'abord."""
        trouvees = self.connexion.execute(
            f"SELECT {COLONNES_COMMANDE} FROM commande WHERE client_id = %s AND statut <> %s "
            "ORDER BY date_creation DESC, id DESC",
            (client_id, statuts.PANIER),
        ).fetchall()
        return self.construire(trouvees)

    def lister_hors_panier(self) -> list[Commande]:
        trouvees = self.connexion.execute(
            f"SELECT {COLONNES_COMMANDE} FROM commande WHERE statut <> %s "
            "ORDER BY date_creation DESC, id DESC",
            (statuts.PANIER,),
        ).fetchall()
        return self.construire(trouvees)

    def lister_par_statut(self, statut: str) -> list[Commande]:
        trouvees = self.connexion.execute(
            f"SELECT {COLONNES_COMMANDE} FROM commande WHERE statut = %s "
            "ORDER BY date_creation DESC, id DESC",
            (statut,),
        ).fetchall()
        return self.construire(trouvees)

    def creer_panier(self, reference: str, client_id: int, maintenant: datetime) -> Commande:
        """Insere un panier vide ; la date de creation est donnee par la base et n'est pas relue."""
        ligne = self.connexion.execute(
            "INSERT INTO commande (reference, client_id, statut, date_maj) "
            "VALUES (%s, %s, %s, %s) RETURNING id",
            (reference, client_id, statuts.PANIER, en_horodatage_base(maintenant)),
        ).fetchone()
        assert ligne is not None
        return Commande(
            id=ligne["id"],
            reference=reference,
            client_id=client_id,
            statut=statuts.PANIER,
            montant_ht=Decimal(0),
            montant_tva=Decimal(0),
            montant_ttc=Decimal(0),
            date_creation=None,
            date_maj=maintenant,
        )

    def enregistrer(self, commande: Commande) -> None:
        """Enregistre le statut, les montants et les lignes de la commande."""
        self.connexion.execute(
            "UPDATE commande SET statut = %s, montant_ht = %s, montant_tva = %s, "
            "montant_ttc = %s, date_maj = %s WHERE id = %s",
            (
                commande.statut,
                commande.montant_ht,
                commande.montant_tva,
                commande.montant_ttc,
                en_horodatage_base(commande.date_maj),
                commande.id,
            ),
        )
        self.enregistrer_lignes(commande)

    def enregistrer_lignes(self, commande: Commande) -> None:
        presentes = [ligne.id for ligne in commande.lignes if ligne.id is not None]
        self.connexion.execute(
            "DELETE FROM ligne_commande WHERE commande_id = %s AND NOT (id = ANY(%s::bigint[]))",
            (commande.id, presentes),
        )
        for ligne in commande.lignes:
            if ligne.id is None:
                self.inserer_ligne(commande, ligne)
            else:
                self.connexion.execute(
                    "UPDATE ligne_commande SET quantite = %s WHERE id = %s",
                    (ligne.quantite, ligne.id),
                )

    def inserer_ligne(self, commande: Commande, ligne: Ligne) -> None:
        resultat = self.connexion.execute(
            "INSERT INTO ligne_commande "
            "(commande_id, produit_id, libelle_produit, prix_unitaire_ht, quantite) "
            "VALUES (%s, %s, %s, %s, %s) RETURNING id",
            (
                commande.id,
                ligne.produit_id,
                ligne.libelle_produit,
                ligne.prix_unitaire_ht,
                ligne.quantite,
            ),
        ).fetchone()
        assert resultat is not None
        ligne.id = resultat["id"]
