"""Moteur de gabarits Jinja2 de la boutique."""

from datetime import UTC, datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from starlette.templating import Jinja2Templates

from boutique import formats
from boutique.config import Reglages

DOSSIER_GABARITS = Path(__file__).parent / "templates"


def creer_modeles(reglages: Reglages) -> Jinja2Templates:
    """Gabarits avec les filtres et fonctions d'affichage."""
    env = Environment(
        loader=FileSystemLoader(str(DOSSIER_GABARITS)),
        autoescape=select_autoescape(["html"]),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    modeles = Jinja2Templates(env=env)
    env.filters["euro"] = formats.format_euro
    env.filters["date_fr"] = lambda iso: formats.format_date(iso, reglages.fuseau)
    env.filters["nombre_js"] = formats.chaine_nombre
    env.globals["decrire_grade"] = formats.decrire_grade
    env.globals["decrire_statut"] = formats.decrire_statut
    env.globals["annee"] = lambda: datetime.now(UTC).year
    return modeles
