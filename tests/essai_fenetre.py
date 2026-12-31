"""Essai réel : le vrai jeu, le vrai fltk, de vrais événements Tk.

    python tests/essai_fenetre.py        (Linux sans écran : xvfb-run -a ...)

Code 0 si tout va bien, 1 avec un message sinon. Non collecté par pytest.
"""
import os
import sys
import threading
import traceback
from copy import deepcopy
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import affichage as jeu  # noqa: E402
import fltk  # noqa: E402
from solveur import resoudre  # noqa: E402

DUREE_MAX = 60  # secondes
etape, fini = "démarrage", False
etats, rencontres, relachements = [], [], []
textes = set()  # à l'écran


def echec(message):
    print(f"ECHEC ({etape}) : {message}", file=sys.stderr, flush=True)
    os._exit(1)  # sort même d'une boucle bloquée ou d'un callback Tk


def espionner(nom, noter):
    vraie = getattr(jeu, nom)

    def espion(*args, **options):
        resultat = vraie(*args, **options)
        noter(args, resultat)
        return resultat
    setattr(jeu, nom, espion)


def ecran(texte):
    return lambda: texte in textes


def apres(ms):
    fin = jeu.time.monotonic() + ms / 1000
    return lambda: jeu.time.monotonic() >= fin


def clic(x1, y1, x2, y2):
    """Clic au centre de la zone, en pixels d'art."""
    canvas.event_generate("<Button-1>", x=(x1 + x2) * jeu.echelle // 2, y=(y1 + y2) * jeu.echelle // 2)


def case(lig, col):
    donjon = etats[-1][0]
    clic(*jeu.coin_case(donjon, (lig, col)), *jeu.coin_case(donjon, (lig + 1, col + 1)))


def touche(nom, sens="KeyPress"):
    canvas.focus_force()
    canvas.event_generate(f"<{sens}>", keysym=nom)


def scenario():
    """Chaque yield est une condition à attendre."""
    global etape, fini
    etape = "menu"
    yield ecran("Jouer")
    yield apres(400)  # au-delà du délai de double-clic
    clic(*jeu.BOUTON_JOUER)
    etape = "choix du niveau"
    yield ecran("Choisir un niveau")
    yield apres(400)
    clic(*jeu.BOUTONS_NIVEAUX[1])
    etape = "choix du personnage"
    yield ecran("Choisir un héros")
    yield apres(400)
    clic(27, 128, 84, 204)  # le chevalier
    etape = "partie"
    yield ecran("Avancer")
    yield apres(400)

    initial = etats[-1]
    donjon, (aventurier, dragons) = jeu.charger(jeu.NIVEAUX / "map2.txt")
    solution = resoudre(donjon, aventurier, dragons)
    if not solution:
        echec("le solveur ne trouve pas de solution à map2.txt")
    for tour, (clics, _chemin) in enumerate(solution, 1):
        etape = f"tour {tour}, pivots"
        deja = len(relachements)
        yield lambda: len(relachements) > deja  # le jeu a vu Espace relâché
        dessins = len(etats) + len(clics)
        for position in clics:
            case(*position)
        yield lambda: len(etats) >= dessins
        etape = f"tour {tour}, Espace maintenu"
        touche("space")
        while len(rencontres) < tour:  # répétitions pendant le déplacement
            touche("space")
            yield apres(30)
        dessins = len(etats)
        for _ in range(20):  # et après : aucun nouveau tour
            touche("space")
            yield apres(30)
            if len(etats) != dessins or len(rencontres) != tour:
                echec("Espace maintenu a lancé un autre tour")
        touche("space", "KeyRelease")

    etape = "victoire"
    yield ecran("Victoire")
    etape = "R"
    touche("r")
    yield lambda: etats[-1] == initial and "Victoire" not in textes

    etape = "pivot"
    case(0, 0)
    yield lambda: etats[-1] != initial
    pivote = etats[-1]
    etape = "Échap puis « Continuer »"
    dessins = len(etats)
    touche("Escape")
    yield ecran("Quitter la partie ?")
    yield apres(400)
    clic(*jeu.BOUTON_CONTINUER)
    yield lambda: len(etats) > dessins
    if etats[-1] != pivote:
        echec("« Continuer » n'a pas gardé la partie")
    etape = "Échap puis « Quitter »"
    touche("Escape")
    yield ecran("Quitter la partie ?")
    yield apres(400)
    clic(*jeu.BOUTON_ABANDONNER)
    yield ecran("The Wall is You")

    etape, fini = "fermeture par la croix", True
    canvas.tk.eval(fenetre.root.protocol("WM_DELETE_WINDOW"))


def avancer():
    global condition
    if condition():
        condition = next(etapes, None)
    if condition is not None:
        fenetre.root.after(10, avancer)


if __name__ == "__main__":
    garde = threading.Timer(DUREE_MAX, lambda: echec(f"durée maximale de {DUREE_MAX} s dépassée"))
    garde.daemon = True
    garde.start()
    espionner("dessiner_donjon", lambda args, _: etats.append(deepcopy(args[:3])))
    espionner("rencontre", lambda args, _: rencontres.append(1))
    espionner("touche_pressee", lambda args, enfoncee: enfoncee or relachements.append(1))

    espionner("efface_tout", lambda args, _: textes.clear())
    for nom in ("ecrire", "ecrire_titre"):
        espionner(nom, lambda args, _: textes.add(args[0]))

    jeu.ouvrir_fenetre()
    fenetre = fltk.__dict__["__canevas"]
    canvas = fenetre.canvas
    fenetre.root.report_callback_exception = lambda *e: echec("".join(traceback.format_exception(*e)))
    etapes = scenario()
    condition = next(etapes)
    fenetre.root.after(10, avancer)
    try:
        jeu.boucle_menu()
    except SystemExit:
        if not fini or fltk.__dict__["__canevas"] is not None:
            echec("le jeu s'est fermé avant la fin du scénario")
    except BaseException:
        echec(traceback.format_exc())
    else:
        echec("la boucle du menu s'est terminée sans quitter")
    print("Essai réel réussi.")
