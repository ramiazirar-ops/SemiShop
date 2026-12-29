from datetime import UTC, datetime

from commandes import references


class SourceFixe:
    def prochain_numero(self) -> int:
        return 123


def test_formater_complete_a_six_chiffres() -> None:
    assert references.formater(2026, 1) == "NS-2026-000001"
    assert references.formater(2026, 123456) == "NS-2026-123456"


def test_prochaine_reference_utilise_l_annee_courante() -> None:
    annee = datetime.now(UTC).year
    assert references.prochaine_reference(SourceFixe()) == f"NS-{annee}-000123"
