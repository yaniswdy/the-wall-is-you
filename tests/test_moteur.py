import random
from itertools import product

import pytest

from moteur import adjacent, connecte, fin_partie, intention, pivoter, rencontre

SALLES = [s for s in product((False, True), repeat=4) if any(s)]
CROIX = (True,) * 4
COULOIR = (False, True, False, True)


def test_pivoter_sens_horaire_et_quatre_rotations():
    for s in SALLES:
        donjon = [[CROIX, s]]
        pivoter(donjon, (0, 1))
        haut, droite, bas, gauche = s
        assert donjon == [[CROIX, (gauche, haut, droite, bas)]]
        for _ in range(3):
            pivoter(donjon, (0, 1))
        assert donjon == [[CROIX, s]]


def test_adjacent():
    voisines = {(0, 1), (2, 1), (1, 0), (1, 2)}
    for case in product(range(3), repeat=2):
        assert adjacent((1, 1), case) == (case in voisines)


@pytest.mark.parametrize("autre, cote, en_face", [
    ((0, 1), 0, 2), ((1, 2), 1, 3), ((2, 1), 2, 0), ((1, 0), 3, 1)])
def test_connecte_exige_deux_passages_face_a_face(autre, cote, en_face):
    for ouvert_ici, ouvert_en_face in product((False, True), repeat=2):
        donjon = [[(False,) * 4 for _ in range(3)] for _ in range(3)]
        donjon[1][1] = tuple(ouvert_ici and c == cote for c in range(4))
        donjon[autre[0]][autre[1]] = tuple(ouvert_en_face and c == en_face for c in range(4))
        assert bool(connecte(donjon, (1, 1), autre)) == (ouvert_ici and ouvert_en_face)


def distances(donjon, depart):
    """Référence indépendante : relaxation jusqu'à stabilité."""
    pas = {0: (-1, 0), 1: (0, 1), 2: (1, 0), 3: (0, -1)}
    dist, change = {depart: 0}, True
    while change:
        change = False
        for (i, j), d in list(dist.items()):
            for cote, (di, dj) in pas.items():
                v = (i + di, j + dj)
                if (0 <= v[0] < len(donjon) and 0 <= v[1] < len(donjon[0])
                        and donjon[i][j][cote] and donjon[v[0]][v[1]][(cote + 2) % 4]
                        and dist.get(v, 999) > d + 1):
                    dist[v], change = d + 1, True
    return dist


def test_intention_contre_une_reference_sur_grilles_tirees():
    hasard = random.Random(1234)
    vus = {"aucun": 0, "vise": 0, "tronque": 0}
    for _ in range(3000):
        lignes, colonnes = hasard.randint(1, 4), hasard.randint(2, 5)
        donjon = [[hasard.choice(SALLES + [CROIX] * 6) for _ in range(colonnes)]
                  for _ in range(lignes)]
        cases = hasard.sample(list(product(range(lignes), range(colonnes))),
                              min(lignes * colonnes, hasard.randint(2, 5)))
        depart = cases[0]
        dragons = [{"position": c, "niveau": hasard.randint(1, 3)} for c in cases[1:]]
        niveaux = {d["position"]: d["niveau"] for d in dragons}
        dist = distances(donjon, depart)
        atteints = [c for c in niveaux if c in dist]
        resultat = intention(donjon, depart, dragons)
        if not atteints:
            assert resultat is None
            vus["aucun"] += 1
            continue
        chemin, niveau = resultat
        fort = max(niveaux[c] for c in atteints)
        proche = min(dist[c] for c in atteints if niveaux[c] == fort)
        cibles = [c for c in atteints if niveaux[c] == fort and dist[c] == proche]
        fin = chemin[-1]
        assert chemin[0] == depart and niveaux[fin] == niveau
        assert not set(chemin[:-1]) & set(niveaux), "a traversé un dragon"
        assert len(chemin) - 1 == dist[fin], "pas le plus court chemin"
        for a, b in zip(chemin, chemin[1:]):
            assert adjacent(a, b) and connecte(donjon, a, b)
        # le dragon rencontré est sur un plus court chemin vers la cible
        assert any(dist[fin] + distances(donjon, fin).get(c, 999) == proche for c in cibles)
        vus["vise" if fin in cibles else "tronque"] += 1
    assert min(vus.values()) > 50, vus


def dragon(col, niveau):
    return {"position": (0, col), "niveau": niveau}


def test_intention_vise_le_plus_fort_meme_plus_loin():
    donjon = [[CROIX] * 5]
    chemin, niveau = intention(donjon, (0, 2), [dragon(1, 1), dragon(4, 3)])
    assert (chemin, niveau) == ([(0, 2), (0, 3), (0, 4)], 3)


def test_intention_s_arrete_au_premier_dragon():
    donjon = [[COULOIR] * 4]
    assert intention(donjon, (0, 0), [dragon(3, 3), dragon(1, 1)]) == ([(0, 0), (0, 1)], 1)


def test_intention_a_niveau_egal_prend_le_plus_proche():
    donjon = [[COULOIR] * 5]
    for dragons in ([dragon(0, 2), dragon(3, 2)], [dragon(3, 2), dragon(0, 2)]):
        assert intention(donjon, (0, 2), dragons)[0] == [(0, 2), (0, 3)]


def test_intention_aucun_dragon_accessible():
    assert intention([[(True, False, False, False)] * 2], (0, 0), [dragon(1, 1)]) is None


@pytest.mark.parametrize("niveau_dragon, victoire", [(2, True), (3, True), (4, False)])
def test_rencontre_aux_bornes(niveau_dragon, victoire):
    aventurier = {"position": (0, 1), "niveau": 3}
    autre = dragon(0, 9)
    dragons = [autre, dragon(1, niveau_dragon)]
    rencontre(aventurier, dragons)
    if victoire:
        assert aventurier == {"position": (0, 1), "niveau": 4} and dragons == [autre]
    else:
        assert aventurier == {} and len(dragons) == 2


def test_fin_partie():
    aventurier = {"position": (0, 0), "niveau": 1}
    assert fin_partie(aventurier, []) == 1
    assert fin_partie({}, [dragon(1, 1)]) == -1
    assert fin_partie(aventurier, [dragon(1, 1)]) == 0
