import pytest

from affichage import NIVEAUX
from decharger_fichier_jeu import charger

BASE = "═══\n═╬═\nA 0 0\nD 1 2 1\n"


def lire(tmp_path, contenu):
    fichier = tmp_path / "n.txt"
    fichier.write_bytes(contenu if isinstance(contenu, bytes) else contenu.encode("utf-8"))
    return charger(fichier)


def test_grille_rectangulaire_bom_lignes_vides_et_espaces(tmp_path):
    donjon, (aventurier, dragons) = lire(tmp_path, b"\xef\xbb\xbf\n" +
                                         "  ═║╔  \n\n╬╬╬\nA 0 2  \nD 1 0 4\nD 1 1 4\n\n".encode())
    assert donjon == [[(False, True, False, True), (True, False, True, False),
                       (False, True, True, False)], [(True,) * 4] * 3]
    assert aventurier == {"position": (0, 2), "niveau": 1}
    assert dragons == [{"position": (1, 0), "niveau": 4}, {"position": (1, 1), "niveau": 4}]


def test_les_quinze_symboles(tmp_path):
    donjon, _ = lire(tmp_path, "═║╔╗╚╝╠╣╦╩╨╡╥╞╬\nA 0 0\nD 0 1 1")
    assert len(set(donjon[0])) == 15 and (False,) * 4 not in donjon[0]


@pytest.mark.parametrize("contenu, message", [
    ("", "vide"),
    ("A 0 0\nD 0 1 1", "vide"),
    ("═x═\nA 0 0\nD 0 1 1", "ligne 1.*inconnu"),
    ("═ ═\nA 0 0\nD 0 2 1", "ligne 1.*inconnu"),
    ("\n═══\n\n══\nA 0 0\nD 0 1 1", "ligne 4.*longueur"),
    ("═══\nD 0 1 1", "manque l'aventurier"),
    ("═══\nA 0 0\nA 0 2\nD 0 1 1", "ligne 3.*seul"),
    ("═══\nA 0 0", "au moins un dragon"),
    ("═══\nA 0\nD 0 1 1", "ligne 2"),
    ("═══\nA 0 0 1\nD 0 1 1", "ligne 2"),
    ("═══\nA\nD 0 1 1", "ligne 2"),
    ("═══\nA 0 x\nD 0 1 1", "ligne 2.*entiers"),
    ("═══\nA 0 0\nD 0 1", "ligne 3"),
    ("═══\nA 0 0\nD 0 1 1 1", "ligne 3"),
    ("═══\nA 0 0\nD 0 1 1.5", "ligne 3"),
    ("═══\nA 1 0\nD 0 1 1", "ligne 2.*hors"),
    ("═══\nA 0 3\nD 0 1 1", "ligne 2.*hors"),
    ("═══\nA -1 0\nD 0 1 1", "ligne 2.*hors"),
    ("═══\nA 0 0\nD 0 -1 1", "ligne 3.*hors"),
    ("═══\nA 0 0\nD 0 3 1", "ligne 3.*hors"),
    ("═══\nA 0 0\nD 0 1 0", "ligne 3.*au moins 1"),
    ("═══\nA 0 0\nD 0 1 -2", "ligne 3.*au moins 1"),
    ("═══\nA 0 0\nD 0 0 1", "case de l'aventurier"),
    ("═══\nD 0 0 1\nA 0 0", "case de l'aventurier"),
    ("═══\nA 0 0\nD 0 1 1\nD 0 1 2", "ligne 4.*déjà un dragon"),
])
def test_fichier_invalide(tmp_path, contenu, message):
    with pytest.raises(ValueError, match=message):
        lire(tmp_path, contenu)


def test_fichier_absent_et_non_utf8(tmp_path):
    with pytest.raises(OSError):
        charger(tmp_path / "absent.txt")
    with pytest.raises(UnicodeDecodeError):
        lire(tmp_path, BASE.encode("utf-16"))
