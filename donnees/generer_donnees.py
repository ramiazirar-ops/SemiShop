"""Generateur d'un jeu de donnees fictif et deterministe.

Deux executions avec la meme graine produisent exactement le meme jeu.
Aucune donnee reelle : les adresses e-mail utilisent le domaine reserve
.test (RFC 2606) et les noms sont des libelles numerotes.
"""

import argparse
import json
import random
from pathlib import Path

GRAINE_PAR_DEFAUT = 20261204
GRADES = ("A", "B", "C")
FAMILLES = ("portable", "smartphone", "ecran", "peripherique")


def generer_clients(nombre, graine=GRAINE_PAR_DEFAUT):
    hasard = random.Random(graine)
    clients = []
    for i in range(1, nombre + 1):
        clients.append(
            {
                "id": i,
                "nom": "Nom%03d" % i,
                "prenom": "Prenom%03d" % i,
                "email": "client%03d@exemple.test" % i,
                "code_postal": "%05d" % hasard.randint(1000, 95999),
            }
        )
    return clients


def generer_produits(nombre, graine=GRAINE_PAR_DEFAUT):
    hasard = random.Random(graine + 1)
    produits = []
    for i in range(1, nombre + 1):
        famille = hasard.choice(FAMILLES)
        produits.append(
            {
                "sku": "TEST-%04d" % i,
                "libelle": "%s fictif %d" % (famille, i),
                "grade": hasard.choice(GRADES),
                "prix_ht": round(hasard.uniform(20, 1500), 2),
                "stock": hasard.randint(0, 50),
            }
        )
    return produits


def generer_jeu(nb_clients=20, nb_produits=50, graine=GRAINE_PAR_DEFAUT):
    return {
        "graine": graine,
        "clients": generer_clients(nb_clients, graine),
        "produits": generer_produits(nb_produits, graine),
    }


def ecrire_jeu(jeu, chemin):
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(
        json.dumps(jeu, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return chemin


def main(argv=None):
    racine = Path(__file__).resolve().parent.parent
    analyseur = argparse.ArgumentParser(description=__doc__)
    analyseur.add_argument("--graine", type=int, default=GRAINE_PAR_DEFAUT)
    analyseur.add_argument("--clients", type=int, default=20)
    analyseur.add_argument("--produits", type=int, default=50)
    analyseur.add_argument(
        "--sortie", default=str(racine / "rapports" / "donnees" / "jeu.json")
    )
    args = analyseur.parse_args(argv)
    jeu = generer_jeu(args.clients, args.produits, args.graine)
    print("Jeu ecrit dans", ecrire_jeu(jeu, args.sortie))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
