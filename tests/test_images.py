"""Images générées, police et taille de la fenêtre."""
import re
import sys
from pathlib import Path

import pytest

import affichage

RACINE = Path(__file__).resolve().parent.parent


def fichiers(dossier):
    return {f.relative_to(dossier).as_posix() for f in Path(dossier).rglob("*.png")}


def test_le_generateur_produit_exactement_les_images_du_jeu(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(RACINE / "outils")
    import generer_images
    generer_images.generer(tmp_path)
    assert fichiers(tmp_path) == fichiers(affichage.IMAGES)


def test_le_readme_montre_toutes_les_captures():
    captures = {f"docs/captures/{f.name}" for f in (RACINE / "docs" / "captures").iterdir()}
    assert set(re.findall(r"\]\((docs/captures/[^)]+)\)", (RACINE / "README.md").read_text(encoding="utf-8"))) == captures


def test_les_images_ne_seront_pas_adoucies():
    # Pillow n'agrandit au plus proche que les images indexées (octet 25 = 3)
    for nom in fichiers(affichage.IMAGES):
        assert (affichage.IMAGES / nom).read_bytes()[25] == 3, nom


def test_la_police_couvre_les_textes_du_jeu():
    import ast
    for source in ("affichage.py", "decharger_fichier_jeu.py"):
        arbre = ast.parse((RACINE / "src" / source).read_text(encoding="utf-8"))
        for noeud in ast.walk(arbre):
            if isinstance(noeud, ast.Constant) and isinstance(noeud.value, str) and noeud.value not in "═║╔╗╚╝╠╣╦╩╨╡╥╞╬":
                for c in noeud.value:
                    if c.isalpha() or c in "«»'.,:?!":
                        assert affichage.image_lettre(c, "os") == f"lettres/os_{ord(c)}.png", c


def test_caractere_absent_de_la_police():
    assert affichage.image_lettre("漢", "os") == f"lettres/os_{ord('?')}.png"


@pytest.mark.parametrize("largeur, hauteur, zoom, attendu", [
    (1366, 768, 1, 3), (1366, 768, 1.25, 3),
    (1280, 800, 1, 3), (1536, 864, 1, 3), (1600, 900, 1.25, 3),
    (1920, 1080, 1, 4), (1920, 1080, 1.25, 4), (1920, 1080, 1.5, 4),
    (2560, 1440, 1.5, 6), (3840, 2160, 2, 9), (1280, 720, 1, 2), (300, 200, 1, 1),
])
def test_echelle_selon_l_ecran(largeur, hauteur, zoom, attendu):
    echelle = affichage.choisir_echelle(largeur, hauteur, zoom)
    assert echelle == attendu
    if echelle > 1:  # la fenêtre, sa barre de titre et la barre des tâches tiennent
        assert affichage.LARGEUR * echelle <= largeur
        assert affichage.HAUTEUR * echelle + 80 * zoom <= hauteur


@pytest.mark.parametrize("lignes", range(1, 7))
@pytest.mark.parametrize("colonnes", range(1, 9))
def test_le_plateau_tient_entre_la_colonne_et_le_bord(lignes, colonnes):
    donjon = [[(True,) * 4] * colonnes for _ in range(lignes)]
    x, y = affichage.origine(donjon)
    assert x - 2 >= affichage.LARGEUR_COLONNE and y - 2 >= 0
    assert x + 35 * colonnes + 2 <= affichage.LARGEUR and y + 35 * lignes + 2 <= affichage.HAUTEUR
    for cote, (taille, centre, _y) in affichage.places_yeux(donjon).items():
        largeur = affichage.taille_image(f"yeux/{taille}_ferme.png")[0]
        debut, fin = centre - largeur // 2, centre - largeur // 2 + largeur
        if cote == "gauche":
            assert debut >= 0 and fin <= x - 2
        else:
            assert debut >= x + 35 * colonnes + 2 and fin <= affichage.LARGEUR


@pytest.mark.parametrize("bouton", ["BOUTON_AVANCER", "BOUTON_REJOUER", "BOUTON_MENU"])
def test_les_commandes_restent_dans_la_colonne(bouton):
    x1, _, x2, _ = getattr(affichage, bouton)
    assert 0 <= x1 and x2 < affichage.LARGEUR_COLONNE
