# The Wall is You 🐉

Jeu de réflexion en Python où **vous êtes le donjon**. Un aventurier veut vaincre tous les dragons qui s'y cachent : vous ne le contrôlez pas, vous faites pivoter les salles pour lui ouvrir (ou lui fermer) le chemin.

8 niveaux originaux · solveur algorithmique · pixel art généré par le code · 255 tests automatisés

> Projet universitaire réalisé en solo en L1 à l'Université Gustave Eiffel, puis amélioré, testé et modernisé. Interface développée avec **fltk**, une surcouche de Tkinter.

![Partie complète du niveau 2, du menu à la victoire](docs/captures/partie.gif)

## Fonctionnalités

- **8 niveaux originaux**, chacun construit autour d'une idée nouvelle et vérifié automatiquement
- **5 personnages jouables** au choix
- **Calcul automatique du chemin de l'aventurier** (parcours en largeur), tracé en pointillé et mis à jour à chaque rotation
- **Salles accessibles éclairées** : on voit d'un coup d'œil jusqu'où l'aventurier peut aller
- **Direction artistique originale en pixel art** : un donjon dont les yeux suivent l'aventurier
- **Système de combat** à niveaux : l'aventurier gagne un niveau à chaque dragon vaincu
- **Menu et règles intégrées**

| Menu principal | Choix du personnage |
|---|---|
| ![Menu](docs/captures/menu.png) | ![Personnages](docs/captures/personnages.png) |

| Choix du niveau | Début du niveau 8 |
|---|---|
| ![Niveaux](docs/captures/niveaux.png) | ![Partie](docs/captures/partie.png) |

## Règles du jeu

- Chaque salle a des passages ouverts ou fermés sur ses 4 côtés. **Cliquez sur une salle** pour la faire pivoter d'un quart de tour.
- Deux salles voisines sont reliées si leurs passages se font face.
- L'aventurier vise le **dragon de plus haut niveau** qu'il peut atteindre. S'il en croise un autre en chemin, il s'arrête pour le combattre.
- **Avancer** (ou la touche Espace) : il suit son chemin. La colonne de gauche rappelle le prochain combat.
- **Rejouer** (R) recommence le niveau, **Menu** (Échap) ramène au menu, avec confirmation si la partie est entamée.
- Combat : si le niveau de l'aventurier est **supérieur ou égal** à celui du dragon, le dragon est vaincu et l'aventurier gagne 1 niveau. Sinon, il meurt.
- **Victoire** : tous les dragons sont vaincus. **Défaite** : l'aventurier meurt.

L'astuce : orienter les salles pour qu'il affronte les dragons du plus faible au plus fort.

![Règles](docs/captures/regles.png)

## Les huit niveaux

La difficulté est progressive, et les grilles restent petites (6 × 5 salles au plus) : elle vient des énigmes, pas de la taille.

- **Niveaux 1 à 3** : prendre en main la rotation des salles et l'ordre des combats.
- **Niveaux 4 à 6** : prévoir la réaction de l'aventurier avant d'ouvrir un passage.
- **Niveaux 7 et 8** : penser la partie entière avant le premier combat.

Tout repose sur les mêmes règles, sans mécanique cachée : la forme des salles, le dragon visé, les rencontres en chemin et le niveau gagné à chaque victoire. À vous de découvrir comment elles se combinent.

Tous les niveaux sont ouverts dès le départ. Aucun ne se gagne en appuyant seulement sur « Avancer ».

## Installation et lancement

