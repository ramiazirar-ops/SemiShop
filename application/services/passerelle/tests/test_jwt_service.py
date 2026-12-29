import hashlib

import jwt

from passerelle.jwt_service import ServiceJwt


class Horloge:
    def __init__(self, instant: float = 1_000_000.0) -> None:
        self.instant = instant

    def __call__(self) -> float:
        return self.instant


def creer(horloge: Horloge | None = None, validite: int = 3600) -> ServiceJwt:
    return ServiceJwt("secret-de-test", validite, horloge or Horloge())


def test_le_jeton_porte_les_champs_attendus() -> None:
    horloge = Horloge()
    jeton = creer(horloge).generer("client.un@exemple.test", "CLIENT", 1)
    cle = hashlib.sha256(b"secret-de-test").digest()
    contenu = jwt.decode(jeton, cle, algorithms=["HS256"], options={"verify_exp": False})
    assert contenu["sub"] == "client.un@exemple.test"
    assert contenu["role"] == "CLIENT"
    assert contenu["clientId"] == 1
    assert contenu["iat"] == 1_000_000
    assert contenu["exp"] == 1_003_600
    assert len(contenu["jti"]) == 36


def test_un_jeton_valide_donne_l_identite() -> None:
    service = creer()
    identite = service.authentifier(
        service.generer("gestionnaire@exemple.test", "GESTIONNAIRE", 999999)
    )
    assert identite is not None
    assert identite.email == "gestionnaire@exemple.test"
    assert identite.role == "GESTIONNAIRE"
    assert identite.client_id == 999999


def test_un_jeton_expire_est_refuse() -> None:
    horloge = Horloge()
    service = creer(horloge, validite=60)
    jeton = service.generer("client.un@exemple.test", "CLIENT", 1)
    horloge.instant += 61
    assert service.authentifier(jeton) is None


def test_un_jeton_signe_avec_un_autre_secret_est_refuse() -> None:
    jeton = ServiceJwt("autre-secret", 3600, Horloge()).generer("a@exemple.test", "CLIENT", 1)
    assert creer().authentifier(jeton) is None


def test_un_texte_quelconque_est_refuse() -> None:
    assert creer().authentifier("pas-un-jeton") is None


def test_un_jeton_sans_role_est_refuse() -> None:
    cle = hashlib.sha256(b"secret-de-test").digest()
    jeton = jwt.encode({"sub": "a@exemple.test", "clientId": 1, "exp": 2_000_000}, cle, "HS256")
    assert creer().authentifier(jeton) is None


def test_un_jeton_revoque_est_refuse() -> None:
    service = creer()
    jeton = service.generer("client.un@exemple.test", "CLIENT", 1)
    identite = service.authentifier(jeton)
    assert identite is not None
    service.revoquer(identite)
    assert service.authentifier(jeton) is None


def test_la_revocation_d_un_jeton_laisse_les_autres_valides() -> None:
    service = creer()
    premier = service.generer("client.un@exemple.test", "CLIENT", 1)
    second = service.generer("client.un@exemple.test", "CLIENT", 1)
    identite = service.authentifier(premier)
    assert identite is not None
    service.revoquer(identite)
    assert service.authentifier(second) is not None
