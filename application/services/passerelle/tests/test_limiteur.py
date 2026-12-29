from passerelle.limiteur import LimiteurDebit, adresse_cliente


class Horloge:
    def __init__(self) -> None:
        self.instant = 0.0

    def __call__(self) -> float:
        return self.instant


def test_la_capacite_est_consommee_puis_les_requetes_sont_refusees() -> None:
    limiteur = LimiteurDebit(debit=10, capacite=3, horloge=Horloge())
    assert [limiteur.autoriser("1.1.1.1") for _ in range(5)] == [True, True, True, False, False]


def test_le_seau_se_remplit_avec_le_temps() -> None:
    horloge = Horloge()
    limiteur = LimiteurDebit(debit=10, capacite=3, horloge=horloge)
    for _ in range(3):
        limiteur.autoriser("1.1.1.1")
    assert not limiteur.autoriser("1.1.1.1")
    horloge.instant += 0.2
    assert limiteur.autoriser("1.1.1.1")
    assert limiteur.autoriser("1.1.1.1")
    assert not limiteur.autoriser("1.1.1.1")


def test_le_seau_ne_depasse_pas_sa_capacite() -> None:
    horloge = Horloge()
    limiteur = LimiteurDebit(debit=10, capacite=2, horloge=horloge)
    horloge.instant += 100
    assert [limiteur.autoriser("1.1.1.1") for _ in range(3)] == [True, True, False]


def test_chaque_adresse_a_son_seau() -> None:
    limiteur = LimiteurDebit(debit=1, capacite=1, horloge=Horloge())
    assert limiteur.autoriser("1.1.1.1")
    assert not limiteur.autoriser("1.1.1.1")
    assert limiteur.autoriser("2.2.2.2")


def test_les_seaux_inactifs_sont_purges() -> None:
    horloge = Horloge()
    limiteur = LimiteurDebit(debit=1, capacite=1, horloge=horloge)
    limiteur.autoriser("1.1.1.1")
    horloge.instant += 61
    limiteur.autoriser("2.2.2.2")
    assert limiteur.nombre_seaux() == 1


def test_adresse_cliente_prend_la_premiere_adresse_transmise() -> None:
    assert adresse_cliente("203.0.113.5, 10.0.0.1", "172.18.0.2") == "203.0.113.5"
    assert adresse_cliente("203.0.113.5", None) == "203.0.113.5"


def test_adresse_cliente_sans_en_tete_utilise_la_connexion() -> None:
    assert adresse_cliente(None, "172.18.0.2") == "172.18.0.2"
    assert adresse_cliente("", "172.18.0.2") == "172.18.0.2"
    assert adresse_cliente(None, None) == "inconnue"
