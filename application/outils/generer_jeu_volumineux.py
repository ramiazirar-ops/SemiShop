#!/usr/bin/env python3
"""Genere le jeu de donnees volumineux de SemiShop, utilise pour les tests de charge.

Le script produit trois fichiers :

- referentiel.sql : categories et produits (base referentiel_db) ;
- metier.sql : clients, commandes, lignes et paiements (base metier_db) ;
- utilisateurs-charge.json : les comptes de connexion des clients de charge.

Le jeu est deterministe : aucune valeur aleatoire, aucune lecture de l'heure.
Deux executions avec les memes arguments donnent des fichiers identiques.
Seule la bibliotheque standard de Python est utilisee (Python 3.11 ou plus).
"""

import argparse
import base64
import hashlib
import json
import os
import sys
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

# ---------------------------------------------------------------------------
# Volumes et regles du jeu
# ---------------------------------------------------------------------------

NB_PRODUITS = 2000
NB_CLIENTS = 3000
NB_COMMANDES = 30000
TAUX_TVA = Decimal("0.200")
DATE_REFERENCE_DEFAUT = "2026-12-04"
GRAINE_DEFAUT = 20261204
VARIABLE_MOT_DE_PASSE = "MOT_DE_PASSE_CHARGE"
MOT_DE_PASSE_DEFAUT = "Recette-Charge-2026"

# Parametres scrypt : memes que ceux de la passerelle.
SCRYPT_N = 16384
SCRYPT_R = 8
SCRYPT_P = 1

# Une famille = une categorie. Les ids de categorie sont ceux du jeu standard.
FAMILLES = [
    {
        "categorie_id": 1,
        "code": "LAP",
        "libelle_categorie": "Ordinateurs portables",
        "slug": "laptops",
        "marques": ["Dell", "Lenovo", "HP", "Apple", "Asus", "Acer", "MSI"],
        "modeles": ["Latitude 7420", "ThinkPad T14", "EliteBook 840", "MacBook Air M1",
                    "ZenBook 14", "Aspire 5", "Prestige 14"],
        "description": "Ordinateur portable reconditionne, controle 40 points, teste et garanti.",
        "images": ["6efda4fc2043a6ba", "e4eb5dd489fe77f2"],
        "garantie_longue": True,
    },
    {
        "categorie_id": 2,
        "code": "PHO",
        "libelle_categorie": "Smartphones",
        "slug": "smartphones",
        "marques": ["Apple", "Samsung", "Google", "Xiaomi", "OnePlus", "Sony", "Oppo"],
        "modeles": ["iPhone 12", "Galaxy S21", "Pixel 6", "Redmi Note 11", "Nord 2",
                    "Xperia 5", "Reno 6"],
        "description": "Smartphone reconditionne, batterie testee, garanti.",
        "images": ["5796e2a86edce069"],
        "garantie_longue": True,
    },
    {
        "categorie_id": 3,
        "code": "ECR",
        "libelle_categorie": "Ecrans",
        "slug": "ecrans",
        "marques": ["Dell", "LG", "Samsung", "BenQ", "Asus", "Acer", "Philips"],
        "modeles": ["UltraSharp 24", "27UK850 4K", "Odyssey 27", "PD2700U", "ProArt 24",
                    "Nitro 27", "276E8"],
        "description": "Ecran reconditionne, dalle testee sans pixel mort, garanti.",
        "images": ["d4effaef3798c9c4"],
        "garantie_longue": False,
    },
    {
        "categorie_id": 4,
        "code": "PER",
        "libelle_categorie": "Peripheriques",
        "slug": "peripheriques",
        "marques": ["Logitech", "Keychron", "Razer", "Corsair", "Microsoft", "HP", "Dell"],
        "modeles": ["MX Master 3", "K2", "DeathAdder", "K70", "Sculpt", "Wireless 235",
                    "WD19 Dock"],
        "description": "Peripherique reconditionne, teste et garanti.",
        "images": ["3155b56fd25eb363", "cf27ca2be9c77c1b"],
        "garantie_longue": False,
    },
]

GRADES = ["A", "B", "C"]
PRODUITS_PAR_FAMILLE = NB_PRODUITS // len(FAMILLES)

