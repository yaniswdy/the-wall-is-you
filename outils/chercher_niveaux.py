"""
Cherche des grilles qui respectent l'idée pédagogique d'un niveau.

    python outils/chercher_niveaux.py numéro [secondes] [graine]

Le script propose des candidats, du plus simple au plus exigeant selon les mesures
de tests/analyse.py. Le choix final, les retouches et l'essai se font à la main.
"""
import random
import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RACINE / "src"), str(RACINE / "tests")]
from analyse import (analyser, appats, detours_forces, impasses_prouvees,  # noqa: E402
                     reussite_naive, solution_principale)
from decharger_fichier_jeu import SALLES, creer_plateau  # noqa: E402
from moteur import intention  # noqa: E402

SYMBOLES = {salle: symbole for symbole, salle in SALLES.items()}
# Familles de salles : couloir, coude, trois issues, cul-de-sac, carrefour
FAMILLES = {"I": "═║", "L": "╔╗╚╝", "T": "╠╣╦╩", "E": "╨╡╥╞", "X": "╬"}


def mesurer(donjon, aventurier, dragons):
    """Mesures d'une énigme, ou None si elle n'a pas de solution connue."""
    analyse = analyser(donjon, aventurier, dragons)
    depart = (aventurier["position"], frozenset(d["position"] for d in dragons))
    if depart not in analyse["gagnantes"]:
        return None
    tours = solution_principale(analyse, aventurier, dragons)
    return {
        "tours": tours, "impasses": analyse["impasses"],
        "detours": [c["detour"] for _, _, c in tours], "rangs": [c["rang"] for _, _, c in tours],
        "carrefours": sum(any(all(donjon[i][j]) for i, j in c["chemin"][1:-1]) for _, _, c in tours),
        "analyse": analyse,
    }


# numéro : (lignes, colonnes, niveaux des dragons, fréquence des familles, part des
# personnages dans un cul-de-sac, condition)
IDEES = {
    2: (3, 3, (1, 2), "IIILLLLTT", 0, lambda m, naif, a: max(m["rangs"]) == 0 and naif() >= 50),
    3: (3, 4, (1, 2), "IILLLTTTT", 0, lambda m, naif, a: max(m["rangs"]) == 0 and 5 <= naif() <= 35),
    # un carrefour ne se ferme jamais : il faut isoler les salles voisines
    4: (4, 4, (1, 2, 3), "IILLLTTXX", 0, lambda m, naif, a: m["carrefours"] >= 2 and naif() <= 30 and not a()),
    # appât : un dragon fort derrière un faible
    5: (4, 5, (1, 2, 3), "IILLLTTXX", 0, lambda m, naif, a: naif() <= 30 and a()),
    6: (5, 5, (1, 2, 3, 4), "IIIILLLLLTTEX", 0,
        lambda m, naif, a: sum(d >= 2 for d in m["detours"]) >= 2 and naif() <= 10),
    # ordre irréversible : un cul-de-sac ne se traverse pas
    7: (4, 5, (1, 1, 3, 4), "IIIILLLLTTE", .3, lambda m, naif, a: m["impasses"] and naif() <= 10),
    8: (5, 6, (1, 2, 2, 4, 5), "IIIILLLLLTTEX", .5,
        lambda m, naif, a: m["impasses"] and naif() <= 5),
}


def candidat(numero, hasard):
    """Tire une grille au hasard ; la renvoie avec ses mesures si elle convient, sinon None."""
    lignes, colonnes, niveaux, frequences, isoles, condition = IDEES[numero]
    grille = ["".join(hasard.choice(FAMILLES[hasard.choice(frequences)]) for _ in range(colonnes))
              for _ in range(lignes)]
    cases = hasard.sample([(i, j) for i in range(lignes) for j in range(colonnes)], len(niveaux) + 1)
    if any(abs(a[0] - b[0]) + abs(a[1] - b[1]) < 2 for k, a in enumerate(cases) for b in cases[:k]):
        return None  # personnages collés
    for i, j in cases:
        if hasard.random() < isoles:
            grille[i] = grille[i][:j] + hasard.choice(FAMILLES["E"]) + grille[i][j + 1:]
    donjon = creer_plateau(grille, range(1, lignes + 1))
    aventurier = {"position": cases[0], "niveau": 1}
    dragons = [{"position": p, "niveau": n} for p, n in zip(cases[1:], niveaux)]
    mesures = mesurer(donjon, aventurier, dragons)
    if mesures is None:
        return None
    if not condition(mesures, lambda: reussite_naive(donjon, aventurier, dragons, 60),
                     lambda: appats(donjon, dragons, mesures["tours"])):
        return None
    return grille, donjon, aventurier, dragons, mesures


