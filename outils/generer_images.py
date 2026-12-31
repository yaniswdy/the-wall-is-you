"""
Génère toutes les images du jeu dans src/images/, à partir de dessins.py.

    python outils/generer_images.py

Une image = des pixels d'art à l'échelle 1, en couleurs indexées : le jeu les
agrandit d'un facteur entier, et Pillow n'adoucit pas les images indexées.
"""
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from dessins import (ACCENTS, ACCENTUEES, CHIFFRES, EPEES, GOTHIQUE, LETTRES,
                     SPRITES)

LARGEUR, HAUTEUR, CASE = 424, 220, 35

ENCRE, NUIT, ARDOISE, PIERRE, CLAIR, OS = "#17131f", "#2b2438", "#463f57", "#6d6a80", "#a5a3a8", "#ece3c8"
SANG, SANG_FONCE, BRAISE, MOUSSE, MOUSSE_FONCEE = "#b23a42", "#6b2035", "#e07a3f", "#83a352", "#3f5c43"
TERRE, TERRE_FONCEE, PEAU, SABLE, SABLE_FONCE = "#8a5a3c", "#54352f", "#dba477", "#b99a72", "#9a7c5c"

# Couleur de chaque caractère des dessins
TEINTES = {
    "k": ENCRE, "s": CLAIR, "S": PIERRE, "w": OS, "r": SANG, "R": SANG_FONCE, "f": PEAU, "F": TERRE,
    "b": TERRE, "B": TERRE_FONCEE, "p": PIERRE, "P": ARDOISE, "c": BRAISE, "C": SANG, "g": MOUSSE,
    "G": MOUSSE_FONCEE, "D": NUIT, "o": BRAISE, "O": TERRE, "n": ARDOISE, "N": NUIT, "y": OS,
    "m": SANG, "M": SANG_FONCE,
}

# Titres écrits à la plume : texte -> (taille, couleur)
TITRES = {
    "The Wall is You": (6.6, OS),
    "Jouer": (2.9, BRAISE), "Règles": (2.9, OS), "Quitter": (2.9, OS),
    "Choisir un niveau": (4, OS), "Choisir un héros": (4, OS), "Règles du jeu": (3.4, OS),
    "Niveau illisible": (4, OS), "Quitter la partie ?": (3, OS), "Rejouer le niveau ?": (3, OS),
    "Victoire": (5, OS), "Défaite": (5, SANG),
    **{chiffre: (2.9, OS) for chiffre in ("I", "II", "III", "IV", "V", "VI", "VII", "VIII")},
}


def nom_titre(texte):
    """Nom de fichier d'un titre (même règle dans src/affichage.py)."""
    return "titres/" + "".join(c if c.isascii() and c.isalnum() else "_" for c in texte) + ".png"


def vide(largeur, hauteur, couleur=None):
    return Image.new("RGBA", (largeur, hauteur), couleur or (0, 0, 0, 0))


def enregistrer(dossier, nom, im):
    """Enregistre en couleurs indexées, l'indice 0 étant réservé à la transparence."""
    couleurs = [c for _, c in im.getcolors(256) if c[3]]
    indices = {c: i for i, c in enumerate(couleurs, 1)}
    octets = im.tobytes()
    indexee = Image.frombytes("P", im.size, bytes(
        indices.get(tuple(octets[i:i + 4]), 0) for i in range(0, len(octets), 4)))
    indexee.putpalette([0, 0, 0] + [v for c in couleurs for v in c[:3]])
    chemin = dossier / nom
    chemin.parent.mkdir(parents=True, exist_ok=True)
    indexee.save(chemin, transparency=0, optimize=True)


# --- Personnages, chiffres et lettres -------------------------------------------

