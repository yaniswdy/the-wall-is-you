import random
from copy import deepcopy
from itertools import product

import pytest

from decharger_fichier_jeu import creer_plateau
from moteur import fin_partie, intention, pivoter, rencontre
from solveur import orientations, resoudre


def appliquer(donjon, aventurier, dragons, tours):
    """Rejoue une solution avec le moteur seul."""
    donjon, aventurier, dragons = deepcopy((donjon, aventurier, dragons))
    for clics, chemin in tours:
        for case in clics:
            pivoter(donjon, case)
        assert intention(donjon, aventurier["position"], dragons)[0] == chemin
        aventurier["position"] = chemin[-1]
        rencontre(aventurier, dragons)
    return fin_partie(aventurier, dragons)


def exhaustif(donjon, aventurier, dragons):
    """Vrai si une suite d'orientations quelconques gagne : on les essaie toutes."""
    lignes, colonnes = len(donjon), len(donjon[0])
    grilles = [[list(g[i * colonnes:(i + 1) * colonnes]) for i in range(lignes)]
               for g in product(*(orientations(s) for ligne in donjon for s in ligne))]

    def gagne(heros, restants):
        if fin_partie(heros, restants) != 0:
            return fin_partie(heros, restants) == 1
        fins = set()
        for g in grilles:
            res = intention(g, heros["position"], restants)
            if res:
                fins.add(res[0][-1])
        for fin in fins:
            h, r = dict(heros, position=fin), deepcopy(restants)
            rencontre(h, r)
            if gagne(h, r):
                return True
        return False

    return gagne(aventurier, dragons)


@pytest.mark.parametrize("lignes, colonnes, essais", [(2, 2, 150), (2, 3, 100), (3, 2, 50)])
def test_solveur_contre_la_recherche_exhaustive(lignes, colonnes, essais):
    hasard = random.Random(2024)
    vus = {True: 0, False: 0}
    for essai in range(essais):
        grille = ["".join(hasard.choice("═║╔╗╚╝╠╣╦╩╨╡╥╞╬") for _ in range(colonnes))
                  for _ in range(lignes)]
        donjon = creer_plateau(grille, range(1, lignes + 1))
        cases = hasard.sample(list(product(range(lignes), range(colonnes))),
                              hasard.randint(2, 4))
        aventurier = {"position": cases[0], "niveau": 1}
        dragons = [{"position": c, "niveau": hasard.randint(1, 3)} for c in cases[1:]]
        copie = deepcopy((donjon, aventurier, dragons))
        tours = resoudre(donjon, aventurier, dragons)
        assert (donjon, aventurier, dragons) == copie, "arguments modifiés"
        possible = exhaustif(donjon, aventurier, dragons)
        assert (tours is not None) == possible, (essai, grille, aventurier, dragons)
        if tours is not None:
            assert appliquer(donjon, aventurier, dragons, tours) == 1
        vus[possible] += 1
    assert min(vus.values()) >= 5, vus