**Prérequis** : Python 3.12 ou plus récent, avec Tkinter (inclus dans l'installeur de python.org sous Windows et macOS). Sous Ubuntu/Debian : `sudo apt install python3-tk python3-venv`.

```bash
git clone https://github.com/yaniswdy/the-wall-is-you.git
cd the-wall-is-you
```

Le jeu s'installe dans un environnement virtuel.

Windows (PowerShell) :

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python src/main.py
```

Linux et macOS :

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python src/main.py
```

La fenêtre s'adapte à l'écran : les images sont agrandies d'un facteur entier (×3 sur un écran 1366 × 768, ×4 en 1920 × 1080), y compris avec une mise à l'échelle Windows de 125 %.

### Images

Toutes les images sont dessinées par des scripts : les personnages et les lettres dans `outils/dessins.py`, le donjon dans `outils/generer_images.py`. Pour les régénérer après une modification, ainsi que les captures de cette page :

```powershell
.venv\Scripts\python outils/generer_images.py
.venv\Scripts\python outils/captures.py
```

Les captures viennent du vrai code du jeu, joué avec une horloge simulée.

### Tests

`tests/essai_fenetre.py` ouvre la vraie fenêtre du jeu et y joue une partie. Sous Linux et macOS, remplacez `.venv\Scripts\python` par `.venv/bin/python`.

```powershell
.venv\Scripts\python -m pip install pytest
.venv\Scripts\python -m pytest
.venv\Scripts\python tests/essai_fenetre.py
```

GitHub Actions est configuré pour lancer ces tests et cette partie sous Ubuntu (Python 3.12 et 3.14) et sous Windows (Python 3.14). Le jeu n'a pas été testé sous macOS.

## Comment ça marche

### Le moteur

- **Une salle** est un tuple de 4 booléens `(haut, droite, bas, gauche)`. La faire pivoter revient à décaler ce tuple.
- **Le chemin de l'aventurier** est un parcours en largeur (BFS) : il trouve le plus court chemin vers le dragon accessible de plus haut niveau, puis s'arrête au premier dragon croisé.
- `moteur.py` ne connaît ni la souris ni l'écran : les tests et le solveur utilisent exactement les mêmes règles que le jeu.

### Le solveur

Essayer toutes les orientations d'une grille est impossible : avec 30 salles et jusqu'à 4 orientations chacune, il y en a trop. Le solveur (`tests/solveur.py`) s'appuie sur une remarque : les rotations sont illimitées, donc une partie se résume à **la position de l'aventurier et aux dragons restants**. Pour chaque combat possible, il énumère les chemins, puis cherche avec retour en arrière une orientation qui ouvre le chemin voulu sans laisser un dragon plus fort attirer l'aventurier. Sur de petites grilles, ses réponses sont comparées à une recherche exhaustive.

### La conception des niveaux

`outils/chercher_niveaux.py` propose des grilles, `tests/analyse.py` les mesure. Pour chaque niveau, les tests vérifient :

- qu'il est **gagnable** : le solveur trouve une solution, rejouée ensuite dans la vraie boucle du jeu ;
- que **son énigme est indispensable** : pour les niveaux avancés, une recherche exhaustive prouve qu'on ne peut pas la contourner ;
- que **la difficulté progresse** : un joueur naïf simulé, qui vise toujours le dragon le plus faible sans regarder les autres, réussit les premiers niveaux et échoue aux derniers.

Le jeu n'affiche jamais les solutions. Ces mesures guident la conception, elles ne remplacent pas l'avis d'un joueur.

## Format des niveaux

Chaque niveau est un fichier texte dans `src/niveaux/` : une grille de caractères pour les salles, puis la position de l'aventurier (`A ligne colonne`) et des dragons (`D ligne colonne niveau`).

```
║╩║
╗╔╝
═╚╗
A 1 1
D 0 2 1
D 2 2 2
```

La grille est rectangulaire, avec au plus 6 lignes et 8 colonnes. Il faut un aventurier et au moins un dragon, chacun sur sa propre case. Si un fichier est invalide, le jeu affiche l'erreur avec le numéro de la ligne en cause quand il y en a une, puis permet de revenir au menu.

## Structure du projet

```
src/
├── main.py                   # Point d'entrée : crée la fenêtre et lance le menu
├── affichage.py              # Menus, dessin du donjon, boucle de jeu
├── moteur.py                 # Logique : rotation, connexions, chemin (BFS), combats, fin de partie
├── decharger_fichier_jeu.py  # Lecture des fichiers de niveaux
├── fltk.py                   # Bibliothèque graphique de l'université (licence : fltk-LICENSE.txt)
├── niveaux/                  # map1.txt à map8.txt
└── images/                   # Images générées par outils/
outils/
├── captures.py               # Captures et GIF de cette page
├── chercher_niveaux.py       # Propose des grilles pour un niveau
├── dessins.py                # Personnages, dragons et lettres, pixel par pixel
└── generer_images.py         # Dessine le donjon et écrit src/images/
tests/
├── solveur.py                # Trouve une solution à un niveau
├── analyse.py                # Mesure une énigme et simule un joueur naïf
├── essai_fenetre.py          # Partie jouée dans la vraie fenêtre
└── test_*.py                 # Tests automatisés (pytest)
```

## Ce que ce projet m'a permis de travailler

- **Séparer la logique du jeu de l'affichage** (`moteur.py` ne dépend pas de l'interface)
- Implémenter un **parcours en largeur (BFS)** et un **solveur avec retour en arrière**
- **Concevoir des énigmes** et prouver par des tests qu'elles reposent bien sur leur idée
- **Lire et convertir un format de fichier** (caractères de dessin → structure de données)
- Gérer une **boucle d'événements** (souris, clavier) et une interface à plusieurs écrans

## Auteur

**Yanis** – [@yaniswdy](https://github.com/yaniswdy)

## Licence

Le code, les niveaux et les images du jeu, lettres comprises, sont sous [licence MIT](LICENSE). Toutes les images sont dessinées par les scripts du dossier `outils/` ; aucune police ni image extérieure n'est utilisée.

`fltk.py` n'est pas de moi : c'est la version 2025.1 d'[EiffelTk](https://framagit.org/antoinemeyer/fltk), la bibliothèque de l'Université Gustave Eiffel fournie dans le cadre du cours (seuls quelques retraits diffèrent). Elle est aussi sous [licence MIT](src/fltk-LICENSE.txt).
