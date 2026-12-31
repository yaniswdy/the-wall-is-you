import math
import sys
import time
import tkinter
from copy import deepcopy
from functools import lru_cache
from pathlib import Path

import fltk
from fltk import *
from moteur import connecte, fin_partie, intention, pivoter, rencontre
from decharger_fichier_jeu import charger

# Dossiers des ressources : les chemins ne dépendent pas du dossier
# depuis lequel le jeu est lancé.
DOSSIER = Path(__file__).resolve().parent
IMAGES = DOSSIER / "images"
NIVEAUX = DOSSIER / "niveaux"

# Toutes les positions sont en pixels d'art. La fenêtre les agrandit d'un facteur
# entier (echelle), pour que les dessins restent nets sur tous les écrans.
LARGEUR = 424
HAUTEUR = 220
echelle = 3
TAILLE_CASE = 35
# Plus grande grille qui tient dans la fenêtre
LIGNES_MAX = 6
COLONNES_MAX = 8
# Colonne de gauche, réservée aux commandes : le plateau n'y entre jamais
LARGEUR_COLONNE = 96

ENCRE = "#17131f"
ARDOISE = "#463f57"
PIERRE = "#6d6a80"

# Zones des boutons (x1, y1, x2, y2), utilisées pour le dessin et pour le clic
BOUTON_RETOUR = (6, 6, 58, 22)
BOUTON_JOUER = (147, 142, 276, 165)
BOUTON_REGLES = (147, 167, 276, 190)
BOUTON_QUITTER = (147, 192, 276, 215)
BOUTONS_NIVEAUX = [(7 + 52*i, 126, 52 + 52*i, 207) for i in range(8)]
CHIFFRES_ROMAINS = ("I", "II", "III", "IV", "V", "VI", "VII", "VIII")
# Pendant une partie
BOUTON_AVANCER = (4, 150, 92, 166)
BOUTON_REJOUER = (4, 172, 92, 188)
BOUTON_MENU = (4, 194, 92, 210)
# Confirmation
BOUTON_CONTINUER = (129, 116, 207, 132)
BOUTON_ABANDONNER = (217, 116, 295, 132)

# Un double-clic ne doit pas agir sur l'écran que son premier clic vient d'ouvrir
DELAI_DOUBLE_CLIC = 0.35
fin_double_clic = 0.0

# Regard de chaque œil : (dx, dy), de -5 à 5 et de -1 à 1, et date du dernier mouvement
regards = {"gauche": (0, 0), "droite": (0, 0)}
dernier_regard = 0.0

# Personnages jouables : (fichier image, nom affiché)
liste_perso = [
    ("chevalier.png", "Chevalier"),
    ("mage.png", "Mage"),
    ("archere.png", "Archère"),
    ("barbare.png", "Barbare"),
    ("voleur.png", "Voleur"),
]