# Statut d'une commande selon le dernier chiffre de son numero.
STATUT_PAR_CHIFFRE = {
    0: "VALIDEE",
    1: "PAYEE", 2: "PAYEE",
    3: "PREPAREE",
    4: "EXPEDIEE",
    5: "LIVREE", 6: "LIVREE", 7: "LIVREE", 8: "LIVREE",
    9: "ANNULEE",
}
STATUTS_PAYES = ("PAYEE", "PREPAREE", "EXPEDIEE", "LIVREE")

COLONNES_CATEGORIE = ("id", "libelle", "slug", "parent_id")
COLONNES_PRODUIT = ("id", "sku", "libelle", "description", "categorie_id", "grade", "prix_ht",
                    "taux_tva", "stock", "actif", "garantie_mois", "date_ajout", "image_hash")
COLONNES_CLIENT = ("id", "email", "nom", "prenom", "adresse_ligne1", "code_postal", "ville",
                   "pays", "date_creation")
COLONNES_COMMANDE = ("id", "reference", "client_id", "statut", "montant_ht", "montant_tva",
                     "montant_ttc", "date_creation", "date_maj")
COLONNES_LIGNE = ("id", "commande_id", "produit_id", "libelle_produit", "prix_unitaire_ht",
                  "quantite")
COLONNES_PAIEMENT = ("id", "commande_id", "moyen", "montant_ttc", "statut", "date")


# ---------------------------------------------------------------------------
# Formules sur l'indice (produits)
# ---------------------------------------------------------------------------

