"""Application des migrations SQL `V<n>__<nom>.sql` sur une base PostgreSQL."""

import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

MOTIF_FICHIER = re.compile(r"^V(\d+)__(.+)\.sql$")
CLE_VERROU = 7204101

journal = logging.getLogger("migrations")

CREER_TABLE_SUIVI = """
CREATE TABLE IF NOT EXISTS schema_migrations (
    version      INT PRIMARY KEY,
    nom          TEXT,
    appliquee_le TIMESTAMP NOT NULL DEFAULT now()
)
"""


@dataclass(frozen=True)
class Migration:
    version: int
    nom: str
    chemin: Path


def lister_migrations(dossier: Path) -> list[Migration]:
    """Fichiers `V<n>__*.sql` du dossier, tries par numero de version."""
    trouvees: dict[int, Migration] = {}
    for chemin in dossier.iterdir():
        correspondance = MOTIF_FICHIER.match(chemin.name)
        if correspondance is None:
            continue
        version = int(correspondance.group(1))
        if version in trouvees:
            raise ValueError(f"Deux migrations portent la version {version} dans {dossier}")
        trouvees[version] = Migration(version, correspondance.group(2), chemin)
    return [trouvees[v] for v in sorted(trouvees)]


def sans_instructions_de_transaction(script: str) -> str:
    """Retire les lignes `BEGIN;` et `COMMIT;` : le runner gere lui-meme la transaction."""
    lignes = [
        ligne for ligne in script.splitlines() if ligne.strip().upper() not in ("BEGIN;", "COMMIT;")
    ]
    return "\n".join(lignes) + "\n"


def _liberer_verrou(connexion: Any) -> None:
    connexion.execute("SELECT pg_advisory_unlock(%s)", (CLE_VERROU,))
    connexion.commit()


def appliquer_migrations(pool: Any, dossier: str | Path) -> list[int]:
    """Joue, dans l'ordre de leur numero, les migrations pas encore appliquees.

    Chaque fichier s'execute dans une transaction, avec la ligne de suivi dans
    `schema_migrations`. Un verrou consultatif evite deux applications simultanees.
    Renvoie les versions appliquees pendant cet appel.
    """
    migrations = lister_migrations(Path(dossier))
    appliquees: list[int] = []
    with pool.connection() as connexion:
        connexion.execute("SELECT pg_advisory_lock(%s)", (CLE_VERROU,))
        try:
            connexion.execute(CREER_TABLE_SUIVI)
            connexion.commit()
            lignes = connexion.execute("SELECT version FROM schema_migrations").fetchall()
            deja = {ligne["version"] for ligne in lignes}
            connexion.commit()
            for migration in migrations:
                if migration.version in deja:
                    continue
                script = migration.chemin.read_text(encoding="utf-8")
                connexion.execute(sans_instructions_de_transaction(script))
                connexion.execute(
                    "INSERT INTO schema_migrations (version, nom) VALUES (%s, %s)",
                    (migration.version, migration.nom),
                )
                connexion.commit()
                appliquees.append(migration.version)
        except Exception:
            try:
                connexion.rollback()
                _liberer_verrou(connexion)
            except Exception:
                journal.warning("liberation du verrou impossible", exc_info=True)
            raise
        _liberer_verrou(connexion)
    return appliquees
