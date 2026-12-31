"""Solveur de niveaux : outil de test, pas une fonctionnalité du jeu.

Toutes les règles viennent de moteur.py : pivoter, intention, rencontre, fin_partie.
Les rotations étant libres et illimitées, l'état utile est (position, dragons restants).
"""
from collections import deque
from copy import deepcopy

from moteur import fin_partie, intention, pivoter, quel_cote_adjacent, rencontre

LIMITE_CHEMINS = 300        # chemins essayés par dragon visé
LIMITE_FILE = 100_000       # chemins partiels en attente
LIMITE_ORIENTATIONS = 500   # orientations du donjon essayées par chemin
COTES = {"haut": 0, "droite": 1, "bas": 2, "gauche": 3}


def orientations(salle):
    """{orientation: nombre de clics}, obtenu en pivotant avec le moteur."""
    essai, vues = [[salle]], {}
    for clics in range(4):
        vues.setdefault(essai[0][0], clics)
        pivoter(essai, (0, 0))
    return vues


def _voisins(donjon, case):
    i, j = case
    for v in ((i - 1, j), (i, j + 1), (i + 1, j), (i, j - 1)):
        if 0 <= v[0] < len(donjon) and 0 <= v[1] < len(donjon[0]):
            yield v


def _ouvrables(salle, cases, case):
    """Orientations de la salle qui ouvrent un passage vers chacune des cases."""
    cotes = [COTES[quel_cote_adjacent(case, autre)] for autre in cases]
    return [o for o in orientations(salle) if all(o[c] for c in cotes)]


def _chemins(donjon, depart, cible, interdits):
    """Chemins simples ouvrables de depart à cible, du plus court au plus long."""
    file, trouves = deque([[depart]]), 0
    while file and trouves < LIMITE_CHEMINS and len(file) < LIMITE_FILE:
        chemin = file.popleft()
        case = chemin[-1]
        for v in _voisins(donjon, case):
            if v in chemin or v in interdits:
                continue
            avant = chemin[-2:-1]
            if not _ouvrables(donjon[case[0]][case[1]], avant + [v], case):
                continue
            if v == cible:
                if _ouvrables(donjon[v[0]][v[1]], [case], v):
                    trouves += 1
                    yield chemin + [v]
            else:
                file.append(chemin + [v])


def _orienter(donjon, position, dragons, voulu):
    """
    Cherche une orientation du donjon qui mène au bout du chemin voulu.
    Renvoie (donjon orienté, chemin prévu par le moteur) ou None.
    """
    permises = {}
    for k, case in enumerate(voulu):
        voisines = voulu[max(k - 1, 0):k] + voulu[k + 1:k + 2]
        permises[case] = _ouvrables(donjon[case[0]][case[1]], voisines, case)
    depart = deepcopy(donjon)
    for (i, j), choix in permises.items():
        if depart[i][j] not in choix:
            depart[i][j] = choix[0]
    pile, vues = [depart], {str(depart)}
    while pile:
        essai = pile.pop()
        chemin = intention(essai, position, dragons)[0]
        if chemin[-1] == voulu[-1]:
            return essai, chemin
        # tourner une salle du chemin indésirable, sans casser le chemin voulu
        for i, j in chemin:
            for o in permises.get((i, j), orientations(essai[i][j])):
                if o == essai[i][j]:
                    continue
                suivant = [ligne[:] for ligne in essai]
                suivant[i][j] = o
                if str(suivant) not in vues and len(vues) < LIMITE_ORIENTATIONS:
                    vues.add(str(suivant))
                    pile.append(suivant)
    return None


def _clics(avant, apres):
    return [(i, j) for i, ligne in enumerate(avant) for j, salle in enumerate(ligne)
            for _ in range(orientations(salle)[apres[i][j]])]


def resoudre(donjon, aventurier, dragons):
    """
    Renvoie la liste des tours (clics, chemin) menant à la victoire, sans modifier
    les arguments. None signifie « pas de solution trouvée » : une limite de
    recherche (LIMITE_CHEMINS, LIMITE_FILE, LIMITE_ORIENTATIONS) a pu être atteinte.
    """
    echecs = set()

    def chercher(salles, heros, restants):
        if fin_partie(heros, restants) == 1:
            return []
        etat = (heros["position"], tuple(sorted(d["position"] for d in restants)))
        if etat in echecs:
            return None
        for k, dragon in enumerate(restants):
            apres, reste = dict(heros), deepcopy(restants)
            apres["position"] = dragon["position"]
            rencontre(apres, reste)
            if fin_partie(apres, reste) == -1:
                continue
            autres = {d["position"] for n, d in enumerate(restants) if n != k}
            for voulu in _chemins(salles, heros["position"], dragon["position"], autres):
                trouve = _orienter(salles, heros["position"], restants, voulu)
                if trouve is None:
                    continue
                oriente, chemin = trouve
                suite = chercher(oriente, apres, reste)
                if suite is not None:
                    return [(_clics(salles, oriente), chemin)] + suite
                break  # l'état suivant ne dépend pas du chemin choisi
        echecs.add(etat)
        return None

    return chercher(deepcopy(donjon), dict(aventurier), deepcopy(dragons))
