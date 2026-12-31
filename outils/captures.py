"""
Refait les captures et le GIF du README, dans docs/captures/.

    python outils/captures.py

Le vrai code du jeu tourne avec une horloge simulée et dessine dans une image Pillow
au lieu d'une fenêtre : le résultat est le même sur toutes les machines.
"""
import sys
from pathlib import Path
from types import SimpleNamespace

from PIL import Image, ImageDraw

RACINE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RACINE / "src"), str(RACINE / "tests")]
import affichage as jeu  # noqa: E402
from solveur import resoudre  # noqa: E402

SORTIE = RACINE / "docs" / "captures"
ECHELLE = 2
PAS = 50  # millisecondes par image simulée
NIVEAU_GIF = 2  # un niveau d'apprentissage : le GIF ne dévoile pas les énigmes difficiles
CURSEUR = ["#", "##", "#o#", "#oo#", "#ooo#", "#oooo#", "#ooooo#", "#ooo###", "#o#oo#", "## #oo#", "#   ###"]


class Fini(Exception):
    """Fin du scénario."""


class Ecran:
    """Remplace les fonctions de fltk utilisées par affichage.py."""

    def __init__(self):
        self.objets = []       # (tag, dessin)
        self.ms = 0
        self.actions = []      # (délai avant l'action, événement) ; événement None : fin
        self.attendu = None    # instant de la prochaine action
        self.images = []       # [image, durée]
        self.souris = (300, 190)
        self.cache = {}
        for nom in ("image", "rectangle", "efface", "efface_tout", "mise_a_jour", "donne_ev", "attend_ev"):
            setattr(jeu, nom, getattr(self, nom))
        jeu.touche_pressee = lambda nom: False
        jeu.time = SimpleNamespace(monotonic=lambda: self.ms / 1000)
        jeu.echelle = 1

    def image(self, x, y, fichier, largeur, hauteur, ancrage, tag=""):
        if fichier not in self.cache:
            self.cache[fichier] = Image.open(fichier).convert("RGBA")
        self.objets.append((tag, lambda im: im.paste(self.cache[fichier], (int(x), int(y)), self.cache[fichier])))

    def rectangle(self, x1, y1, x2, y2, remplissage, couleur, epaisseur):
        zone = (x1, y1, x2 - 1, y2 - 1)
        self.objets.append(("", lambda im: ImageDraw.Draw(im).rectangle(zone, fill=remplissage)))

    def efface(self, tag):
        self.objets = [o for o in self.objets if o[0] != tag]

    def efface_tout(self):
        self.objets = []

    def rendre(self, curseur=False):
        im = Image.new("RGB", (jeu.LARGEUR, jeu.HAUTEUR))
        for _, dessiner in self.objets:
            dessiner(im)
        if curseur:
            for y, rang in enumerate(CURSEUR):
                for x, c in enumerate(rang):
                    if c != " " and self.souris[0] + x < im.width and self.souris[1] + y < im.height:
                        im.putpixel((self.souris[0] + x, self.souris[1] + y), (23, 19, 31) if c == "#" else (236, 227, 200))
        return im.resize((im.width * ECHELLE, im.height * ECHELLE), Image.Resampling.NEAREST)

    def mise_a_jour(self):
        self.ms += PAS
        if self.actions and self.attendu is not None:  # la souris glisse vers le prochain clic
            _, ev = self.actions[0]
            reste = (self.attendu - self.ms) / PAS
            if ev is not None and 0 <= reste < 8:
                self.souris = tuple(int(a + (b - a) / (reste + 1)) for a, b in zip(self.souris, (ev[1].x, ev[1].y)))
        im = self.rendre(curseur=True)
        if self.images and self.images[-1][0].tobytes() == im.tobytes():
            self.images[-1][1] += PAS
        else:
            self.images.append([im, PAS])

    def donne_ev(self):
        if jeu_en_pause:
            return None
        if self.attendu is None:
            self.attendu = self.ms + self.actions[0][0]
        if self.ms < self.attendu:
            return None
        _, ev = self.actions.pop(0)
        self.attendu = None
        if ev is None:
            raise Fini
        return ev

    def attend_ev(self):
        while (ev := self.donne_ev()) is None:
            self.mise_a_jour()
        return ev


jeu_en_pause = False
vraie_pause = jeu.pause


def pause(duree, animer=None):
    """Pendant un déplacement, le jeu jette les événements : le scénario attend."""
    global jeu_en_pause
    jeu_en_pause = True
    vraie_pause(duree, animer)
    jeu_en_pause = False


jeu.pause = pause


def clic(x, y):
    return "ClicGauche", SimpleNamespace(x=x, y=y)


def centre(zone):
    return clic((zone[0] + zone[2]) // 2, (zone[1] + zone[3]) // 2)


def capturer(nom, afficher, *args):
    """Enregistre un écran immobile."""
    ecran = Ecran()
    ecran.actions = [(0, None)]
    try:
        afficher(*args)
    except Fini:
        pass
    ecran.rendre().save(SORTIE / nom, optimize=True)


def capturer_partie(nom, numero, personnage):
    """Enregistre le début d'un niveau, une fois les yeux posés sur l'aventurier."""
    ecran = Ecran()
    ecran.actions = [(1500, None)]
    try:
        jeu.boucle_du_jeu(f"map{numero}.txt", personnage)
    except Fini:
        pass
    ecran.rendre().save(SORTIE / nom, optimize=True)


def filmer(nom, numero):
    """Enregistre une partie complète, du menu à la victoire."""
    donjon, (aventurier, dragons) = jeu.charger(jeu.NIVEAUX / f"map{numero}.txt")
    ecran = Ecran()
    ecran.actions = [(1500, centre(jeu.BOUTON_JOUER)), (900, centre(jeu.BOUTONS_NIVEAUX[numero - 1])),
                     (900, clic(56, 160))]  # le chevalier
    for clics, _chemin in resoudre(donjon, aventurier, dragons):
        for k, case in enumerate(clics):
            x, y = jeu.coin_case(donjon, case)
            ecran.actions.append((1400 if k == 0 else 700, clic(x + 17, y + 17)))
        ecran.actions.append((1100, centre(jeu.BOUTON_AVANCER)))
    ecran.actions.append((2500, None))
    try:
        jeu.boucle_menu()
    except Fini:
        pass
    # palette commune, prise sur le menu et sur le milieu de la partie
    couleurs = Image.new("RGB", (ecran.images[0][0].width, 220 * ECHELLE * 2))
    couleurs.paste(ecran.images[0][0], (0, 0))
    couleurs.paste(ecran.images[len(ecran.images) // 2][0], (0, 220 * ECHELLE))
    palette = couleurs.quantize(64, dither=Image.Dither.NONE)
    images = [im.quantize(palette=palette, dither=Image.Dither.NONE) for im, _ in ecran.images]
    images[0].save(SORTIE / nom, save_all=True, append_images=images[1:], loop=0, optimize=True,
                   duration=[duree for _, duree in ecran.images])


if __name__ == "__main__":
    SORTIE.mkdir(parents=True, exist_ok=True)
    capturer("menu.png", jeu.boucle_menu)
    capturer("niveaux.png", jeu.afficher_page_choix_map)
    capturer("personnages.png", jeu.afficher_page_choix_personnage, jeu.liste_perso)
    capturer("regles.png", jeu.afficher_regles_jeu)
    capturer_partie("partie.png", 8, "mage.png")
    filmer("partie.gif", NIVEAU_GIF)