def decrire(numero, grille, donjon, aventurier, dragons, mesures):
    """Texte du niveau, prêt à copier dans src/niveaux/, précédé de ses mesures."""
    prevu = intention(donjon, aventurier["position"], dragons)
    lignes = [f"# niveau {numero} : naïf {reussite_naive(donjon, aventurier, dragons):.0f} %, "
              f"détours forcés {detours_forces(donjon, dragons, mesures['tours'])}, "
              f"impasses {len(impasses_prouvees(donjon, dragons, mesures['analyse']))}, "
              f"appâts {appats(donjon, dragons, mesures['tours'])}, carrefours {mesures['carrefours']}, "
              f"au départ {'aucun chemin' if prevu is None else f'vise un niveau {prevu[1]}'}", *grille,
              "A {} {}".format(*aventurier["position"]),
              *("D {} {} {}".format(*d["position"], d["niveau"]) for d in dragons)]
    return "\n".join(lignes)


def interet(donjon, aventurier, dragons):
    """Note d'une énigme : mécaniques prouvées indispensables. 0 si elle est trop facile."""
    mesures = mesurer(donjon, aventurier, dragons)
    if mesures is None or reussite_naive(donjon, aventurier, dragons, 40) > 5:
        return 0
    return (1 + 2 * min(len(impasses_prouvees(donjon, dragons, mesures["analyse"])), 1)
            + 2 * min(len(detours_forces(donjon, dragons, mesures["tours"])), 2)
            + 2 * min(len(appats(donjon, dragons, mesures["tours"])), 1)
            + sum(min(d, 4) for d in mesures["detours"]) / 20)


def ameliorer(grille, aventurier, dragons, hasard, duree):
    """Retouche une salle ou déplace un personnage tant que l'énigme devient plus riche."""
    def lire(grille):
        return creer_plateau(grille, range(1, len(grille) + 1))

    note, fin = interet(lire(grille), aventurier, dragons), time.monotonic() + duree
    while time.monotonic() < fin:
        essai, heros, betes = list(grille), dict(aventurier), [dict(d) for d in dragons]
        i, j = hasard.randrange(len(grille)), hasard.randrange(len(grille[0]))
        if hasard.random() < .75:
            symbole = hasard.choice(FAMILLES[hasard.choice("IILLLTEX")])
            essai[i] = essai[i][:j] + symbole + essai[i][j + 1:]
        else:
            hasard.choice([heros, *betes])["position"] = (i, j)
        cases = [p["position"] for p in (heros, *betes)]
        if any(abs(a[0] - b[0]) + abs(a[1] - b[1]) < 2 for k, a in enumerate(cases) for b in cases[:k]):
            continue
        nouvelle = interet(lire(essai), heros, betes)
        if nouvelle >= note:
            grille, aventurier, dragons, note = essai, heros, betes, nouvelle
    return grille, lire(grille), aventurier, dragons


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    numero = int(sys.argv[1])
    duree = float(sys.argv[2]) if len(sys.argv) > 2 else 60
    hasard = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 0)
    fin = time.monotonic() + duree
    while time.monotonic() < fin:
        trouve = candidat(numero, hasard)
        if trouve and numero >= 6:
            grille, _, aventurier, dragons, _ = trouve
            trouve = ameliorer(grille, aventurier, dragons, hasard, 60)
            trouve = (*trouve, mesurer(*trouve[1:]))
        if trouve:
            print(decrire(numero, *trouve), end="\n\n", flush=True)
