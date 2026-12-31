"""Analyse d'une énigme : outil de conception et de test, pas une fonctionnalité du jeu.

Après chaque combat, toutes les orientations restent possibles. Une partie se résume
donc à des étapes (position, dragons restants), reliées par les combats faisables.
"""
import random
from copy import deepcopy

from moteur import connecte, fin_partie, intention, rencontre
from solveur import _chemins, _orienter, _ouvrables, _voisins, orientations

LIMITE_ESSAIS = 60_000  # orientations partielles essayées


def faisable(donjon, position, dragons, cible, sans_plus_fort=False, longueur_max=None):
    """
    Existe-t-il une orientation du donjon qui mène l'aventurier à cible ?
    sans_plus_fort : interdit en plus qu'un dragon plus fort soit accessible.
    longueur_max : nombre maximal de salles du chemin suivi, départ compris.
    Recherche exhaustive : seules comptent les salles que l'aventurier touche.
    Renvoie None si la limite est atteinte.
    """
    niveaux = {d["position"]: d["niveau"] for d in dragons}
    interdits = {p for p, n in niveaux.items() if sans_plus_fort and n > niveaux[cible]}
    essais = 0

    def accessibles(salles):
        """Salles accessibles, et une salle non orientée vers laquelle un passage s'ouvre."""
        vues, pile = {position}, [position]
        while pile:
            case = pile.pop()
            for v in _voisins(donjon, case):
                if v in vues:
                    continue
                if salles[v[0]][v[1]] is None:
                    if _ouverte(salles[case[0]][case[1]], case, v):
                        return vues, v
                elif connecte(salles, case, v):
                    vues.add(v)
                    pile.append(v)
        return vues, None

    def chercher(salles):
        nonlocal essais
        essais += 1
        if essais > LIMITE_ESSAIS:
            return None
        vues, libre = accessibles(salles)
        if vues & interdits:
            return False
        if libre is None:
            complet = [[salles[i][j] or s for j, s in enumerate(ligne)] for i, ligne in enumerate(donjon)]
            # les salles non orientées ne sont touchées par aucun passage ouvert
            resultat = intention(complet, position, dragons) if cible in vues else None
            return resultat is not None and resultat[0][-1] == cible \
                and (longueur_max is None or len(resultat[0]) <= longueur_max)
        i, j = libre
        choix = sorted(orientations(donjon[i][j]), key=lambda o: _ouverte(o, libre, position))
        for o in choix:
            suite = [ligne[:] for ligne in salles]
            suite[i][j] = o
            trouve = chercher(suite)
            if trouve is not False:
                return trouve
        return False

    vide = [[None] * len(ligne) for ligne in donjon]
    for o in orientations(donjon[position[0]][position[1]]):
        depart = [ligne[:] for ligne in vide]
        depart[position[0]][position[1]] = o
        trouve = chercher(depart)
        if trouve is not False:
            return trouve
    return False


def _ouverte(salle, case, voisine):
    """La salle s'ouvre-t-elle vers la case voisine ?"""
    i, j = voisine[0] - case[0], voisine[1] - case[1]
    cotes = {(-1, 0): 0, (0, 1): 1, (1, 0): 2, (0, -1): 3}
    return (i, j) in cotes and salle[cotes[i, j]]


def combat(donjon, position, dragons, cible):
    """
    Cherche comment mener l'aventurier à cible. Renvoie None si aucun chemin ne
    s'ouvre, sinon {"chemin", "donjon", "rang", "detour"} ; "chemin" vaut None si
    des chemins s'ouvrent mais qu'un autre dragon attire toujours l'aventurier.
    rang : nombre de chemins, du plus court au plus long, qui échouent avant le bon.
    """
    autres = {d["position"] for d in dragons} - {cible}
    plus_court, rang = None, 0
    for rang, voulu in enumerate(_chemins(donjon, position, cible, autres)):
        plus_court = plus_court or len(voulu)
        trouve = _orienter(donjon, position, dragons, voulu)
        if trouve:
            return {"donjon": trouve[0], "chemin": trouve[1], "rang": rang,
                    "detour": len(trouve[1]) - plus_court}
    return plus_court and {"donjon": None, "chemin": None, "rang": rang + 1, "detour": None}


