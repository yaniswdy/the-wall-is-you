"""Zones cliquables, au pixel d'art près, et les quinze symboles de niveau."""
import pytest

import affichage
from conftest import QUITTE, Fin, au
from decharger_fichier_jeu import charger


def coins(x1, y1, x2, y2):
    """Les quatre coins (dedans, bords compris)."""
    return [(x1, y1), (x2, y1), (x1, y2), (x2, y2)]


def dehors(x1, y1, x2, y2):
    """Un pixel au-delà de chaque bord."""
    mx, my = (x1 + x2) // 2, (y1 + y2) // 2
    return [(x1 - 1, my), (x2 + 1, my), (mx, y1 - 1), (mx, y2 + 1)]


@pytest.mark.parametrize("zone, action", [
    ((147, 142, 276, 165), "jouer"),
    ((147, 167, 276, 190), "regles"),
    ((147, 192, 276, 215), "quitter"),
])
def test_menu(ecran, monkeypatch, zone, action):
    actions = []
    monkeypatch.setattr(affichage, "afficher_page_choix_map", lambda: actions.append("jouer"))
    monkeypatch.setattr(affichage, "afficher_regles_jeu", lambda: actions.append("regles"))
    for x, y in coins(*zone):
        actions.clear()
        ecran.evenements.extend([*(au(*p) for p in dehors(*zone)), au(x, y), QUITTE])
        with pytest.raises(Fin):
            affichage.boucle_menu()
        assert actions == ([] if action == "quitter" else [action]), (x, y)
        assert bool(ecran.evenements) == (action == "quitter")  # « Quitter » sort aussitôt
        ecran.evenements.clear()


@pytest.mark.parametrize("numero", range(1, 9))
def test_boutons_de_niveau(ecran, monkeypatch, numero):
    monkeypatch.setattr(affichage, "afficher_page_choix_personnage", lambda persos: "p.png")
    zone = (52 * numero - 45, 126, 52 * numero, 207)
    for x, y in coins(*zone):
        ecran.evenements.extend([*(au(*p) for p in dehors(*zone)), au(x, y)])
        assert affichage.afficher_page_choix_map() == (f"map{numero}.txt", "p.png")
        assert not ecran.evenements, (x, y)


@pytest.mark.parametrize("rang, fichier", list(enumerate(
    ["chevalier.png", "mage.png", "archere.png", "barbare.png", "voleur.png"])))
def test_images_des_personnages(ecran, rang, fichier):
    zone = (27 + 78 * rang, 128, 84 + 78 * rang, 204)
    for x, y in coins(*zone):
        ecran.evenements.extend([*(au(*p) for p in dehors(*zone)), au(x, y)])
        assert affichage.afficher_page_choix_personnage(affichage.liste_perso) == fichier
        assert not ecran.evenements, (x, y)


@pytest.mark.parametrize("afficher", [
    affichage.attendre_retour,
    affichage.afficher_page_choix_map,
    lambda: affichage.afficher_page_choix_personnage(affichage.liste_perso),
], ids=["attente", "niveaux", "personnages"])
def test_bouton_retour(ecran, afficher):
    zone = (6, 6, 58, 22)
    for x, y in coins(*zone):
        ecran.evenements.extend([*(au(*p) for p in dehors(*zone)), au(x, y)])
        assert afficher() is None
        assert not ecran.evenements, (x, y)


@pytest.mark.parametrize("zone, reponse", [((129, 116, 207, 132), False), ((217, 116, 295, 132), True)])
def test_boutons_de_confirmation(ecran, zone, reponse):
    for x, y in coins(*zone):
        ecran.evenements.extend([*(au(*p) for p in dehors(*zone)), au(x, y)])
        assert affichage.demander_confirmation("Quitter la partie ?", "Oui") is reponse
        assert not ecran.evenements, (x, y)


def test_chaque_symbole_donne_sa_salle(tmp_path):
    # côtés ouverts : haut, droite, bas, gauche
    attendu = {"═": "0101", "║": "1010", "╔": "0110", "╗": "0011", "╚": "1100",
               "╝": "1001", "╠": "1110", "╣": "1011", "╦": "0111", "╩": "1101",
               "╨": "1000", "╡": "0001", "╥": "0010", "╞": "0100", "╬": "1111"}
    fichier = tmp_path / "n.txt"
    fichier.write_text("".join(attendu) + "\nA 0 0\nD 0 1 1\n", encoding="utf-8")
    donjon, _ = charger(fichier)
    assert donjon[0] == [tuple(c == "1" for c in cotes) for cotes in attendu.values()]
