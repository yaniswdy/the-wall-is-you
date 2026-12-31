"""Chaque règle du §3 du contrat, dans la vraie boucle de jeu."""
from pathlib import Path

import pytest

import affichage
from conftest import (AVANCER, ECHAP, ESPACE, MENU, QUITTE, R, REJOUER, RETOUR,
                      Fin, au, clic, frappe, salle)
from decharger_fichier_jeu import charger
from solveur import resoudre

PERSO = "chevalier.png"
# Deux tours gagnants sans aucun clic : dragon 1 (1 s de trajet), puis dragon 2.
DEUX_TOURS = "═══\nA 0 0\nD 0 1 1\nD 0 2 2\n"
QUITTER = "Quitter la partie ?"
RECOMMENCER = "Rejouer le niveau ?"


def jouer(ecran, fichier, *evenements):
    """Joue jusqu'au retour au menu."""
    ecran.evenements.extend(evenements)
    assert affichage.boucle_du_jeu(fichier, PERSO) is None
    assert not ecran.evenements and not ecran.programmes, "le jeu a quitté la partie trop tôt"


def etat_initial(fichier):
    donjon, (aventurier, dragons) = charger(affichage.NIVEAUX / fichier)
    return donjon, aventurier, dragons


def images_affichees(ecran):
    """[(nom, x, y)] des images à l'écran, en pixels d'art."""
    return [(Path(a[2]).relative_to(affichage.IMAGES).as_posix(), a[0] // 3, a[1] // 3)
            for nom, a, _ in ecran.formes if nom == "image"]


def questions(ecran):
    return [t for vue in ecran.vues for t in vue if t in (QUITTER, RECOMMENCER)]


def taper(ecran, instant, *evenements):
    """Programme des événements : le premier à `instant`, puis toutes les 10 ms."""
    for k, ev in enumerate(evenements):
        ecran.programmer(instant + 10 * k, ev)


# --- Grilles rectangulaires ---------------------------------------------------

@pytest.mark.parametrize("grille", [
    ["╠═╔║", "╡╗╞╥"],
    ["╠╡", "═╗", "╔╞", "║╥"],
    ["╨╡╥╞═║╔╗"] * 6,
])
def test_rectangle_dessin_et_clics(ecran, niveau, grille):
    lignes, colonnes = len(grille), len(grille[0])
    x0, y0 = max(98, (424 - 35 * colonnes) // 2), (220 - 35 * lignes) // 2
    f = niveau("\n".join(grille) + f"\nA 0 {colonnes - 1}\nD {lignes - 1} 0 9\n")
    donjon, _, _ = etat_initial(f)
    affichage.dessiner_donjon(donjon, {"position": (0, colonnes - 1), "niveau": 1},
                              [{"position": (lignes - 1, 0), "niveau": 9}], PERSO)
    images = images_affichees(ecran)
    for i in range(lignes):
        for j in range(colonnes):
            (nom,) = [n for n, x, y in images if n.startswith("salles/") and (x, y) == (x0 + 35 * j, y0 + 35 * i)]
            assert nom.split("_")[1] == "".join("01"[c] for c in donjon[i][j]), (i, j)
    # chaque personnage tient dans la largeur de sa salle, à 2 pixels près
    for nom, i, j in ((f"personnages/{PERSO}", 0, colonnes - 1), ("dragons/3.png", lignes - 1, 0)):
        ((x, y),) = [(x, y) for n, x, y in images if n == nom]
        assert x0 + 35 * j <= x <= x0 + 35 * j + 17 and y0 + 35 * i <= y <= y0 + 35 * i + 17

    # chaque clic, aux deux coins de la case, fait pivoter cette salle et elle seule
    attendu = [ligne[:] for ligne in donjon]
    ecran.etats.clear()
    clics = []
    for i in range(lignes):
        for j in range(colonnes):
            clics += [au(x0 + 35 * j, y0 + 35 * i), au(x0 + 35 * j + 34, y0 + 35 * i + 34)]
    dehors = [au(x0 - 1, 110), au(x0 + 35 * colonnes, 110), au(x0 + 5, y0 - 1), au(x0 + 5, y0 + 35 * lignes)]
    jouer(ecran, f, *dehors, *clics, ECHAP, clic("Quitter"))
    for k in range(len(clics)):
        i, j = divmod(k // 2, colonnes)
        h, d, b, g = attendu[i][j]
        attendu[i][j] = (g, h, d, b)
        assert ecran.etats[k + 1][0] == attendu, (i, j)


def test_chemin_trace_sur_grille_rectangulaire(ecran, niveau):
    jouer(ecran, niveau("╔═╗\n╨╬╨\nA 1 0\nD 1 2 1\n"), ECHAP)
    # centres des salles : (1,0) monte, va deux fois à droite, redescend
    x, y = 159 + 15, 75 + 17
    attendu = ([(x, y + 35 - 7 * k) for k in range(5)] + [(x + 7 * k, y) for k in range(10)]
               + [(x + 70, y + 7 * k) for k in range(5)])
    assert [(a, b) for n, a, b in images_affichees(ecran) if n == "point.png"] == attendu


def test_seules_les_salles_accessibles_sont_eclairees(ecran, niveau):
    # (0,2) s'ouvre vers (0,1), mais (0,1) est fermée de ce côté
    jouer(ecran, niveau("╞╡═\nA 0 0\nD 0 2 1\n"), ECHAP)
    etats = [n.split("_")[0] for n, _, _ in images_affichees(ecran) if n.startswith("salles/")]
    assert etats == ["salles/claire", "salles/claire", "salles/sombre"]


def test_grille_1x2_jouable(ecran, niveau):
    f = niveau("══\nA 0 0\nD 0 1 1\n")
    jouer(ecran, f, ESPACE, ECHAP)
    assert "Victoire" in ecran.vues[1] and questions(ecran) == []


# --- Erreurs de chargement ----------------------------------------------------

@pytest.mark.parametrize("contenu, message", [
    (None, "absent ou illisible"),
    ("═x\nA 0 0\nD 0 1 1", "ligne 1"),
    (b"\xff\xfe\x00", "UTF-8"),
    ("\n".join(["╬" * 8] * 7) + "\nA 0 0\nD 0 1 1", "trop grande"),
    ("\n".join(["╬" * 9] * 6) + "\nA 0 0\nD 0 1 1", "trop grande"),
])
def test_niveau_injouable(ecran, niveau, tmp_path, contenu, message):
    niveau("")
    if isinstance(contenu, str):
        niveau(contenu)
    elif contenu:
        (tmp_path / "test.txt").write_bytes(contenu)
    else:
        (tmp_path / "test.txt").unlink()
    # seul un clic sur Retour sort de l'écran d'erreur
    jouer(ecran, "test.txt", ESPACE, ECHAP, R, au(200, 100), RETOUR)
    assert ecran.etats == []
    assert message in " ".join(ecran.vues[-1]) and "Retour" in ecran.vues[-1]


def test_6x8_acceptee(ecran, niveau):
    jouer(ecran, niveau("\n".join(["╬" * 8] * 6) + "\nA 5 7\nD 0 0 1"), ECHAP)
    assert len(ecran.etats) == 1


def test_apres_une_erreur_on_revient_au_menu(ecran, niveau):
    niveau("n'importe quoi", "map1.txt")
    ecran.evenements.extend([clic("Jouer"), clic("I"), clic("Chevalier"), RETOUR, clic("Quitter")])
    with pytest.raises(Fin):
        affichage.boucle_menu()
    assert "The Wall is You" in ecran.vues[-1] and ecran.fermetures == 1


def test_les_erreurs_hors_chargement_ne_sont_pas_masquees(ecran, niveau, monkeypatch):
    def casse(*a):
        raise ValueError("bogue")
    monkeypatch.setattr(affichage, "pivoter", casse)
    ecran.evenements.append(salle(0, 0))
    with pytest.raises(ValueError, match="bogue"):
        affichage.boucle_du_jeu(niveau(DEUX_TOURS), PERSO)


# --- Déplacement et Espace ----------------------------------------------------

def test_un_seul_tour_malgre_le_double_appui_dans_un_vrai_niveau(ecran):
    donjon, aventurier, dragons = etat_initial("map2.txt")
    premier_tour = resoudre(donjon, aventurier, dragons)[0][0]
    ecran.evenements.extend(salle(*case) for case in premier_tour)
    ecran.evenements.append(lambda e: (e.programmer(e.ms + 100, ESPACE), ESPACE)[1])
    ecran.evenements.extend([ECHAP, clic("Quitter")])
    assert affichage.boucle_du_jeu("map2.txt", PERSO) is None
    _, aventurier, dragons = ecran.etats[-1]
    assert aventurier["niveau"] == 2 and len(dragons) == 1
    assert not any("Défaite" in vue for vue in ecran.vues)


@pytest.mark.parametrize("delai", [250, 500, 1000, 1500, 5000])
@pytest.mark.parametrize("fin", range(6000, 6040, 10))
def test_espace_maintenu_ne_lance_qu_un_tour(ecran, niveau, delai, fin):
    # quel que soit le délai de répétition, et l'instant du relâchement entre deux répétitions
    ecran.maintenir_espace(20, fin, delai)
    jouer(ecran, niveau(DEUX_TOURS), ECHAP, clic("Quitter"))
    assert len(ecran.etats[-1][2]) == 1


def test_relacher_puis_rappuyer_lance_le_tour_suivant(ecran, niveau):
    ecran.maintenir_espace(20, 3000)
    ecran.maintenir_espace(3030, 3100)
    jouer(ecran, niveau(DEUX_TOURS), ECHAP)
    assert "Victoire" in ecran.vues[-1]


def test_second_appui_maintenu_pendant_le_deplacement(ecran, niveau):
    ecran.maintenir_espace(20, 100)
    ecran.maintenir_espace(300, 4000, delai=1500)
    jouer(ecran, niveau(DEUX_TOURS), ECHAP, clic("Quitter"))
    assert len(ecran.etats[-1][2]) == 1


def test_clics_actifs_quand_espace_reste_enfonce(ecran, niveau):
    # relâchement jamais reçu (fenêtre inactive) : le jeu répond, l'appui suivant débloque
    ecran.maintenir_espace(20, 5000, delai=9000)
    ecran.programmer(2000, salle(0, 0))
    ecran.programmer(4990, ESPACE)
    ecran.programmer(5100, ESPACE)
    f = niveau(DEUX_TOURS)
    jouer(ecran, f, ECHAP)
    assert ecran.etats[4][0] != etat_initial(f)[0] and "Victoire" in ecran.vues[-1]


def test_espace_maintenu_sans_chemin_ne_part_pas_au_clic(ecran, niveau):
    ecran.maintenir_espace(20, 3000)
    ecran.programmer(1000, salle(0, 0))  # ouvre le chemin
    jouer(ecran, niveau("║═\nA 0 0\nD 0 1 1\n"), ECHAP, clic("Quitter"))
    assert len(ecran.etats[-1][2]) == 1


def test_espace_maintenu_apres_recommencer(ecran, niveau):
    ecran.maintenir_espace(20, 4000)
    ecran.programmer(2000, R)
    f = niveau("══\nA 0 0\nD 0 1 1\n")
    jouer(ecran, f, ECHAP)
    assert ecran.etats[-1] == etat_initial(f)


def test_appui_normal_juste_apres_le_deplacement(ecran, niveau):
    taper(ecran, 20, ESPACE)
    ecran.programmer(1040, ESPACE)
    jouer(ecran, niveau(DEUX_TOURS), ECHAP)
    assert "Victoire" in ecran.vues[-1] and ecran.etats[-1][2] == []


def test_un_demi_seconde_par_case(ecran, niveau):
    ecran.programmer(20, ESPACE)
    jouer(ecran, niveau(DEUX_TOURS), lambda e: (setattr(e, "fin", e.ms), ECHAP)[1],
          clic("Quitter"))
    assert 1020 <= ecran.fin <= 1040
    assert [e[1]["position"] for e in ecran.etats[1:3]] == [(0, 0), (0, 1)]


def test_clics_et_touches_perdus_pendant_le_deplacement(ecran, niveau):
    ecran.programmer(20, ESPACE)
    taper(ecran, 100, salle(0, 0), R, ECHAP, MENU, AVANCER)
    taper(ecran, 900, salle(0, 2), R, ECHAP, MENU, AVANCER)
    f = niveau(DEUX_TOURS)
    jouer(ecran, f, ECHAP, clic("Quitter"))
    donjon, aventurier, dragons = ecran.etats[-1]
    assert donjon == etat_initial(f)[0]
    assert aventurier == {"position": (0, 1), "niveau": 2} and len(dragons) == 1
    assert questions(ecran) == [QUITTER]


def test_croix_pendant_le_deplacement(ecran, niveau):
    ecran.programmer(20, ESPACE)
    ecran.programmer(200, QUITTE)
    with pytest.raises(Fin):
        affichage.boucle_du_jeu(niveau(DEUX_TOURS), PERSO)
    assert ecran.fermetures == 1 and ecran.ms <= 210


def test_croix_pendant_l_attente_du_relachement(ecran, niveau):
    for t in range(0, 2000, 33):
        ecran.programmer(t, ESPACE)
    ecran.programmer(1500, QUITTE)
    with pytest.raises(Fin):
        affichage.boucle_du_jeu(niveau(DEUX_TOURS), PERSO)
    assert ecran.ms <= 1510


# --- R, Échap, Retour et confirmation ----------------------------------------

@pytest.mark.parametrize("sortie", [ECHAP, MENU])
def test_partie_intacte_retour_direct(ecran, niveau, sortie):
    jouer(ecran, niveau(DEUX_TOURS), sortie)
    assert questions(ecran) == []


@pytest.mark.parametrize("touche", ["r", "R"])
def test_r_sur_partie_intacte_sans_question(ecran, niveau, touche):
    jouer(ecran, niveau(DEUX_TOURS), frappe(touche), ECHAP)
    assert questions(ecran) == [] and len(ecran.etats) == 2


def test_espace_sans_chemin_n_entame_pas_la_partie(ecran, niveau):
    jouer(ecran, niveau("║║\nA 0 0\nD 0 1 1\n"), ESPACE, ECHAP)
    assert questions(ecran) == []


@pytest.mark.parametrize("demande, question", [(ECHAP, QUITTER), (MENU, QUITTER), (R, RECOMMENCER), (REJOUER, RECOMMENCER)])
@pytest.mark.parametrize("action", [salle(0, 0), ESPACE], ids=["pivot", "tour"])
def test_continuer_rend_la_partie_exacte(ecran, niveau, demande, question, action):
    jouer(ecran, niveau(DEUX_TOURS), action, demande,
          ESPACE, R, ECHAP, salle(0, 0), MENU, AVANCER,  # tout est sans effet
          clic("Continuer"), ECHAP, clic("Quitter"))
    avant, apres = ecran.etats[-2], ecran.etats[-1]
    assert avant == apres
    assert ecran.chemins[-1] == ecran.chemins[-2]
    assert questions(ecran)[:7] == [question] * 7 and questions(ecran)[-1] == QUITTER
    assert len(questions(ecran)) == 8


@pytest.mark.parametrize("action", [[salle(0, 0)], [ESPACE], [salle(0, 1), salle(0, 1), ESPACE]],
                         ids=["pivot", "tour", "pivots et tour"])
def test_recommencer_rend_l_etat_initial(ecran, niveau, action):
    f = niveau(DEUX_TOURS)
    jouer(ecran, f, *action, R, clic("Rejouer"), ECHAP)
    assert ecran.etats[-1] == etat_initial(f)
    assert questions(ecran) == [RECOMMENCER]  # la nouvelle partie n'est pas entamée


def test_recommencer_recalcule_le_chemin(ecran, niveau):
    jouer(ecran, niveau(DEUX_TOURS), ESPACE, R, clic("Rejouer"), ESPACE,
          ECHAP, clic("Quitter"))
    assert ecran.chemins[4] == [(0, 0), (0, 1)]  # après R
    assert [e[1]["position"] for e in ecran.etats[5:7]] == [(0, 0), (0, 1)]


def double(premier):
    """Double-clic : le second clic arrive 200 ms après le premier, au même endroit."""
    def cliquer(ecran):
        ev = ecran.resoudre(premier)
        ecran.programmer(ecran.ms + 600, ev)  # ms avance de 400 à chaque action
        return ev
    return cliquer


@pytest.mark.parametrize("bouton", ["Rejouer", "Continuer"])
def test_double_clic_sur_la_confirmation_ne_pivote_rien(ecran, niveau, bouton):
    f = niveau("\n".join(["╠" * 8] * 6) + "\nA 5 7\nD 0 0 1")
    jouer(ecran, f, salle(3, 7), R, double(clic(bouton)), ECHAP,
          *([clic("Quitter")] if bouton == "Continuer" else []))
    attendu = etat_initial(f) if bouton == "Rejouer" else ecran.etats[1]
    assert ecran.etats[-1] == attendu


def test_double_clic_sur_un_niveau_ne_choisit_pas_de_heros(ecran, monkeypatch):
    # (230, 150) est à la fois dans la porte V et dans la niche de l'archère
    monkeypatch.setattr(affichage, "boucle_du_jeu", lambda *a: pytest.fail("un héros a été choisi"))
    ecran.evenements.extend([clic("Jouer"), double(au(230, 150)), QUITTE])
    with pytest.raises(Fin):
        affichage.boucle_menu()
    assert "Choisir un héros" in ecran.vues[-1]


def test_partie_entiere_a_la_souris(ecran, niveau):
    f = niveau(DEUX_TOURS)
    jouer(ecran, f, AVANCER, AVANCER, REJOUER, MENU)
    assert any("Victoire" in vue for vue in ecran.vues)
    assert ecran.etats[-1] == etat_initial(f) and questions(ecran) == []


def test_avancer_ignore_le_double_clic(ecran, niveau):
    # le second clic tombe pendant le déplacement
    jouer(ecran, niveau(DEUX_TOURS), double(AVANCER), ECHAP, clic("Quitter"))
    assert len(ecran.etats[-1][2]) == 1


@pytest.mark.parametrize("contenu, combat", [
    (DEUX_TOURS, ["heros_chiffre_1", "dragon_chiffre_1"]),
    ("══\nA 0 0\nD 0 1 12\n", ["heros_chiffre_1", "dragon_chiffre_1", "dragon_chiffre_2"]),
    ("║║\nA 0 0\nD 0 1 1\n", []),
])
def test_prochain_combat(ecran, niveau, contenu, combat):
    jouer(ecran, niveau(contenu), ECHAP)
    colonne = [Path(n).stem for n, x, _ in images_affichees(ecran) if x < 96]
    assert [n for n in colonne if "chiffre" in n] == combat
    assert ("epees" in colonne) == bool(combat)


def test_les_yeux_suivent_l_aventurier(ecran, niveau):
    f = niveau("══════\nA 0 0\nD 0 5 1\n")
    ecran.programmer(1000, ESPACE)
    vus = []
    jouer(ecran, f, lambda e: (vus.append(dict(affichage.regards)), ECHAP)[1])
    assert vus[0]["droite"][0] < 5 and vus[0]["gauche"] == (5, 0)
    assert affichage.regards["droite"][0] > -5  # l'aventurier est passé sous l'œil droit
    images = [n for n, _, _ in images_affichees(ecran)]
    assert "yeux/grand_ferme.png" in images     # victoire : le donjon s'endort


@pytest.mark.parametrize("contenu, message", [
    (DEUX_TOURS, "Victoire"), ("══\nA 0 0\nD 0 1 2\n", "Défaite")])
def test_partie_finie_puis_r_sans_question(ecran, niveau, contenu, message):
    f = niveau(contenu)
    jouer(ecran, f, ESPACE, ESPACE, salle(0, 0), ESPACE, R, ECHAP)
    assert message in ecran.vues[-2] and message not in ecran.vues[-1]
    assert ecran.etats[-1] == etat_initial(f) and questions(ecran) == []


@pytest.mark.parametrize("sortie", [ECHAP, MENU])
def test_partie_finie_sortie_sans_question(ecran, niveau, sortie):
    jouer(ecran, niveau("══\nA 0 0\nD 0 1 1\n"), ESPACE, sortie)
    assert questions(ecran) == []


@pytest.mark.parametrize("avant", [[], [salle(0, 0), ECHAP]], ids=["partie", "confirmation"])
def test_croix_en_partie_sans_confirmation(ecran, niveau, avant):
    ecran.evenements.extend([salle(0, 0)] + avant[1:] + [QUITTE])
    with pytest.raises(Fin):
        affichage.boucle_du_jeu(niveau(DEUX_TOURS), PERSO)
    assert not ecran.evenements and ecran.fermetures == 1


@pytest.mark.parametrize("chemin", [
    [], [clic("Jouer")], [clic("Jouer"), clic("I")], [clic("Règles")],
], ids=["menu", "niveaux", "personnages", "règles"])
def test_croix_sur_les_ecrans_du_menu(ecran, chemin):
    ecran.evenements.extend(chemin + [QUITTE])
    with pytest.raises(Fin):
        affichage.boucle_menu()
    assert ecran.fermetures == 1


def test_croix_sur_l_ecran_d_erreur(ecran, niveau):
    niveau("")
    ecran.evenements.append(QUITTE)
    with pytest.raises(Fin):
        affichage.boucle_du_jeu("absent.txt", PERSO)


def test_les_commandes_mentionnent_les_touches(ecran, niveau):
    jouer(ecran, niveau(DEUX_TOURS), ECHAP)
    assert {"Avancer", "Espace", "Rejouer", "R", "Menu", "Échap"} <= set(ecran.vues[0])