def sprite(dessin):
    """Un dessin, entouré d'un contour d'un pixel."""
    rangs = dessin.strip("\n").split("\n")
    im = vide(max(map(len, rangs)) + 2, len(rangs) + 2)
    pixels = {(x + 1, y + 1): c for y, r in enumerate(rangs) for x, c in enumerate(r) if c != "."}
    d = ImageDraw.Draw(im)
    for x, y in pixels:
        d.point([(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)], fill=ENCRE)
    for position, c in pixels.items():
        d.point(position, fill=TEINTES[c])
    return im


def pochoir(dessin, couleur, y0=0, hauteur=None):
    """Un dessin d'une seule couleur, rangs séparés par des « / »."""
    rangs = dessin.split("/")
    im = vide(max(map(len, rangs)), hauteur or len(rangs))
    d = ImageDraw.Draw(im)
    for y, rang in enumerate(rangs, y0):
        d.point([(x, y) for x, c in enumerate(rang) if c == "#"], fill=couleur)
    return im


def lettre(caractere, couleur):
    if caractere not in ACCENTUEES:
        y0, dessin = LETTRES[caractere]
        return pochoir(dessin, couleur, y0, 14)
    base, accent = ACCENTUEES[caractere]
    y0, dessin = LETTRES[base]
    if base == "i":  # l'accent remplace le point
        y0, dessin = 6, "/".join(dessin.split("/")[3:])
    im = pochoir(dessin, couleur, y0, 14)
    im.alpha_composite(pochoir(ACCENTS[accent], couleur), ((im.width - 3) // 2, 0 if base.isupper() else 3))
    return im


def plume(texte, corps, couleur):
    """Écrit à la plume large : un bec incliné glisse le long de chaque trajet."""
    angle, bec = math.radians(42), 1.08 if corps > 3.5 else .95
    nx, ny = math.cos(angle) * bec * corps / 2, -math.sin(angle) * bec * corps / 2
    masque = Image.new("L", (int(5 * corps * len(texte) + 9), int(10.5 * corps)))
    d = ImageDraw.Draw(masque)
    x0, y0 = corps * .6, corps * 1.2
    for c in texte:
        if c == " ":
            x0 += 1.7 * corps
            continue
        avance, trajets = GOTHIQUE[c]
        for trajet in trajets:
            points = [(x0 + x * corps, y0 + y * corps) for x, y in trajet]
            for (ax, ay), (bx, by) in zip(points, points[1:]):
                d.polygon([(ax - nx, ay - ny), (ax + nx, ay + ny), (bx + nx, by + ny), (bx - nx, by - ny)], fill=255)
        x0 += avance * corps * 1.03
    x1, y1, x2, y2 = masque.getbbox()
    masque = masque.crop((x1, 0, x2, y2))
    im = vide(masque.width + 1, masque.height + 2)
    im.paste(ENCRE, (1, 2), masque)  # ombre
    im.paste(couleur, (0, 0), masque)
    return im


def ecusson(chiffres, heros):
    """Fond d'un niveau : écu clair pour l'aventurier, bannière déchirée pour un dragon."""
    x = 7 * chiffres + 4
    im = vide(x + 1, 14)
    m = x // 2
    points = ([(0, 0), (x, 0), (x, 9), (x - 4, 13), (4, 13), (0, 9)] if heros else
              [(0, 0), (x, 0), (x, 13), (x - 3, 10), (m + 1, 13), (m, 13), (3, 10), (0, 13)])
    ImageDraw.Draw(im).polygon(points, fill=OS if heros else SANG, outline=ENCRE)
    return im


def point_chemin():
    im = vide(5, 5, ENCRE)
    ImageDraw.Draw(im).rectangle((1, 1, 3, 3), fill=OS)
    return im


# --- Le donjon --------------------------------------------------------------------

def paroi():
    """Le mur qui remplit la fenêtre."""
    rng = random.Random(4)
    im = vide(LARGEUR, HAUTEUR, ENCRE)
    d = ImageDraw.Draw(im)
    y = -4
    while y < HAUTEUR:
        h, x = rng.choice((13, 15, 17)), -rng.randrange(20)
        while x < LARGEUR:
            w = rng.randrange(19, 40)
            d.rectangle((x, y, x + w - 2, y + h - 2), fill=NUIT)
            d.point([(x, y), (x + w - 2, y), (x, y + h - 2), (x + w - 2, y + h - 2)], fill=ENCRE)
            hasard = rng.random()
            if hasard < .30:  # arête éclairée
                d.line((x + 2, y, x + rng.randrange(6, w - 3), y), fill=ARDOISE)
            if hasard < .07:  # fissure
                a, b = x + rng.randrange(6, w - 6), y + 3
                for _ in range(6):
                    d.point((a, b), fill=ENCRE)
                    a, b = a + rng.choice((-1, 0, 1)), b + 1
            if hasard > .95:  # mousse
                for _ in range(9):
                    d.point((x + 2 + rng.randrange(7), y + h - 3 - rng.randrange(3)), fill=MOUSSE_FONCEE)
            x += w
        y += h
    return im


def dallage(largeur, hauteur, graine, sol, joint, eclat):
    rng = random.Random(graine)
    im = vide(largeur, hauteur, sol)
    d = ImageDraw.Draw(im)
    y = -1
    while y < hauteur:
        h, x = rng.choice((8, 9, 11)), -rng.randrange(8)
        d.line((0, y + h, largeur, y + h), fill=joint)
        while x < largeur:
            w = rng.randrange(9, 15)
            d.line((x + w, y, x + w, y + h), fill=joint)
            if rng.random() < .25:
                d.line((x + w + 2, y + 1, x + w + 4, y + 1), fill=eclat)
            if rng.random() < .15:
                d.point([(x + 4, y + 4), (x + 5, y + 5), (x + 5, y + 6)], fill=joint)
            x += w
        y += h
    return im


def salle(cotes, eclairee, graine):
    """Une salle vue de dessus. cotes = (haut, droite, bas, gauche), True si ouvert."""
    haut, droite, bas, gauche = cotes
    if eclairee:
        sol, joint, eclat, dessus, arete, face = SABLE, SABLE_FONCE, PEAU, PIERRE, CLAIR, ARDOISE
    else:
        sol, joint, eclat, dessus, arete, face = NUIT, ENCRE, ARDOISE, ARDOISE, PIERRE, ARDOISE
    n, mur, a, b = CASE - 1, 5, 12, 22  # porte entre a et b, au centre du côté
    ouvert = Image.new("1", (CASE, CASE))
    m = ImageDraw.Draw(ouvert)
    m.rectangle((mur, mur, n - mur, n - mur), fill=1)
    for cote, zone in ((haut, (a, 0, b, mur)), (droite, (n - mur, a, n, b)),
                       (bas, (a, n - mur, b, n)), (gauche, (0, a, mur, b))):
        if cote:
            m.rectangle(zone, fill=1)
    im = vide(CASE, CASE, dessus)
    im.paste(dallage(CASE, CASE, graine * 7 + 3, sol, joint, eclat), (0, 0), ouvert)
    d = ImageDraw.Draw(im)

    def est_ouvert(x, y):
        return 0 <= x < CASE and 0 <= y < CASE and ouvert.getpixel((x, y))

    for x in range(CASE):
        for y in range(CASE):
            if est_ouvert(x, y):
                if y and not est_ouvert(x, y - 1):
                    d.point((x, y), fill=joint)  # ombre au pied du mur
                continue
            distance = next((k for k in range(1, 5) if est_ouvert(x, y + k)), None)
            if distance:  # face du mur, au-dessus du sol
                d.point((x, y), fill=ENCRE if distance == 1 or (x + 3) % 9 == 0 else face)
            if est_ouvert(x + 1, y) or est_ouvert(x - 1, y) or est_ouvert(x, y - 1):
                d.point((x, y), fill=arete)
    d.line((0, 0, n, 0), fill=ENCRE)  # limite entre deux salles
    d.line((0, 0, 0, n), fill=ENCRE)
    if haut:
        d.line((a, 0, b, 0), fill=sol)
    if gauche:
        d.line((0, a, 0, b), fill=sol)
    return im


def oeil(largeur, hauteur, dx=0.0, dy=0.0, ferme=False):
    """Un œil de pierre. dx, dy : décalage de l'iris en pixels."""
    im = vide(largeur + 12, hauteur + 16)
    d = ImageDraw.Draw(im)
    cx, cy = im.width / 2, im.height / 2 + 2
    ix, iy, rayon = cx + dx, cy + dy, hauteur * .46
    for y in range(im.height):
        for x in range(im.width):
            t, k = (x + .5 - cx) / (largeur / 2), (y + .5 - cy) / (hauteur / 2)
            lentille = max(0, 1 - t * t)
            haut, bas = -lentille ** .62, .82 * lentille ** .9
            couleur = None
            if abs(t) < 1 and haut < k < bas:
                if ferme:
                    pli = bas - k < 3 / (hauteur / 2)
                    couleur = ENCRE if pli else ARDOISE if (y - int(cy)) % 6 else NUIT
                else:
                    distance = math.hypot(x + .5 - ix, y + .5 - iy)
                    couleur = SANG_FONCE
                    if distance < rayon:
                        couleur = SANG if distance > rayon - 1.6 else BRAISE
                    if distance < rayon * .62 and (x + y) % 2 == 0 and x > ix:
                        couleur = SANG
                    ouverture = rayon * .24 * (1 - abs(y + .5 - iy) / (rayon * .95)) + .3
                    if abs(x + .5 - ix) < ouverture and distance < rayon * .95:
                        couleur = ENCRE
                    if k < haut + 3.2 / (hauteur / 2):
                        couleur = ENCRE
                    if 0 <= x - (ix - rayon * .55) < 2 and 0 <= y - (iy - rayon * .5) < 2:
                        couleur = OS
            else:  # paupière de pierre
                t = (x + .5 - cx) / (largeur / 2 + 6)
                bord = max(0, 1 - t * t)
                sommet = -bord ** .62 * (1 + 13 / hauteur)
                if abs(t) < 1 and sommet < k < .82 * bord ** .9 * (1 + 9 / hauteur):
                    couleur = PIERRE if k < 0 else ARDOISE
                    if k < sommet + 2.6 / (hauteur / 2):
                        couleur = CLAIR
                    if int(x + abs(k) * 3) % 13 == 0:
                        couleur = NUIT
            if couleur:
                d.point((x, y), fill=couleur)
    return im


def arche(largeur, hauteur, cintre, bord, fond):
    """Une ouverture voûtée entourée de pierres. fond : couleur ou image."""
    im = vide(largeur, hauteur)
    masques = []
    for marge in (0, bord):
        masque = Image.new("1", im.size)
        m = ImageDraw.Draw(masque)
        m.ellipse((marge, marge, largeur - 1 - marge, 2 * cintre - marge), fill=1)
        m.rectangle((marge, cintre, largeur - 1 - marge, hauteur), fill=1)
        masques.append(masque)
    pierres = vide(largeur, hauteur, ARDOISE)
    d = ImageDraw.Draw(pierres)
    centre = largeur // 2
    for k in range(-largeur // 2, largeur // 2, 11):
        d.line((centre + k + 5, 0, centre + int((k + 5) * .8), cintre), fill=ENCRE)
    for y in range(cintre, hauteur, 13):
        d.line((0, y, largeur, y), fill=ENCRE)
    d.arc((0, 0, largeur - 1, 2 * cintre), 180, 360, fill=PIERRE)
    d.line((0, cintre, 0, hauteur), fill=PIERRE)
    d.line((largeur - 1, cintre, largeur - 1, hauteur), fill=PIERRE)
    im.paste(pierres, (0, 0), masques[0])
    im.paste(fond, (0, 0) if isinstance(fond, Image.Image) else (0, 0, largeur, hauteur), masques[1])
    return im


def gueule():
    """La porte du menu : une arche armée de crocs."""
    im = arche(166, 108, 34, 8, ENCRE)
    d = ImageDraw.Draw(im)
    for k in range(-5, 6):
        x = 83 + k * 13
        y0 = 34 - int(26 * math.sqrt(1 - ((x - 83) / 75) ** 2))
        longueur = 17 - abs(k)
        for q in range(longueur):
            w = int((longueur - q) * .32)
            d.line((x - w, y0 + q, x + w, y0 + q), fill=CLAIR if q < 3 else OS)
            d.point((x + w, y0 + q), fill=PIERRE)
    return im


def porte():
    """Porte d'un niveau, herse levée."""
    im = arche(46, 66, 18, 5, ENCRE)
    d = ImageDraw.Draw(im)
    for x in range(11, 38, 6):
        y0 = 18 - int(13 * math.sqrt(1 - ((x - 23) / 18.5) ** 2))
        d.line((x, y0, x, y0 + 8), fill=PIERRE)
        d.point((x, y0 + 9), fill=CLAIR)
    return im


def generer(dossier):
    def garder(nom, im):
        enregistrer(dossier, nom, im)

    for nom, dessin in SPRITES.items():
        garder(f"dragons/{nom[-1]}.png" if nom.startswith("dragon") else f"personnages/{nom}.png", sprite(dessin))
    for i in range(1, 16):  # une salle a toujours au moins une issue
        code = f"{i:04b}"
        for graine in range(3):
            for etat in ("claire", "sombre"):
                garder(f"salles/{etat}_{code}_{graine}.png",
                       salle([c == "1" for c in code], etat == "claire", graine))
    # 11 regards horizontaux, 3 verticaux
    for taille, (l, h, pas) in {"grand": (60, 34, 2), "petit": (28, 18, 1)}.items():
        garder(f"yeux/{taille}_ferme.png", oeil(l, h, ferme=True))
        for dx in range(-5, 6):
            for dy in range(-1, 2):
                garder(f"yeux/{taille}_{dx}_{dy}.png", oeil(l, h, dx * pas, dy * pas * 1.5))
    garder("yeux/titre_gauche.png", oeil(100, 48, 10, 4))
    garder("yeux/titre_droite.png", oeil(100, 48, -10, 4))
    for chiffres in (1, 2, 3):
        garder(f"niveaux/heros_{chiffres}.png", ecusson(chiffres, True))
        garder(f"niveaux/dragon_{chiffres}.png", ecusson(chiffres, False))
    for chiffre, dessin in CHIFFRES.items():
        garder(f"niveaux/heros_chiffre_{chiffre}.png", pochoir(dessin, ENCRE))
        garder(f"niveaux/dragon_chiffre_{chiffre}.png", pochoir(dessin, OS))
    for caractere in [*LETTRES, *ACCENTUEES]:
        for nom, couleur in (("os", OS), ("clair", CLAIR), ("pierre", PIERRE)):
            garder(f"lettres/{nom}_{ord(caractere)}.png", lettre(caractere, couleur))
    for texte, (corps, couleur) in TITRES.items():
        garder(nom_titre(texte), plume(texte, corps, couleur))
    garder("epees.png", sprite(EPEES))
    garder("point.png", point_chemin())
    garder("paroi.png", paroi())
    garder("gueule.png", gueule())
    garder("porte.png", porte())
    garder("niche.png", arche(58, 60, 22, 5, dallage(58, 60, 5, SABLE, SABLE_FONCE, PEAU)))


if __name__ == "__main__":
    generer(Path(sys.argv[1]) if len(sys.argv) > 1 else
            Path(__file__).resolve().parent.parent / "src" / "images")