#FENETRE
def choisir_echelle(largeur_ecran, hauteur_ecran, zoom):
    """
    Renvoie le plus grand agrandissement entier qui tient dans l'écran (en pixels),
    en gardant la place de la barre des tâches et du titre. zoom : 1.25 pour 125 %.
    """
    return max(1, min(largeur_ecran // LARGEUR, int(hauteur_ecran - 80*zoom) // HAUTEUR))


def ouvrir_fenetre():
    """Crée la fenêtre du jeu, à la taille de l'écran et centrée."""
    global echelle
    if sys.platform == "win32":
        # Sans cela, Windows étire l'image à 125 % et la rend floue
        import ctypes
        ctypes.windll.user32.SetProcessDPIAware()
    ecran = tkinter.Tk()
    ecran.withdraw()
    largeur, hauteur = ecran.winfo_screenwidth(), ecran.winfo_screenheight()
    zoom = ecran.winfo_fpixels("1i") / 96
    ecran.destroy()
    echelle = choisir_echelle(largeur, hauteur, zoom)
    cree_fenetre(LARGEUR * echelle, HAUTEUR * echelle)
    # fltk ne permet ni de nommer ni de placer la fenêtre
    racine = fltk.__dict__["__canevas"].root
    racine.title("The Wall is You")
    x = (largeur - LARGEUR*echelle) // 2
    y = int(hauteur - 80*zoom - HAUTEUR*echelle) // 2
    racine.geometry(f"+{x}+{max(0, y)}")


def quitter():
    """Ferme la fenêtre et arrête le programme."""
    ferme_fenetre()
    exit()


#EVENEMENTS
def dans(zone, x, y):
    """Renvoie True si le point (x, y) est dans la zone (x1, y1, x2, y2), bords compris."""
    x1, y1, x2, y2 = zone
    return x1 <= x <= x2 and y1 <= y <= y2


def position_clic(ev):
    """
    Renvoie la position (x, y) d'un clic gauche en pixels d'art. Renvoie None pour un
    autre événement, ou pour le second clic d'un double-clic qui a changé d'écran.
    """
    if type_ev(ev) != "ClicGauche" or time.monotonic() < fin_double_clic:
        return None
    return abscisse(ev) // echelle, ordonnee(ev) // echelle


def ignorer_double_clic():
    """À appeler quand un nouvel écran s'affiche."""
    global fin_double_clic
    fin_double_clic = time.monotonic() + DELAI_DOUBLE_CLIC


def attendre_clic(zones):
    """Attend un clic dans une des zones et renvoie son rang. La croix ferme le jeu."""
    while True:
        ev = attend_ev()
        if type_ev(ev) == "Quitte":
            quitter()
        point = position_clic(ev)
        for rang, zone in enumerate(zones):
            if point is not None and dans(zone, *point):
                return rang


def attendre_retour():
    """Attend un clic sur « Retour »."""
    attendre_clic([BOUTON_RETOUR])


def nom_touche(ev):
    """Renvoie le nom de la touche appuyée, ou None si ev n'est pas un appui."""
    # touche() de fltk plante sur les touches que Tkinter ne sait pas nommer
    return ev[1].keysym if type_ev(ev) == "Touche" else None


def pause(duree, animer=None):
    """
    Attend duree secondes en gardant la fenêtre active. Les clics et les
    touches reçus sont perdus, la croix ferme le jeu.
    animer : fonction appelée à chaque image.
    """
    fin = time.monotonic() + duree
    while time.monotonic() < fin:
        if animer is not None:
            animer()
        mise_a_jour()
        ev = donne_ev()
        while ev is not None:
            if type_ev(ev) == "Quitte":
                quitter()
            ev = donne_ev()


#OUTILS DE DESSIN
def chemin_image(nom):
    """Renvoie le chemin complet d'une image du dossier images/."""
    return str(IMAGES / nom)


@lru_cache(maxsize=None)
def taille_image(nom):
    """Renvoie (largeur, hauteur) d'une image PNG, lues dans son en-tête."""
    with open(chemin_image(nom), "rb") as f:
        debut = f.read(24)
    return int.from_bytes(debut[16:20], "big"), int.from_bytes(debut[20:24], "big")


def poser(nom, x, y, tag=""):
    """Pose une image, coin haut gauche en (x, y)."""
    largeur, hauteur = taille_image(nom)
    image(x * echelle, y * echelle, chemin_image(nom), largeur=largeur * echelle,
          hauteur=hauteur * echelle, ancrage="nw", tag=tag)


def pave(x1, y1, x2, y2, couleur):
    """Remplit les pixels d'art de (x1, y1) à (x2, y2), bords compris."""
    rectangle(x1 * echelle, y1 * echelle, (x2 + 1) * echelle, (y2 + 1) * echelle,
              remplissage=couleur, couleur=couleur, epaisseur=0)


def image_lettre(caractere, couleur):
    """Renvoie l'image d'une lettre (« ? » si la police ne l'a pas)."""
    nom = f"lettres/{couleur}_{ord(caractere)}.png"
    return nom if (IMAGES / nom).exists() else f"lettres/{couleur}_{ord('?')}.png"


def largeur_texte(chaine):
    return sum(4 if c == " " else taille_image(image_lettre(c, "os"))[0] + 1 for c in chaine) - 1


def ecrire(chaine, x, y, couleur="os", centre=False):
    """
    Écrit une ligne de texte dans la police du jeu, haute de 14 pixels.
    couleur : "os", "clair" ou "pierre". centre : x est le milieu du texte.
    """
    if centre:
        x -= largeur_texte(chaine) // 2
    for c in chaine:
        if c != " ":
            nom = image_lettre(c, couleur)
            poser(nom, x, y)
            x += taille_image(nom)[0]
        x += 4 if c == " " else 1


def ecrire_titre(titre, x, y):
    """Pose un titre dessiné à la plume, centré sur x (voir outils/generer_images.py)."""
    nom = "titres/" + "".join(c if c.isascii() and c.isalnum() else "_" for c in titre) + ".png"
    poser(nom, x - taille_image(nom)[0] // 2, y)


def dessiner_bouton(zone, texte_bouton, touche_bouton=None, actif=True):
    """Dessine une pierre du mur en relief, avec la touche équivalente à droite."""
    x1, y1, x2, y2 = zone
    pave(x1, y1, x2, y2, ENCRE)
    pave(x1, y1, x2 - 1, y2 - 1, ARDOISE)
    if actif:
        pave(x1, y1, x2 - 1, y1, PIERRE)
    y = y1 - 1
    if touche_bouton is None:
        ecrire(texte_bouton, (x1 + x2) // 2, y, centre=True)
    else:
        ecrire(texte_bouton, x1 + 4, y, "os" if actif else "pierre")
        ecrire(touche_bouton, x2 - 3 - largeur_texte(touche_bouton), y, "clair" if actif else "pierre")


def dessiner_mur(titre=None, retour=True, yeux=True):
    """Fond commun aux écrans hors partie : le mur, un titre, et les yeux du donjon."""
    efface_tout()
    poser("paroi.png", 0, 0)
    if yeux:
        poser("yeux/grand_2_1.png", 32, 60)
        poser("yeux/grand_-2_1.png", LARGEUR - 32 - 72, 60)
    if titre is not None:
        ecrire_titre(titre, LARGEUR // 2, 14)
    if retour:
        dessiner_bouton(BOUTON_RETOUR, "Retour")
    ignorer_double_clic()


#DESSINER LE JEU
def origine(donjon):
    """Renvoie le coin haut gauche (x, y) du plateau, centré à droite de la colonne."""
    x = (LARGEUR - len(donjon[0])*TAILLE_CASE) // 2
    return max(LARGEUR_COLONNE + 2, x), (HAUTEUR - len(donjon)*TAILLE_CASE) // 2


def coin_case(donjon, position):
    """Renvoie le coin haut gauche (x, y) de la case (ligne, colonne)."""
    lig, col = position
    x, y = origine(donjon)
    return x + col*TAILLE_CASE, y + lig*TAILLE_CASE


def case_cliquee(donjon, x, y):
    """Renvoie la case (ligne, colonne) sous le point (x, y), ou None hors du plateau."""
    x0, y0 = origine(donjon)
    lig, col = (y - y0) // TAILLE_CASE, (x - x0) // TAILLE_CASE
    if 0 <= lig < len(donjon) and 0 <= col < len(donjon[0]):
        return lig, col
    return None


def salles_accessibles(donjon, position):
    """Renvoie l'ensemble des salles que l'on peut atteindre depuis position."""
    vues, a_voir = {position}, [position]
    while a_voir:
        i, j = a_voir.pop()
        for voisin in ((i, j+1), (i, j-1), (i+1, j), (i-1, j)):
            if 0 <= voisin[0] < len(donjon) and 0 <= voisin[1] < len(donjon[0]) \
                    and voisin not in vues and connecte(donjon, (i, j), voisin):
                vues.add(voisin)
                a_voir.append(voisin)
    return vues


def dessiner_salle(donjon, position, eclairee):
    """Dessine une salle ; éclairée si l'aventurier peut l'atteindre."""
    lig, col = position
    code = "".join("1" if ouvert else "0" for ouvert in donjon[lig][col])
    etat = "claire" if eclairee else "sombre"
    poser(f"salles/{etat}_{code}_{(lig*5 + col*7) % 3}.png", *coin_case(donjon, position))


def dessiner_niveau(niveau, x, y, camp):
    """
    Dessine un niveau, coin haut droit en (x, y).
    camp : "heros" (écu clair) ou "dragon" (bannière rouge).
    """
    # shortcut: au plus 999 affiché, ajouter un fond plus large si un niveau va au-delà
    chiffres = str(min(niveau, 999))
    x -= taille_image(f"niveaux/{camp}_{len(chiffres)}.png")[0]
    poser(f"niveaux/{camp}_{len(chiffres)}.png", x, y)
    for i, chiffre in enumerate(chiffres):
        poser(f"niveaux/{camp}_chiffre_{chiffre}.png", x + 3 + 7*i, y + 2)


def dessiner_personnage(donjon, personnage, nom_image, camp):
    """
    Dessine un personnage debout dans sa salle, et son niveau dans le coin
    haut gauche, où il n'y a jamais de passage.
    """
    x, y = coin_case(donjon, personnage["position"])
    largeur, hauteur = taille_image(nom_image)
    poser(nom_image, x + (TAILLE_CASE - largeur)//2 + 1, y + 32 - hauteur)
    dessiner_niveau(personnage["niveau"], x + 12, y, camp)


def dessiner_intention(donjon, chemin):
    """Trace en pointillé le chemin que l'aventurier va suivre."""
    centres = [coin_case(donjon, position) for position in chemin]
    for (x1, y1), (x2, y2) in zip(centres, centres[1:]):
        for k in range(5):  # un point tous les 7 pixels
            poser("point.png", x1 + 15 + (x2 - x1)*k//5, y1 + 17 + (y2 - y1)*k//5)


def dessiner_prochain_combat(aventurier, dragons, chemin):
    """Rappelle dans la colonne qui va se battre : les deux niveaux, et des épées entre eux."""
    if not chemin:
        return
    niveau_dragon = next(d["niveau"] for d in dragons if d["position"] == chemin[-1])
    dessiner_niveau(aventurier["niveau"], 38, 104, "heros")
    poser("epees.png", 42, 104)
    largeur = 5 + 7*len(str(min(niveau_dragon, 999)))
    dessiner_niveau(niveau_dragon, 58 + largeur, 104, "dragon")


def places_yeux(donjon):
    """Renvoie {côté: (taille, x, y)} : le centre de chaque œil, dans les marges du plateau."""
    fin = origine(donjon)[0] + len(donjon[0])*TAILLE_CASE
    marge = LARGEUR - fin
    taille = "grand" if marge >= 76 else "petit"
    return {"gauche": (taille, LARGEUR_COLONNE // 2, 58),
            "droite": (taille, fin + marge // 2 if marge < 120 else LARGEUR - 60, 58)}


def dessiner_oeil(donjon, cote, regard):
    taille, x, y = places_yeux(donjon)[cote]
    nom = f"yeux/{taille}_{regard}.png"
    largeur, hauteur = taille_image(nom)
    efface("oeil_" + cote)
    poser(nom, x - largeur//2, y - hauteur//2, tag="oeil_" + cote)


def animer_yeux(donjon, aventurier):
    """Rapproche chaque regard de l'aventurier, d'un cran au plus toutes les 50 ms."""
    global dernier_regard
    if not aventurier or time.monotonic() - dernier_regard < 0.05:
        return
    dernier_regard = time.monotonic()
    x, y = coin_case(donjon, aventurier["position"])
    for cote, (_taille, x_oeil, y_oeil) in places_yeux(donjon).items():
        ecart_x, ecart_y = x + TAILLE_CASE//2 - x_oeil, y + TAILLE_CASE//2 - y_oeil
        distance = math.hypot(ecart_x, ecart_y)
        vise = round(5 * ecart_x / distance), round(ecart_y / distance)
        dx, dy = regards[cote]
        if (dx, dy) != vise:
            dx += (vise[0] > dx) - (vise[0] < dx)
            dy += (vise[1] > dy) - (vise[1] < dy)
            regards[cote] = dx, dy
            dessiner_oeil(donjon, cote, f"{dx}_{dy}")


def dessiner_donjon(donjon, aventurier, dragons, fichier_aventurier, chemin=None):
    efface_tout()
    poser("paroi.png", 0, 0)
    for cote, (dx, dy) in regards.items():
        dessiner_oeil(donjon, cote, f"{dx}_{dy}")
    dessiner_prochain_combat(aventurier, dragons, chemin)
    ecrire("Clic", 8, 131)
    ecrire("pivoter", 89 - largeur_texte("pivoter"), 131, "clair")
    dessiner_bouton(BOUTON_AVANCER, "Avancer", "Espace", actif=bool(chemin))
    dessiner_bouton(BOUTON_REJOUER, "Rejouer", "R")
    dessiner_bouton(BOUTON_MENU, "Menu", "Échap")

    x, y = origine(donjon)
    pave(x - 2, y - 2, x + len(donjon[0])*TAILLE_CASE + 1, y + len(donjon)*TAILLE_CASE + 1, ENCRE)
    accessibles = salles_accessibles(donjon, aventurier["position"]) if aventurier else set()
    for lig in range(len(donjon)):
        for col in range(len(donjon[0])):
            dessiner_salle(donjon, (lig, col), (lig, col) in accessibles)
    if chemin is not None:
        dessiner_intention(donjon, chemin)
    for dragon in dragons:
        # trois silhouettes, de plus en plus grandes
        dessiner_personnage(donjon, dragon, f"dragons/{min(dragon['niveau'], 3)}.png", "dragon")
    if aventurier:
        dessiner_personnage(donjon, aventurier, "personnages/" + fichier_aventurier, "heros")


def dessiner_bandeau(titre, y1, y2):
    """Dessine un bandeau sombre avec un titre, par-dessus le plateau."""
    pave(116, y1, 308, y2, ENCRE)
    pave(116, y1, 308, y1, PIERRE)
    pave(116, y2, 308, y2, PIERRE)
    ecrire_titre(titre, 212, y1 + 4)


#AFFICHAGE DE LA FIN DU JEU
def afficher_victoire(donjon):
    dessiner_bandeau("Victoire", 76, 144)
    ecrire("Tous les dragons sont vaincus.", 212, 124, "clair", centre=True)
    for cote in regards:  # le donjon peut enfin dormir
        dessiner_oeil(donjon, cote, "ferme")


def afficher_defaite():
    dessiner_bandeau("Défaite", 76, 144)
    ecrire("L'aventurier a péri.", 212, 124, "clair", centre=True)


def calculer_chemin(donjon, aventurier, dragons):
    """Renvoie le chemin prévu par l'aventurier, ou None s'il n'a aucun dragon accessible."""
    res = intention(donjon, aventurier["position"], dragons)
    if res is None:
        return None
    chemin, _niveau = res
    return chemin


def afficher_erreur(fichier_map, message):
    """Explique pourquoi un niveau ne peut pas être joué et attend un clic sur « Retour »."""
    dessiner_mur("Niveau illisible")
    ecrire(fichier_map, LARGEUR // 2, 130, centre=True)
    # coupe le message en lignes qui tiennent dans la fenêtre
    lignes = [""]
    for mot in message.split():
        if largeur_texte(lignes[-1] + " " + mot) > LARGEUR - 40:
            lignes.append("")
        lignes[-1] = (lignes[-1] + " " + mot).strip()
    for i, ligne_message in enumerate(lignes):
        ecrire(ligne_message, LARGEUR // 2, 150 + 15*i, "clair", centre=True)
    attendre_retour()


def demander_confirmation(question, action):
    """
    Demande au joueur s'il veut vraiment abandonner la partie en cours,
    par-dessus le plateau déjà dessiné.
    :param question: titre de la question
    :param action: texte du bouton qui abandonne la partie
    :return: True si le joueur confirme, False s'il choisit « Continuer »
    """
    dessiner_bandeau(question, 78, 140)
    dessiner_bouton(BOUTON_CONTINUER, "Continuer")
    dessiner_bouton(BOUTON_ABANDONNER, action)
    ignorer_double_clic()
    reponse = attendre_clic([BOUTON_CONTINUER, BOUTON_ABANDONNER])
    ignorer_double_clic()
    return reponse == 1


def tour_aventurier(donjon, aventurier, dragons, fichier_aventurier, chemin):
    """
    L'aventurier suit son chemin puis combat le dragon qui est au bout.
    Si la partie est finie, affiche le résultat.
    :return: True si la partie est finie, False sinon
    """
    for position in chemin:
        aventurier["position"] = position
        dessiner_donjon(donjon, aventurier, dragons, fichier_aventurier, chemin)
        pause(0.5, lambda: animer_yeux(donjon, aventurier))
    rencontre(aventurier, dragons)
    resultat = fin_partie(aventurier, dragons)
    if resultat == 0:
        return False
    dessiner_donjon(donjon, aventurier, dragons, fichier_aventurier)
    if resultat == 1:
        afficher_victoire(donjon)
    else:
        afficher_defaite()
    return True


def boucle_du_jeu(fichier_map, fichier_aventurier):
    """
    Boucle principale d'une partie : le joueur fait pivoter les salles avec
    la souris, puis fait avancer l'aventurier avec « Avancer » ou Espace.
    « Rejouer » ou R recommence le niveau. Retourne None quand le joueur revient
    au menu (« Menu » ou Échap) ou si le niveau est invalide.
    """
    try:
        etat_initial = charger(NIVEAUX / fichier_map)
        donjon = etat_initial[0]
        if len(donjon) > LIGNES_MAX or len(donjon[0]) > COLONNES_MAX:
            raise ValueError(f"grille trop grande : {LIGNES_MAX} lignes et {COLONNES_MAX} colonnes au maximum")
    except OSError:
        return afficher_erreur(fichier_map, "fichier absent ou illisible")
    except UnicodeDecodeError:
        return afficher_erreur(fichier_map, "le fichier n'est pas un texte encodé en UTF-8")
    except ValueError as erreur:
        return afficher_erreur(fichier_map, str(erreur))

    recommencer = True
    espace_relache = False
    ignorer_double_clic()
    while True:
        if recommencer:
            donjon, (aventurier, dragons) = deepcopy(etat_initial)
            chemin = calculer_chemin(donjon, aventurier, dragons)
            partie_finie = False
            partie_entamee = False  # vrai dès que le joueur a quelque chose à perdre
            recommencer = False
            dessiner_donjon(donjon, aventurier, dragons,fichier_aventurier, chemin)

        ev = donne_ev()
        if ev is None:
            # Maintenir Espace répète l'appui : il faut l'avoir relâché entre deux tours.
            # On le vérifie file vide, sinon une répétition en attente passerait pour un appui.
            if not touche_pressee("space"):
                espace_relache = True
            if not partie_finie:
                animer_yeux(donjon, aventurier)
            mise_a_jour()
            continue
        if type_ev(ev) == "Quitte":
            quitter()

        point = position_clic(ev)

        def demande(zone, *touches):
            """Vrai si l'événement est un clic dans la zone ou une de ces touches."""
            return nom_touche(ev) in touches or (point is not None and dans(zone, *point))

        #RETOUR AU MENU ET NOUVEL ESSAI
        if demande(BOUTON_MENU, "Escape"):
            if partie_finie or not partie_entamee or \
                    demander_confirmation("Quitter la partie ?", "Quitter"):
                return None
            dessiner_donjon(donjon, aventurier, dragons,fichier_aventurier, chemin)
        elif demande(BOUTON_REJOUER, "r", "R"):
            if partie_finie or not partie_entamee or \
                    demander_confirmation("Rejouer le niveau ?", "Rejouer"):
                recommencer = True
            else:
                dessiner_donjon(donjon, aventurier, dragons,fichier_aventurier, chemin)

        #GESTION DU TOUR DE L'AVENTURIER
        elif demande(BOUTON_AVANCER, "space"):
            tour_permis = espace_relache or point is not None
            if point is None:
                espace_relache = False
            if partie_finie or chemin is None or not tour_permis:
                continue
            partie_entamee = True
            partie_finie = tour_aventurier(donjon, aventurier, dragons, fichier_aventurier, chemin)
            if not partie_finie:
                chemin = calculer_chemin(donjon, aventurier, dragons)
                dessiner_donjon(donjon, aventurier, dragons,fichier_aventurier, chemin)

        #GESTION DU TOUR DU JOUEUR
        elif point is not None and not partie_finie:
            case = case_cliquee(donjon, *point)
            if case is not None:
                pivoter(donjon, case)
                partie_entamee = True
                chemin = calculer_chemin(donjon, aventurier, dragons)
                dessiner_donjon(donjon, aventurier, dragons,fichier_aventurier, chemin)


#DEUXIEME PARTIE : CREATION ET GESTION DU MENU
def afficher_menu():
    """Affiche le menu du jeu : le mur a des yeux, et sa gueule est la porte du donjon."""
    dessiner_mur(retour=False, yeux=False)
    ecrire_titre("The Wall is You", LARGEUR // 2, 2)
    poser("yeux/titre_gauche.png", 40, 68)
    poser("yeux/titre_droite.png", LARGEUR - 40 - 112, 68)
    poser("gueule.png", (LARGEUR - 166)//2, 110)
    pave(0, HAUTEUR - 4, LARGEUR, HAUTEUR, ARDOISE)
    pave(0, HAUTEUR - 4, LARGEUR, HAUTEUR - 4, PIERRE)
    poser("personnages/chevalier.png", 102, HAUTEUR - 3 - taille_image("personnages/chevalier.png")[1])
    for zone, titre in ((BOUTON_JOUER, "Jouer"), (BOUTON_REGLES, "Règles"), (BOUTON_QUITTER, "Quitter")):
        ecrire_titre(titre, LARGEUR // 2, zone[1] - 1)
    mise_a_jour()


def boucle_menu():
    while True:
        afficher_menu()
        choix = attendre_clic([BOUTON_JOUER, BOUTON_REGLES, BOUTON_QUITTER])
        if choix == 0:
            partie = afficher_page_choix_map()
            if partie is not None:
                boucle_du_jeu(*partie)
        elif choix == 1:
            afficher_regles_jeu()
        else:
            quitter()


def afficher_page_choix_map():
    """
    Affiche le choix du niveau puis celui du personnage.
    Retour : (fichier de la map, fichier du personnage),
             ou None si le joueur clique sur Retour.
    """
    while True:
        dessiner_mur("Choisir un niveau")
        for i, (x1, y1, x2, _y2) in enumerate(BOUTONS_NIVEAUX):
            poser("porte.png", x1, y1)
            ecrire_titre(CHIFFRES_ROMAINS[i], (x1 + x2)//2, y1 + 28)
            ecrire(str(i + 1), (x1 + x2)//2, y1 + 67, "clair", centre=True)
        mise_a_jour()
        choix = attendre_clic([BOUTON_RETOUR, *BOUTONS_NIVEAUX])
        if choix == 0:
            return None
        perso = afficher_page_choix_personnage(liste_perso)
        if perso is not None:
            return f"map{choix}.txt", perso


def afficher_regles_jeu():
    """
    Affiche les règles du jeu et attend un clic sur « Retour ».
    """
    dessiner_mur(yeux=False)
    ecrire_titre("Règles du jeu", LARGEUR // 2, 1)
    pave(8, 36, LARGEUR - 9, HAUTEUR - 5, ENCRE)
    regles = [
        ("Vous êtes le donjon. Cliquez sur une salle pour la faire",
         "pivoter d'un quart de tour."),
        ("Deux salles sont reliées si leurs passages se font face.",
         "Celles que l'aventurier peut atteindre sont éclairées."),
        ("Il vise le dragon de plus haut niveau à sa portée, et combat",
         "le premier qu'il croise. « Avancer » le met en route."),
        ("À niveau égal ou supérieur, il gagne le combat et un niveau.",
         "Sinon, il meurt et la partie est perdue."),
        ("Pour gagner, faites-lui vaincre tous les dragons,",
         "du plus faible au plus fort."),
    ]
    for i, lignes in enumerate(regles):
        for j, ligne_regle in enumerate(lignes):
            ecrire(ligne_regle, 92, 40 + 35*i + 14*j)
    # une image par règle, dans une colonne de 70 pixels
    poser("salles/claire_1100_0.png", 32, 38)
    poser("salles/claire_0101_0.png", 14, 74)
    poser("salles/claire_0101_1.png", 49, 74)
    poser("dragons/3.png", 34, 114)
    dessiner_niveau(2, 34, 152, "heros")
    poser("epees.png", 40, 152)
    dessiner_niveau(2, 70, 152, "dragon")
    for niveau, x in ((1, 12), (2, 27), (3, 50)):
        poser(f"dragons/{niveau}.png", x, 213 - taille_image(f"dragons/{niveau}.png")[1])
    mise_a_jour()
    attendre_retour()


def afficher_page_choix_personnage(personnages):
    """
    Affiche les personnages jouables et attend un clic.

    :param personnages: liste de tuples (fichier image, nom affiché)
    :return: le fichier image du personnage choisi, ou None si Retour
    """
    dessiner_mur("Choisir un héros")
    zones = []
    x_depart = (LARGEUR - 78*len(personnages) + 20) // 2
    for i, (fichier, nom) in enumerate(personnages):
        x, y = x_depart + 78*i, 128
        poser("niche.png", x, y)
        largeur, hauteur = taille_image("personnages/" + fichier)
        poser("personnages/" + fichier, x + (58 - largeur)//2, y + 57 - hauteur)
        ecrire(nom, x + 29, y + 62, centre=True)
        zones.append((x, y, x + 57, y + 76))
    mise_a_jour()
    choix = attendre_clic([BOUTON_RETOUR, *zones])
    return None if choix == 0 else personnages[choix - 1][0]