def analyser(donjon, aventurier, dragons):
    """
    Parcourt toutes les étapes de la partie. Renvoie {"etapes", "gagnantes", "impasses"} :
    etapes[étape] = {cible: combat} pour les combats que l'aventurier peut gagner ;
    gagnantes : étapes d'où l'on peut encore gagner ;
    impasses : (étape, cible) où un combat gagné rend la partie impossible à finir.
    """
    etapes, gagnantes, impasses = {}, set(), []

    def explorer(heros, restants):
        etape = (heros["position"], frozenset(d["position"] for d in restants))
        if fin_partie(heros, restants) == 1:
            gagnantes.add(etape)
        if etape in etapes or etape in gagnantes:
            return etape
        etapes[etape] = combats = {}
        for dragon in restants:
            cible = dragon["position"]
            if dragon["niveau"] <= heros["niveau"]:
                combats[cible] = combat(donjon, heros["position"], restants, cible)
        suites = {}
        for cible, resultat in combats.items():
            if resultat and resultat["chemin"]:
                apres, reste = dict(heros, position=cible), deepcopy(restants)
                rencontre(apres, reste)
                suites[cible] = explorer(apres, reste)
        if any(suite in gagnantes for suite in suites.values()):
            gagnantes.add(etape)
            impasses.extend((etape, cible) for cible, suite in suites.items() if suite not in gagnantes)
        return etape

    explorer(dict(aventurier), deepcopy(dragons))
    return {"etapes": etapes, "gagnantes": gagnantes, "impasses": impasses}


def perdue(donjon, position, dragons, niveau):
    """
    Vrai si l'on a la preuve que l'aventurier ne peut plus gagner : la recherche
    exhaustive de faisable, répétée pour tous les ordres de combat.
    """
    if not dragons:
        return False
    for dragon in dragons:
        if dragon["niveau"] > niveau:
            continue
        reste = [d for d in dragons if d is not dragon]
        if not perdue(donjon, dragon["position"], reste, niveau + 1) \
                and faisable(donjon, position, dragons, dragon["position"]) is not False:
            return False
    return True


def impasses_prouvees(donjon, dragons, analyse):
    """Impasses de l'analyse dont on a la preuve (voir perdue)."""
    preuves = []
    for (position, restants), cible in analyse["impasses"]:
        reste = [d for d in dragons if d["position"] in restants - {cible}]
        if perdue(donjon, cible, reste, len(dragons) - len(reste) + 1):
            preuves.append((position, restants, cible))
    return preuves


def solution_principale(analyse, aventurier, dragons):
    """Suite des combats [(étape, cible, combat)] d'une solution, par le moindre détour."""
    niveaux = {d["position"]: d["niveau"] for d in dragons}
    etape, suite = (aventurier["position"], frozenset(niveaux)), []
    while etape[1]:
        choix = [(c["rang"], cible, c) for cible, c in analyse["etapes"][etape].items()
                 if c and c["chemin"] and (cible, etape[1] - {cible}) in analyse["gagnantes"]]
        _, cible, resultat = min(choix, key=lambda t: t[:2])
        suite.append((etape, cible, resultat))
        etape = (cible, etape[1] - {cible})
    return suite


def appats(donjon, dragons, tours):
    """Cibles pour lesquelles un dragon plus fort doit rester accessible (preuve exhaustive)."""
    return [cible for (position, restants), cible, _ in tours
            if faisable(donjon, position, [d for d in dragons if d["position"] in restants],
                        cible, sans_plus_fort=True) is False]


def detours_forces(donjon, dragons, tours):
    """Cibles qu'aucun des plus courts chemins ne permet d'atteindre (preuve exhaustive)."""
    return [cible for (position, restants), cible, combat in tours if combat["detour"]
            and faisable(donjon, position, [d for d in dragons if d["position"] in restants], cible,
                         longueur_max=len(combat["chemin"]) - combat["detour"]) is False]


def joueur_naif(donjon, aventurier, dragons, hasard):
    """
    Joue sans réfléchir aux autres dragons : ouvre un plus court chemin vers le plus
    faible, puis avance. Renvoie 1 s'il gagne, -1 s'il meurt, 0 s'il est bloqué.
    """
    donjon, aventurier, dragons = deepcopy((donjon, aventurier, dragons))
    while fin_partie(aventurier, dragons) == 0:
        faible = min(d["niveau"] for d in dragons)
        cible = hasard.choice([d["position"] for d in dragons if d["niveau"] == faible])
        autres = {d["position"] for d in dragons} - {cible}
        chemin = next(_chemins(donjon, aventurier["position"], cible, autres), None)
        if chemin is None:
            return 0
        for k, (i, j) in enumerate(chemin):
            permises = _ouvrables(donjon[i][j], chemin[max(k - 1, 0):k] + chemin[k + 1:k + 2], (i, j))
            if donjon[i][j] not in permises:
                donjon[i][j] = hasard.choice(permises)
        aventurier["position"] = intention(donjon, aventurier["position"], dragons)[0][-1]
        rencontre(aventurier, dragons)
    return fin_partie(aventurier, dragons)


def reussite_naive(donjon, aventurier, dragons, essais=200):
    """Pourcentage de victoires du joueur naïf."""
    hasard = random.Random(0)
    return 100 * sum(joueur_naif(donjon, aventurier, dragons, hasard) == 1 for _ in range(essais)) / essais
