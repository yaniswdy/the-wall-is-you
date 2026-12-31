"""Les huit niveaux : solubles, sans solution offerte, et chacun fidèle à son idée.

Ces mesures sont des indicateurs. Elles ne remplacent pas l'avis d'un joueur.
"""
from copy import deepcopy
from functools import lru_cache

import pytest

import affichage
import analyse as analyse_enigme
from analyse import analyser, impasses_prouvees, perdue, reussite_naive, solution_principale
from conftest import AVANCER, ECHAP, salle
from decharger_fichier_jeu import charger
from moteur import fin_partie, intention, rencontre
from solveur import orientations, resoudre

NUMEROS = range(1, len(affichage.BOUTONS_NIVEAUX) + 1)


@lru_cache(maxsize=None)
def niveau(numero):
    donjon, (aventurier, dragons) = charger(affichage.NIVEAUX / f"map{numero}.txt")
    return donjon, aventurier, dragons


@lru_cache(maxsize=None)
def analyse(numero):
    return analyser(*niveau(numero))


def tours(numero):
    """Suite des combats de la solution principale."""
    return solution_principale(analyse(numero), *niveau(numero)[1:])


def appats(numero):
    donjon, _, dragons = niveau(numero)
    return analyse_enigme.appats(donjon, dragons, tours(numero))


def detours_forces(numero):
    donjon, _, dragons = niveau(numero)
    return analyse_enigme.detours_forces(donjon, dragons, tours(numero))


# --- Règles communes ------------------------------------------------------------

def test_huit_niveaux_et_huit_portes():
    fichiers = {f.name for f in affichage.NIVEAUX.iterdir()}
    assert fichiers == {f"map{n}.txt" for n in range(1, 9)}
    assert len(affichage.BOUTONS_NIVEAUX) == len(affichage.CHIFFRES_ROMAINS) == 8


@pytest.mark.parametrize("numero", NUMEROS)
def test_gagnable_dans_la_vraie_boucle(ecran, numero):
    solution = resoudre(*niveau(numero))
    assert solution is not None
    for clics, _ in solution:
        ecran.evenements.extend([salle(*case) for case in clics] + [AVANCER])
    ecran.evenements.append(ECHAP)
    assert affichage.boucle_du_jeu(f"map{numero}.txt", "mage.png") is None
    assert not ecran.evenements
    assert "Victoire" in ecran.vues[-1] and ecran.etats[-1][2] == []


@pytest.mark.parametrize("numero", NUMEROS)
def test_le_depart_n_offre_pas_la_solution(numero):
    """« Avancer » sans rien tourner ne gagne pas, et chaque tour demande de réfléchir."""
    donjon, aventurier, dragons = deepcopy(niveau(numero))
    while fin_partie(aventurier, dragons) == 0:
        prevu = intention(donjon, aventurier["position"], dragons)
        if prevu is None:
            break
        aventurier["position"] = prevu[0][-1]
        rencontre(aventurier, dragons)
    assert fin_partie(aventurier, dragons) != 1
    # plusieurs salles différentes sont à tourner
    clics = [case for tour, _ in resoudre(*niveau(numero)) for case in tour]
    assert len(set(clics)) >= (2 if numero == 1 else 3)


@pytest.mark.parametrize("numero", NUMEROS)
def test_grilles_compactes_et_lisibles(numero):
    donjon, aventurier, dragons = niveau(numero)
    assert len(donjon) <= 5 and len(donjon[0]) <= 6
    cases = [p["position"] for p in (aventurier, *dragons)]
    for k, (i, j) in enumerate(cases):
        assert all(abs(i - a) + abs(j - b) >= 2 for a, b in cases[:k]), "personnages collés"


def test_les_niveaux_sont_tous_differents():
    """Même en ignorant l'orientation, aucune grille n'est la copie, tournée ou en miroir, d'une autre."""
    vues = set()
    for numero in NUMEROS:
        grille = [[max(orientations(s)) for s in ligne] for ligne in niveau(numero)[0]]
        variantes = set()
        for _ in range(4):
            grille = [list(ligne) for ligne in zip(*grille[::-1])]
            variantes |= {str(grille), str([ligne[::-1] for ligne in grille])}
        assert not variantes & vues
        vues |= variantes


# --- L'idée de chaque niveau ------------------------------------------------------

def test_1_relier_deux_salles():
    _, _, dragons = niveau(1)
    assert len(dragons) == 1 and reussite_naive(*niveau(1)) == 100


def test_2_le_plus_faible_d_abord():
    donjon, aventurier, dragons = niveau(2)
    # au départ, l'aventurier court vers le dragon qui le tuerait
    assert intention(donjon, aventurier["position"], dragons)[1] == 2
    assert reussite_naive(*niveau(2)) >= 50


def test_3_fermer_un_passage():
    donjon, aventurier, dragons = niveau(3)
    assert intention(donjon, aventurier["position"], dragons)[1] > 1
    # ouvrir un chemin ne suffit pas : l'autre dragon reste souvent accessible
    assert reussite_naive(*niveau(3)) <= 35
    assert appats(3) == [] and detours_forces(3) == []


def test_4_le_carrefour_ne_se_ferme_pas():
    donjon, aventurier, dragons = niveau(4)
    murees = [[(False,) * 4 if all(s) else s for s in ligne] for ligne in donjon]
    assert perdue(murees, aventurier["position"], dragons, 1), "les carrefours sont évitables"
    assert appats(4) == [] and reussite_naive(*niveau(4)) <= 30


def test_5_un_dragon_sert_d_appat():
    assert len(appats(5)) >= 1
    assert reussite_naive(*niveau(5)) <= 20


def test_6_le_plus_court_chemin_est_un_piege():
    assert len(detours_forces(6)) >= 2
    assert reussite_naive(*niveau(6)) <= 10


def choix_pieges(numero):
    """Impasses prouvées, et parmi elles celles qui guettent dès le premier combat."""
    donjon, _, dragons = niveau(numero)
    preuves = impasses_prouvees(donjon, dragons, analyse(numero))
    return preuves, [p for p in preuves if len(p[1]) == len(dragons)]


def test_7_l_ordre_compte_entre_dragons_egaux():
    donjon, _, dragons = niveau(7)
    _, au_depart = choix_pieges(7)
    assert len(au_depart) == 1
    assert len(donjon) * len(donjon[0]) < len(niveau(6)[0]) * len(niveau(6)[0][0])  # plus petit que le 6
    assert reussite_naive(*niveau(7)) <= 10


def test_8_tout_a_la_fois():
    preuves, _ = choix_pieges(8)
    assert preuves and detours_forces(8) and appats(8)
    assert reussite_naive(*niveau(8)) <= 5
