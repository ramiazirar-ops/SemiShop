"""Point d'entree unique : lance chaque famille de tests et range les sorties.

Exemples :
    python lancer.py donnees
    python lancer.py bdd
    python lancer.py robot-api
    python lancer.py robot-ui --avec-affichage
    python lancer.py charge --utilisateurs 5 --duree 60s
    python lancer.py tout

Les sorties sont ecrites dans rapports/. Le code de retour est 0 si tout
est passe, une autre valeur sinon.
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

from config import parametres

RACINE = Path(__file__).resolve().parent
RAPPORTS = RACINE / "rapports"
PYTHON = sys.executable


def executer(commande, cwd=RACINE):
    """Lance une commande, affiche sa ligne et retourne son code de retour."""
    print("+", " ".join(str(c) for c in commande), flush=True)
    env = dict(os.environ)
    env["PYTHONPATH"] = str(RACINE) + os.pathsep + env.get("PYTHONPATH", "")
    return subprocess.run([str(c) for c in commande], cwd=str(cwd), env=env).returncode


def exiger_url(args):
    if getattr(args, "a_blanc", False):
        return True
    try:
        parametres.exiger("SEMISHOP_URL")
    except parametres.ParametreManquant as erreur:
        print("Erreur :", erreur, file=sys.stderr)
        return False
    return True


def lancer_donnees(args):
    code = executer([PYTHON, "donnees/generer_donnees.py"])
    sortie = RAPPORTS / "donnees"
    sortie.mkdir(parents=True, exist_ok=True)
    code_tests = executer(
        [PYTHON, "-m", "pytest", "donnees/tests", "--junitxml", sortie / "pytest.xml"]
    )
    return code or code_tests


def lancer_bdd(args):
    if not exiger_url(args):
        return 2
    sortie = RAPPORTS / "bdd"
    sortie.mkdir(parents=True, exist_ok=True)
    commande = [PYTHON, "-m", "behave", "--junit", "--junit-directory", sortie]
    if args.a_blanc:
        commande.append("--dry-run")
    return executer(commande, cwd=RACINE / "tests" / "bdd")


def lancer_robot(args, famille):
    if not exiger_url(args):
        return 2
    sortie = RAPPORTS / ("robot-" + famille)
    sortie.mkdir(parents=True, exist_ok=True)
    commande = [PYTHON, "-m", "robot", "--outputdir", sortie]
    if args.a_blanc:
        commande.append("--dryrun")
    commande.append(RACINE / "tests" / "robot" / famille)
    return executer(commande)


def lancer_charge(args):
    if not exiger_url(args):
        return 2
    if args.a_blanc:
        # Pas de charge : on verifie seulement que le script se charge sans erreur.
        return executer(
            [PYTHON, "-c", "import runpy; runpy.run_path('tests/charge/locustfile.py')"]
        )
    sortie = RAPPORTS / "charge"
    sortie.mkdir(parents=True, exist_ok=True)
    commande = [
        PYTHON, "-m", "locust",
        "-f", "tests/charge/locustfile.py",
        "--headless",
        "--host", parametres.url_application(),
        "-u", args.utilisateurs,
        "-r", args.montee,
        "-t", args.duree,
        "--csv", sortie / "charge",
        "--html", sortie / "charge.html",
    ]
    return executer(commande)


def lancer_tout(args):
    etapes = [
        ("donnees", lancer_donnees),
        ("bdd", lancer_bdd),
        ("robot-api", lambda a: lancer_robot(a, "api")),
        ("robot-ui", lambda a: lancer_robot(a, "ui")),
    ]
    if args.avec_charge:
        etapes.append(("charge", lancer_charge))
    bilan = {nom: fonction(args) for nom, fonction in etapes}
    print("\nBilan :")
    for nom, code in bilan.items():
        print("  %-10s %s" % (nom, "OK" if code == 0 else "ECHEC (code %s)" % code))
    return 0 if all(code == 0 for code in bilan.values()) else 1


def construire_analyseur():
    analyseur = argparse.ArgumentParser(
        description="Lance les tests du projet et range les sorties dans rapports/.",
        epilog=(
            "Exemples : python lancer.py bdd | python lancer.py robot-ui --avec-affichage | "
            "python lancer.py charge --utilisateurs 5 --duree 60s | "
            "python lancer.py tout --a-blanc. "
            "Aide d'une commande : python lancer.py <commande> --help"
        ),
    )
    a_blanc = argparse.ArgumentParser(add_help=False)
    a_blanc.add_argument(
        "--a-blanc", action="store_true",
        help="verifie les scenarios, suites ou scripts sans les executer contre l'application",
    )
    navigateur = argparse.ArgumentParser(add_help=False)
    navigateur.add_argument(
        "--navigateur", choices=("chrome", "firefox", "edge"),
        help="navigateur des tests d'interface (defaut : SEMISHOP_NAVIGATEUR, sinon chrome)",
    )
    navigateur.add_argument(
        "--avec-affichage", action="store_true",
        help="navigateur visible (defaut : sans affichage)",
    )
    reglages_charge = argparse.ArgumentParser(add_help=False)
    reglages_charge.add_argument("--utilisateurs", default="2", help="utilisateurs simultanes (defaut 2)")
    reglages_charge.add_argument("--montee", default="1", help="utilisateurs ajoutes par seconde (defaut 1)")
    reglages_charge.add_argument("--duree", default="30s", help="duree du test, par exemple 30s ou 2m (defaut 30s)")
    sous = analyseur.add_subparsers(dest="commande", required=True, metavar="commande")
    sous.add_parser("donnees", help="genere le jeu de donnees fictif et lance ses tests unitaires (sans contact avec l'application)")
    sous.add_parser("bdd", parents=[a_blanc], help="lance les scenarios Behave (tests/bdd)")
    sous.add_parser("robot-api", parents=[a_blanc], help="lance la suite Robot Framework d'API (tests/robot/api)")
    sous.add_parser("robot-ui", parents=[a_blanc, navigateur], help="lance la suite Robot Framework d'interface (tests/robot/ui)")
    sous.add_parser("charge", parents=[a_blanc, reglages_charge], help="lance le test de charge Locust (tests/charge) ; sollicite l'application")
    tout = sous.add_parser(
        "tout", parents=[a_blanc, navigateur, reglages_charge],
        help="donnees, bdd, robot-api et robot-ui ; la charge seulement avec --avec-charge",
    )
    tout.add_argument("--avec-charge", action="store_true", help="ajoute le test de charge")
    return analyseur


def main(argv=None):
    args = construire_analyseur().parse_args(argv)
    if getattr(args, "navigateur", None):
        os.environ["SEMISHOP_NAVIGATEUR"] = args.navigateur
    if getattr(args, "avec_affichage", False):
        os.environ["SEMISHOP_SANS_AFFICHAGE"] = "false"
    actions = {
        "donnees": lancer_donnees,
        "bdd": lancer_bdd,
        "robot-api": lambda a: lancer_robot(a, "api"),
        "robot-ui": lambda a: lancer_robot(a, "ui"),
        "charge": lancer_charge,
        "tout": lancer_tout,
    }
    return actions[args.commande](args)


if __name__ == "__main__":
    sys.exit(main())
