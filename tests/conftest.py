"""Harnais commun : un faux écran fltk, sans fenêtre, avec une horloge simulée.

Les événements ont la forme des vrais, (type, objet). `evenements` : actions faites
quand le jeu attend. `programmes` : actions faites à un instant donné (en ms), que le
jeu soit en train d'attendre, d'animer ou non.
"""
import sys
from collections import deque
from copy import deepcopy
from types import SimpleNamespace

import pytest

sys.dont_write_bytecode = True  # aucun test n'écrit dans src/

import affichage

QUITTE = ("Quitte", None)  # croix de la fenêtre


class Fin(Exception):
    """Remplace exit()."""


def au(x, y):
    """Clic sur le pixel d'art (x, y)."""
    return ("ClicGauche", SimpleNamespace(x=int(x) * affichage.echelle + 1, y=int(y) * affichage.echelle + 1))


def frappe(keysym):
    return ("Touche", SimpleNamespace(keysym=keysym, char=""))


ESPACE, ECHAP, R = frappe("space"), frappe("Escape"), frappe("r")
RETOUR = au(32, 14)       # sur les écrans hors partie
MENU = au(48, 202)        # pendant une partie
AVANCER = au(48, 158)
REJOUER = au(48, 180)


def salle(lig, col):
    """Clic au centre de la salle (lig, col) du plateau affiché."""
    def viser(ecran):
        donjon = ecran.etats[-1][0]
        x = max(98, (424 - 35 * len(donjon[0])) // 2)
        y = (220 - 35 * len(donjon)) // 2
        return au(x + 35 * col + 17, y + 35 * lig + 17)
    return viser


def clic(etiquette):
    """Clic sur le libellé, cherché à l'écran au moment où le jeu attend l'événement."""
    def viser(ecran):
        trouves = [(x, y) for x, y, t in ecran.textes if t == etiquette]
        assert trouves, f"bouton « {etiquette} » absent ; à l'écran : {ecran.chaines}"
        return au(*trouves[-1])
    return viser


class Ecran:
    def __init__(self):
        self.textes, self.formes = [], []
        self.vues = []          # textes à l'écran à chaque attente d'événement
        self.etats = []         # copie de chaque dessin du donjon
        self.evenements = deque()
        self.programmes = []
        self.chemins = []  # chemin prévu à chaque dessin du donjon
        self.maintiens = []     # (début, fin) : Espace physiquement enfoncé
        self.en_pause = False   # pendant un déplacement
        self.repos = False      # la file a été vue vide depuis la dernière action
        self.ms = 0
        self.fermetures = 0

    @property
    def chaines(self):
        return [t for _, _, t in self.textes]

    def programmer(self, ms, ev):
        self.programmes.append((ms, ev))
        self.programmes.sort(key=lambda p: p[0])  # tri stable

    def maintenir_espace(self, debut, fin, delai=500):
        """Espace enfoncé de debut à fin : un appui, puis des répétitions après `delai` ms."""
        self.maintiens.append((debut, fin))
        for t in (debut, *range(debut + delai, fin, 33)):
            self.programmer(t, ESPACE)

    def touche_pressee(self, nom):
        return nom == "space" and any(d <= self.ms < f for d, f in self.maintiens)

    def monotonic(self):
        return self.ms / 1000

    def mise_a_jour(self):
        self.ms += 10
        assert self.ms < 600_000, "boucle sans fin"

    def donne_ev(self):
        """File du jeu : d'abord ce qui est programmé, puis une action par passage au repos."""
        if self.programmes:
            if self.programmes[0][0] > self.ms:
                return None
            if not self.en_pause:
                self.vues.append(self.chaines)
            return self.resoudre(self.programmes.pop(0)[1])
        if self.en_pause or not self.repos:
            self.repos = True
            return None
        self.repos = False
        return self.attend_ev()

    def attend_ev(self):
        self.vues.append(self.chaines)
        if self.programmes:
            instant, ev = self.programmes.pop(0)
            self.ms = max(self.ms, instant)
        else:
            assert self.evenements, f"le jeu attend encore un événement : {self.chaines}"
            ev = self.resoudre(self.evenements.popleft())
            self.ms += 400  # le joueur agit moins vite qu'un double-clic
        return self.resoudre(ev)

    def resoudre(self, ev):
        return ev(self) if callable(ev) else ev


@pytest.fixture
def ecran(monkeypatch):
    e = Ecran()

    def noter_textes(nom, dy):
        """Note chaque texte écrit par la fonction nom, avec un point où cliquer dessus."""
        vraie = getattr(affichage, nom)

        def espion(chaine, x, y, *a, **k):
            e.textes.append((x + 1, y + dy, chaine))
            vraie(chaine, x, y, *a, **k)
        monkeypatch.setattr(affichage, nom, espion)

    noter_textes("ecrire", 7)
    noter_textes("ecrire_titre", 12)
    monkeypatch.setattr(affichage, "echelle", 3)
    monkeypatch.setattr(affichage, "fin_double_clic", 0.0)
    monkeypatch.setattr(affichage, "dernier_regard", 0.0)
    monkeypatch.setattr(affichage, "regards", {"gauche": (0, 0), "droite": (0, 0)})

    def efface_tout():
        e.textes.clear()
        e.formes.clear()

    def forme(nom):
        return lambda *a, **k: e.formes.append((nom, a, k))

    def fermer():
        e.fermetures += 1

    def sortie(*a):
        raise Fin

    doublures = {
        **{nom: forme(nom) for nom in ("rectangle", "image", "efface")},
        "efface_tout": efface_tout, "ferme_fenetre": fermer,
        "attend_ev": e.attend_ev, "touche_pressee": e.touche_pressee, "donne_ev": e.donne_ev, "mise_a_jour": e.mise_a_jour,
    }
    for nom, doublure in doublures.items():
        monkeypatch.setattr(affichage, nom, doublure)
    monkeypatch.setattr(affichage, "time", SimpleNamespace(monotonic=e.monotonic))
    monkeypatch.setattr(affichage, "exit", sortie, raising=False)

    vraie_pause = affichage.pause

    def pause(duree, animer=None):
        e.en_pause = True
        vraie_pause(duree, animer)
        e.en_pause = False

    monkeypatch.setattr(affichage, "pause", pause)
    original = affichage.dessiner_donjon

    def espion(donjon, aventurier, dragons, fichier, chemin=None):
        e.etats.append(deepcopy((donjon, aventurier, dragons)))
        e.chemins.append(chemin and list(chemin))
        original(donjon, aventurier, dragons, fichier, chemin)

    monkeypatch.setattr(affichage, "dessiner_donjon", espion)
    return e


@pytest.fixture
def niveau(monkeypatch, tmp_path):
    """Écrit un niveau dans tmp_path, qui remplace le dossier des niveaux."""
    monkeypatch.setattr(affichage, "NIVEAUX", tmp_path)

    def ecrire(texte, nom="test.txt"):
        (tmp_path / nom).write_text(texte, encoding="utf-8")
        return nom

    return ecrire