def famille_du_produit(produit_id):
    """Les produits sont repartis par blocs de 500 : 1..500 portables, 501..1000 telephones..."""
    return FAMILLES[(produit_id - 1) // PRODUITS_PAR_FAMILLE]


def numero_dans_famille(produit_id):
    return (produit_id - 1) % PRODUITS_PAR_FAMILLE + 1


def sku_du_produit(produit_id):
    famille = famille_du_produit(produit_id)
    return f"NS-{famille['code']}-{numero_dans_famille(produit_id):04d}"


def prix_du_produit(produit_id):
    return Decimal(20 + (produit_id * 37) % 980).quantize(Decimal("0.01"))


def stock_du_produit(produit_id):
    return 50 + (produit_id * 13) % 250


def produit_actif(produit_id):
    return produit_id % 20 != 0


def libelle_du_produit(produit_id):
    famille = famille_du_produit(produit_id)
    position = produit_id % len(famille["marques"])
    marque = famille["marques"][position]
    modele = famille["modeles"][position]
    return f"{marque} {modele} reconditionne #{produit_id}"


def garantie_du_produit(produit_id):
    famille = famille_du_produit(produit_id)
    if famille["garantie_longue"] and produit_id % 3 == 0:
        return 24
    return 12


# ---------------------------------------------------------------------------
# Dates
# ---------------------------------------------------------------------------

def formater_horodatage(instant):
    return instant.strftime("%Y-%m-%d %H:%M:%S")


def date_ajout_du_produit(produit_id, date_reference):
    jour = date_reference - timedelta(days=(produit_id * 11) % 700)
    return datetime.combine(jour, datetime.min.time()) + timedelta(hours=8)


def date_creation_du_client(client_id, date_reference):
    jour = date_reference - timedelta(days=365 + client_id % 200)
    return datetime.combine(jour, datetime.min.time()) + timedelta(hours=9)


def date_creation_de_la_commande(numero, date_reference):
    jour = date_reference - timedelta(days=(numero * 7919) % 365)
    secondes = (numero * 104729) % 79200
    return datetime.combine(jour, datetime.min.time()) + timedelta(seconds=secondes)


def fin_de_la_date_reference(date_reference):
    return datetime.combine(date_reference, datetime.min.time()) + timedelta(seconds=86399)


# ---------------------------------------------------------------------------
# Formules sur l'indice (clients, commandes)
# ---------------------------------------------------------------------------

def identite_du_client(client_id):
    """Retourne (email, nom, prenom, adresse, code postal, ville, pays)."""
    if client_id == 1:
        return ("client.un@exemple.test", "Recette-Un", "Cliente",
                "1 rue de l'Exemple", "75000", "Ville-Exemple", "France")
    if client_id == 2:
        return ("client.deux@exemple.test", "Recette-Deux", "Client",
                "2 rue de l'Exemple", "75000", "Ville-Exemple", "France")
    return (f"client{client_id:04d}@exemple.test", f"Charge-{client_id}", "Client",
            f"{client_id} rue de l'Exemple", "75000", "Ville-Exemple", "France")


def client_de_la_commande(numero):
    return (numero % NB_CLIENTS) + 1


def statut_de_la_commande(numero):
    return STATUT_PAR_CHIFFRE[numero % 10]


def reference_de_la_commande(numero, date_creation):
    return f"NS-{date_creation.year}-{numero:06d}"


def lignes_de_la_commande(numero):
    """Retourne la liste de (produit_id, quantite) de la commande."""
    lignes = []
    for rang in range(2 + numero % 2):
        produit_id = 1 + (numero * 31 + rang * 7) % NB_PRODUITS
        quantite = 1 + (numero + rang) % 3
        lignes.append((produit_id, quantite))
    return lignes


def arrondir(montant):
    return montant.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def totaux_de_la_commande(lignes):
    """Regle du contrat : trois arrondis independants, jamais cumules."""
    total_ht = sum((prix_du_produit(pid) * quantite for pid, quantite in lignes), Decimal(0))
    montant_ht = arrondir(total_ht)
    montant_tva = arrondir(total_ht * TAUX_TVA)
    montant_ttc = arrondir(total_ht + total_ht * TAUX_TVA)
    return montant_ht, montant_tva, montant_ttc


def moyen_de_paiement(numero):
    return "VIREMENT" if numero % 5 == 0 else "CB"


# ---------------------------------------------------------------------------
# Ecriture au format COPY de PostgreSQL
# ---------------------------------------------------------------------------

def echapper_valeur(valeur):
    """Convertit une valeur en texte pour COPY (separateur : tabulation)."""
    if valeur is None:
        return "\\N"
    if valeur is True:
        return "t"
    if valeur is False:
        return "f"
    texte = str(valeur)
    texte = texte.replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n")
    return texte.replace("\r", "\\r")


def ecrire_copy(sortie, table, colonnes, lignes):
    sortie.write(f"COPY {table} ({', '.join(colonnes)}) FROM stdin;\n")
    for ligne in lignes:
        sortie.write("\t".join(echapper_valeur(valeur) for valeur in ligne) + "\n")
    sortie.write("\\.\n\n")


def ecrire_remise_sequence(sortie, table, colonne):
    sortie.write(
        f"SELECT setval(pg_get_serial_sequence('{table}', '{colonne}'), "
        f"(SELECT MAX({colonne}) FROM {table}));\n"
    )


# ---------------------------------------------------------------------------
# Generation des lignes de chaque table
# ---------------------------------------------------------------------------

def generer_categories():
    for famille in FAMILLES:
        yield (famille["categorie_id"], famille["libelle_categorie"], famille["slug"], None)


def generer_produits(date_reference):
    for produit_id in range(1, NB_PRODUITS + 1):
        famille = famille_du_produit(produit_id)
        images = famille["images"]
        yield (
            produit_id,
            sku_du_produit(produit_id),
            libelle_du_produit(produit_id),
            famille["description"],
            famille["categorie_id"],
            GRADES[produit_id % 3],
            prix_du_produit(produit_id),
            TAUX_TVA,
            stock_du_produit(produit_id),
            produit_actif(produit_id),
            garantie_du_produit(produit_id),
            formater_horodatage(date_ajout_du_produit(produit_id, date_reference)),
            images[produit_id % len(images)],
        )


def generer_clients(date_reference):
    for client_id in range(1, NB_CLIENTS + 1):
        courriel, nom, prenom, adresse, code_postal, ville, pays = identite_du_client(client_id)
        date_creation = date_creation_du_client(client_id, date_reference)
        yield (client_id, courriel, nom, prenom, adresse, code_postal, ville, pays,
               formater_horodatage(date_creation))


def generer_commandes(date_reference):
    fin = fin_de_la_date_reference(date_reference)
    for numero in range(1, NB_COMMANDES + 1):
        statut = statut_de_la_commande(numero)
        date_creation = date_creation_de_la_commande(numero, date_reference)
        if statut == "VALIDEE":
            date_maj = date_creation
        else:
            date_maj = min(date_creation + timedelta(minutes=60 + numero % 180), fin)
        montant_ht, montant_tva, montant_ttc = totaux_de_la_commande(lignes_de_la_commande(numero))
        yield (
            numero,
            reference_de_la_commande(numero, date_creation),
            client_de_la_commande(numero),
            statut,
            montant_ht,
            montant_tva,
            montant_ttc,
            formater_horodatage(date_creation),
            formater_horodatage(date_maj),
        )


def generer_lignes():
    ligne_id = 0
    for numero in range(1, NB_COMMANDES + 1):
        for produit_id, quantite in lignes_de_la_commande(numero):
            ligne_id += 1
            yield (ligne_id, numero, produit_id, libelle_du_produit(produit_id),
                   prix_du_produit(produit_id), quantite)


def generer_paiements(date_reference):
    fin = fin_de_la_date_reference(date_reference)
    paiement_id = 0
    for numero in range(1, NB_COMMANDES + 1):
        if statut_de_la_commande(numero) not in STATUTS_PAYES:
            continue
        paiement_id += 1
        date_creation = date_creation_de_la_commande(numero, date_reference)
        date_paiement = min(date_creation + timedelta(minutes=30 + numero % 30), fin)
        _, _, montant_ttc = totaux_de_la_commande(lignes_de_la_commande(numero))
        yield (paiement_id, numero, moyen_de_paiement(numero), montant_ttc, "ACCEPTE",
               formater_horodatage(date_paiement))


# ---------------------------------------------------------------------------
# Fichiers de sortie
# ---------------------------------------------------------------------------

def ouvrir_sortie(chemin):
    """Ouvre un fichier ASCII, fins de ligne LF, de la meme facon sur tous les systemes."""
    return open(chemin, "w", encoding="ascii", newline="\n")


def ecrire_referentiel(chemin, date_reference):
    with ouvrir_sortie(chemin) as sortie:
        sortie.write("-- SemiShop : jeu volumineux, base referentiel_db (fichier genere).\n")
        sortie.write("BEGIN;\n\n")
        sortie.write("TRUNCATE produit, categorie RESTART IDENTITY CASCADE;\n\n")
        ecrire_copy(sortie, "categorie", COLONNES_CATEGORIE, generer_categories())
        ecrire_copy(sortie, "produit", COLONNES_PRODUIT, generer_produits(date_reference))
        ecrire_remise_sequence(sortie, "categorie", "id")
        ecrire_remise_sequence(sortie, "produit", "id")
        sortie.write("\nCOMMIT;\n")


def ecrire_metier(chemin, date_reference):
    with ouvrir_sortie(chemin) as sortie:
        sortie.write("-- SemiShop : jeu volumineux, base metier_db (fichier genere).\n")
        sortie.write("BEGIN;\n\n")
        sortie.write("TRUNCATE paiement, ligne_commande, commande, client RESTART IDENTITY CASCADE;\n")
        sortie.write("ALTER SEQUENCE commande_ref_seq RESTART WITH 1;\n\n")
        ecrire_copy(sortie, "client", COLONNES_CLIENT, generer_clients(date_reference))
        ecrire_copy(sortie, "commande", COLONNES_COMMANDE, generer_commandes(date_reference))
        ecrire_copy(sortie, "ligne_commande", COLONNES_LIGNE, generer_lignes())
        ecrire_copy(sortie, "paiement", COLONNES_PAIEMENT, generer_paiements(date_reference))
        for table in ("client", "commande", "ligne_commande", "paiement"):
            ecrire_remise_sequence(sortie, table, "id")
        sortie.write(f"SELECT setval('commande_ref_seq', {NB_COMMANDES});\n")
        sortie.write("\nCOMMIT;\n")


# ---------------------------------------------------------------------------
# Comptes de connexion de charge
# ---------------------------------------------------------------------------

def fabriquer_sel(graine):
    """Sel de 16 octets derive de la graine, pour que le fichier soit reproductible."""
    return hashlib.sha256(f"semishop-charge-{graine}".encode("ascii")).digest()[:16]


def hacher_mot_de_passe(mot_de_passe, sel):
    """Format de la passerelle : scrypt$N$r$p$sel$empreinte (base64 standard)."""
    empreinte = hashlib.scrypt(mot_de_passe.encode("utf-8"), salt=sel, n=SCRYPT_N,
                               r=SCRYPT_R, p=SCRYPT_P, dklen=32)
    sel_texte = base64.b64encode(sel).decode("ascii")
    empreinte_texte = base64.b64encode(empreinte).decode("ascii")
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${sel_texte}${empreinte_texte}"


def ecrire_comptes_de_charge(chemin, mot_de_passe, graine):
    """Un compte CLIENT par client d'id 3 ou plus, tous avec le meme hachage."""
    hachage = hacher_mot_de_passe(mot_de_passe, fabriquer_sel(graine))
    with ouvrir_sortie(chemin) as sortie:
        sortie.write("[\n")
        for client_id in range(3, NB_CLIENTS + 1):
            courriel, nom, prenom = identite_du_client(client_id)[:3]
            compte = {"email": courriel, "role": "CLIENT", "clientId": client_id,
                      "nom": nom, "prenom": prenom, "motDePasse": hachage}
            separateur = "," if client_id < NB_CLIENTS else ""
            sortie.write("  " + json.dumps(compte) + separateur + "\n")
        sortie.write("]\n")


# ---------------------------------------------------------------------------
# Ligne de commande
# ---------------------------------------------------------------------------

def racine_application():
    """Dossier qui contient outils/ : c'est la racine du projet de base."""
    return Path(__file__).resolve().parent.parent


def lire_arguments(argv):
    racine = racine_application()
    analyseur = argparse.ArgumentParser(
        description="Genere le jeu volumineux de SemiShop (2 000 produits, 3 000 clients, "
                    "30 000 commandes, 75 000 lignes, paiements) et les comptes de charge.",
        epilog="Exemple : python outils/generer_jeu_volumineux.py. Sans mot de passe fourni, "
               f"les comptes de charge prennent {MOT_DE_PASSE_DEFAUT}. Un autre mot de passe se "
               f"donne par --mot-de-passe ou par la variable d'environnement "
               f"{VARIABLE_MOT_DE_PASSE} (a preferer : un argument est visible dans la liste "
               "des processus).",
    )
    analyseur.add_argument(
        "--mot-de-passe", default=None, metavar="MOT_DE_PASSE",
        help="mot de passe commun des comptes de charge ; il est hache (scrypt) et n'est jamais "
             f"ecrit en clair. Sans cet argument, la variable {VARIABLE_MOT_DE_PASSE} est lue ; "
             f"sans l'un ni l'autre, la valeur par defaut est {MOT_DE_PASSE_DEFAUT}.",
    )
    analyseur.add_argument(
        "--sortie-jeu", type=Path, default=racine / "infra" / "postgres" / "jeux" / "volumineux",
        metavar="DOSSIER",
        help="dossier recevant referentiel.sql et metier.sql (defaut : %(default)s)",
    )
    analyseur.add_argument(
        "--sortie-comptes", type=Path,
        default=racine / "donnees" / "utilisateurs-charge.json", metavar="FICHIER",
        help="fichier des comptes de charge (defaut : %(default)s)",
    )
    analyseur.add_argument(
        "--date-reference", type=date.fromisoformat, default=date.fromisoformat(DATE_REFERENCE_DEFAUT),
        metavar="AAAA-MM-JJ",
        help="date a partir de laquelle sont calculees toutes les dates du jeu "
             "(defaut : %(default)s). L'heure courante n'est jamais lue.",
    )
    analyseur.add_argument(
        "--graine", type=int, default=GRAINE_DEFAUT,
        help="graine fixe ; elle ne sert qu'a deriver le sel du hachage, le reste du jeu "
             "est calcule par formules (defaut : %(default)s)",
    )
    return analyseur.parse_args(argv)


def choisir_mot_de_passe(arguments):
    mot_de_passe = arguments.mot_de_passe or os.environ.get(VARIABLE_MOT_DE_PASSE, "")
    if not mot_de_passe:
        mot_de_passe = MOT_DE_PASSE_DEFAUT
        print(f"Mot de passe des comptes de charge : {mot_de_passe} (valeur par defaut)")
    return mot_de_passe


def main(argv=None):
    arguments = lire_arguments(argv)
    mot_de_passe = choisir_mot_de_passe(arguments)

    arguments.sortie_jeu.mkdir(parents=True, exist_ok=True)
    arguments.sortie_comptes.parent.mkdir(parents=True, exist_ok=True)

    ecrire_referentiel(arguments.sortie_jeu / "referentiel.sql", arguments.date_reference)
    ecrire_metier(arguments.sortie_jeu / "metier.sql", arguments.date_reference)
    ecrire_comptes_de_charge(arguments.sortie_comptes, mot_de_passe, arguments.graine)

    print(f"Jeu volumineux ecrit dans {arguments.sortie_jeu}")
    print(f"Comptes de charge ecrits dans {arguments.sortie_comptes}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
