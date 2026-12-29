"""References lisibles des commandes : NS-<annee>-<numero sur 6 chiffres>."""

from datetime import UTC, datetime
from typing import Protocol


class SourceNumeros(Protocol):
    def prochain_numero(self) -> int: ...


def formater(annee: int, numero: int) -> str:
    return f"NS-{annee}-{numero:06d}"


def prochaine_reference(source: SourceNumeros) -> str:
    """Reference de la prochaine commande, avec le numero suivant de la sequence."""
    return formater(datetime.now(UTC).year, source.prochain_numero())
