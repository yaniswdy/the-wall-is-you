#-chaques salle du donjon est represntee par un tuples de 4 booleens (haut, droite , bas, gauche)
                   # Ex --> salle = (true, True , False, False) (une salle ouverte en haut et a droite, ferme en bas et a gauche)

#-le donjon est represente par une liste de lignes, chaque ligne est une liste de salles
                   # Ex --> donjon = [[(False, True, True, False), (False, False, True, True)],
#                        [(True, True, False, False), (True, False, False, True)]]

#-l'aventurier est un dictionnaire avec deux cles niveau et position
#                 Ex --> aventurier = {
#                                         "niveau" : 2,
#                                         "position" : (0, 1)
#                                     }

#-les dragons sont representee comme une liste de dicionnaire avec deux cle niveau et position
#                     Ex --> dragons = [{"niveau" : 2, "position":(0, 1)},{"niveau" : 2, "position":(0, 0)}]
#- un dragon est un dictionnaire de la meme maniere que aventurier.

def pivoter(donjon, position):
    """
    cette fonction permet de modifier la liste de salles "donjon" en faisant pivoter la salle en coordonee "position"
    de 90deg dans le sens des aiguilles d'une montre.
    :param donjon: liste de liste de tuples de 4 booleens
    :param position: tuple de deux entiers
    :return: None
    """
    i, j = position
    haut, droite , bas, gauche = donjon[i][j]
    donjon[i][j] = gauche, haut, droite, bas
def adjacent(position1, position2):
    """
    verifie si les deux cases en cordonnee position 1 et position 2 sont adjacentes
    :param position1: coordonne 1
    :param position2: coordonne 2
    :return: True ou False
    """
    i1, j1 = position1
    i2, j2 = position2

    cas1 = (i1 == i2)and(j2 == j1+1)
    cas2 = (i1 == i2)and(j2 == j1-1)
    cas3 = (j1 == j2)and(i2 == i1+1)
    cas4 = (j1 == j2)and(i2 == i1-1)
    if cas1 or cas2 or cas3 or cas4 :
        return True
    else:
        return False
def connecte(donjon, position1, position2):
    """
    verifie si les salles en position1 et position2 sont adjacentes et si leurs passages se font face
    :param donjon: liste de liste de tuples de 4 booleens
    :param position1: coordonnee 1
    :param position2: coordonnee 2
    :return: True ou False
    """
    i1, j1 = position1
    i2, j2 = position2
    haut1, droite1, bas1, gauche1 = donjon[i1][j1]
    haut2, droite2, bas2, gauche2 = donjon[i2][j2]

    if not adjacent(position1, position2):
        return False

    if i2 == i1 and j2 == j1+1:
        return droite1 and gauche2
    if i2 == i1 and j2 == j1-1:
        return gauche1 and droite2
    if j2 == j1 and i2 == i1+1:
        return bas1 and haut2
    if j2 == j1 and i2 == i1-1:
        return haut1 and bas2
    return False
def quel_cote_adjacent(pos1, pos2):
    """
    donne le cote de la case pos1 ou se trouve la case pos2
    :param pos1: coordonnee 1
    :param pos2: coordonnee 2
    :return: "haut", "droite", "bas" ou "gauche", None si les cases ne sont pas adjacentes
    """
    i1, j1 = pos1
    i2, j2 = pos2

    case1 = (i1 == i2)and(j2 == j1+1)
    case2 = (i1 == i2)and(j2 == j1-1)
    case3 = (j1 == j2)and(i2 == i1+1)
    case4 = (j1 == j2)and(i2 == i1-1)
    if case1 :
        return "droite"
    if case2:
        return "gauche"
    if case3:
        return "bas"
    if case4:
        return "haut"

def intention(donjon, position, dragons):
    """
    la fonction renvoie le chemin vers le dragon disponible avec le plus grand niveau
    :param donjon: liste de liste de tuples de 4 booleens
    :param position: la position de l'aventurier
    :param dragons: la liste de dragon de la map
    :return: - le tuple ([chemin], niveau_dragon) avec le niveau de dragon le plus elevee si un dragon ou plus est
            accessible. Si un autre dragon est sur ce chemin, le chemin s'arrete a lui et c'est son niveau
            qui est renvoye.
            - None si aucun dragon n'est accessible
    """
    from collections import deque

    positions_dragons = {tuple(d["position"]): d["niveau"] for d in dragons}

    file = deque()
    file.append((position, [position]))
    visite = {position}

    meilleur_chemin = None
    meilleur_niveau = -1

    while file:
        pos_actuelle, chemin = file.popleft()

        if pos_actuelle in positions_dragons:
            niveau = positions_dragons[pos_actuelle]
            if niveau > meilleur_niveau:
                meilleur_niveau = niveau
                meilleur_chemin = chemin

        i, j = pos_actuelle
        voisins = [(i, j+1), (i, j-1), (i+1, j), (i-1, j)]
        for voisin in voisins:
            vi, vj = voisin
            if 0 <= vi < len(donjon) and 0 <= vj < len(donjon[0]):
                if voisin not in visite and connecte(donjon, pos_actuelle, voisin):
                    visite.add(voisin)
                    file.append((voisin, chemin + [voisin]))

    if meilleur_niveau == -1:
        return None
    # tronquer le chemin au premier dragon rencontré
    for idx, pos in enumerate(meilleur_chemin):
        if pos in positions_dragons and pos != tuple(position):
            meilleur_chemin = meilleur_chemin[:idx+1]
            meilleur_niveau = positions_dragons[pos]
            break

    return (meilleur_chemin, meilleur_niveau)

def rencontre(aventurier, dragons):
    """
    la fonction gere la roncontre entre l'aventurier et le dragon: si l'aventurier gagne alors le dragon et retiree de
    la liste de dragons et si l'aventurier perds alors le dictionnaire le representant est videe.
    :param aventurier:
    :param dragon:
    :return: None
    """
    for i in range(len(dragons)):
        if dragons[i]["position"] == aventurier["position"]:
            if aventurier["niveau"] >= dragons[i]["niveau"]:
                dragons.pop(i)
                aventurier["niveau"] += 1
            else:
                aventurier.clear()
            break
def fin_partie(aventurier, dragons):
    """
    la fonctoin verifie si la partie se termine donc si laventurier meurt, tout les dragons sont battus. ou bien rien
    de tout ca et la partie continue.
    :param aventurier:
    :param dragons:
    :return: 1 si la partie est gagnee
             -1 si la partie est perdue
             0 si la partie continue
    """
    if dragons == [] :
        return 1
    elif aventurier == {}:
        return -1
    else :
        return 0
