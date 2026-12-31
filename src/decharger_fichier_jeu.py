# Côtés ouverts de chaque salle : (haut, droite, bas, gauche)
SALLES = {
    "═": (False, True, False, True),
    "║": (True, False, True, False),
    "╔": (False, True, True, False),
    "╗": (False, False, True, True),
    "╚": (True, True, False, False),
    "╝": (True, False, False, True),
    "╠": (True, True, True, False),
    "╣": (True, False, True, True),
    "╦": (False, True, True, True),
    "╩": (True, True, False, True),
    "╨": (True, False, False, False),
    "╡": (False, False, False, True),
    "╥": (False, False, True, False),
    "╞": (False, True, False, False),
    "╬": (True, True, True, True),
}


def creer_plateau(labyrinth, numeros):
    """
    Convertit les symboles en salles. numeros contient le numéro dans le
    fichier de chaque ligne de labyrinth, pour les messages d'erreur.
    """
    if not labyrinth:
        raise ValueError("la grille est vide")
    plateau = []
    for numero, ligne_de_signes in zip(numeros, labyrinth):
        ligne = []
        for elem in ligne_de_signes:
            if elem not in SALLES:
                raise ValueError(f"ligne {numero} : symbole inconnu {elem!r}")
            ligne.append(SALLES[elem])
        if len(ligne) != len(labyrinth[0]):
            raise ValueError(f"ligne {numero} : longueur {len(ligne)} au lieu de {len(labyrinth[0])}")
        plateau.append(ligne)
    return plateau
def creer_aventurier_dragons(pos_personnages, numeros, plateau):
    """Crée l'aventurier et les dragons, et vérifie leur place sur le plateau."""
    aventurier = {}
    lst_dragons = []
    for numero, ligne in zip(numeros, pos_personnages):
        attendu = "A ligne colonne" if ligne[0] == "A" else "D ligne colonne niveau"
        try:
            nombres = [int(champ) for champ in ligne[1:]]
        except ValueError:
            nombres = []
        if len(nombres) != len(attendu.split()) - 1:
            raise ValueError(f"ligne {numero} : « {attendu} » attendu, avec des nombres entiers")
        position = (nombres[0], nombres[1])
        if not (0 <= position[0] < len(plateau) and 0 <= position[1] < len(plateau[0])):
            raise ValueError(f"ligne {numero} : position hors de la grille")
        if ligne[0] == "A":
            if aventurier:
                raise ValueError(f"ligne {numero} : il ne faut qu'un seul aventurier")
            aventurier["position"] = position
            aventurier["niveau"] = 1
        else:
            if nombres[2] < 1:
                raise ValueError(f"ligne {numero} : le niveau d'un dragon est au moins 1")
            if any(dragon["position"] == position for dragon in lst_dragons):
                raise ValueError(f"ligne {numero} : il y a déjà un dragon sur cette case")
            lst_dragons.append({"position" : position, "niveau" : nombres[2]})
    if not aventurier:
        raise ValueError("il manque l'aventurier (A ligne colonne)")
    if not lst_dragons:
        raise ValueError("il faut au moins un dragon (D ligne colonne niveau)")
    if any(dragon["position"] == aventurier["position"] for dragon in lst_dragons):
        raise ValueError("un dragon est sur la case de l'aventurier")
    return aventurier, lst_dragons
def charger(fichier):
    """
    Lit un fichier de niveau.
    :return: (donjon, (aventurier, dragons))
    Lève ValueError si le contenu est invalide, OSError si le fichier est illisible.
    """
    grille_de_signes, numeros_grille = [], []
    pos_personnages, numeros_personnages = [], []
    # utf-8-sig : accepte la marque (BOM) que certains éditeurs ajoutent au début
    with open(fichier, "r",encoding="utf-8-sig") as f:
        for numero, ligne in enumerate(f, 1):
            ligne = ligne.strip()
            if not ligne:
                continue
            if ligne.split()[0] in ("A", "D"):
                pos_personnages.append(ligne.split())
                numeros_personnages.append(numero)
            else :
                grille_de_signes.append(ligne)
                numeros_grille.append(numero)
    plateau = creer_plateau(grille_de_signes, numeros_grille)
    return plateau, creer_aventurier_dragons(pos_personnages, numeros_personnages, plateau)
