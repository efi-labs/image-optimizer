# Image Optimizer

Petit outil Windows qui prépare des images pour le web ou pour une base de notes (Anytype, Notion…).
Il les convertit en **WebP** et les réduit à la bonne largeur selon leur usage (icône, logo, image de page,
plein écran). Il garde la transparence et transforme les GIF en WebP animé plus léger. En option, il garde
aussi un original HD pour pouvoir refaire une version plus grande plus tard.

Tout se fait sur le PC : aucune connexion, aucun compte, aucune clé.

![Interface d'Image Optimizer](docs/interface.png)

## Télécharger

[**ImageOptimizer.exe**](https://github.com/efi-labs/image-optimizer/releases/latest/download/ImageOptimizer.exe)
(Windows 10 et 11, environ 44 Mo, rien à installer). Dernière version :
[v2.2.1](https://github.com/efi-labs/image-optimizer/releases/tag/v2.2.1) (retouches de la v2.2 : Crop / Full,
curseur Angle sur toute la rotation, zone de dépôt cliquable, dernier dossier gardé). Toutes les versions sont sur la page [Releases](https://github.com/efi-labs/image-optimizer/releases).

L'exe n'est pas signé : au premier lancement, Windows SmartScreen peut afficher « Windows a protégé votre
ordinateur ». Cliquez sur **Informations complémentaires**, puis **Exécuter quand même**. Si vous préférez,
lancez l'outil depuis le code source (voir plus bas).

## Installer sur un autre PC

- **Pour utiliser l'outil** : copier `ImageOptimizer.exe` sur l'autre PC et le lancer. Ni git ni Python ne sont
  nécessaires.
- **Pour travailler sur le code** depuis un PC sans accès à GitHub : copier le fichier
  `transfert/image-optimizer.bundle` (tout l'historique git, refait à chaque version), puis :

  ```powershell
  git clone image-optimizer.bundle image-optimizer
  ```

  Ensuite, à chaque nouveau bundle déposé au même endroit, `git pull` dans le dossier `image-optimizer` met à
  jour. git doit être installé sur ce PC. Le dossier `transfert/` reste sur le PC de travail : il n'est pas
  dans le dépôt GitHub.

## Utiliser l'interface

L'interface est en anglais. Une seule fenêtre : les images arrivent en haut, la zone de travail est au centre,
les réglages à droite avec le bouton **Optimize**, et la file des images (**Queue**) en cartes en bas. Mode
sombre (Ardoise) ou clair, avec la bascule soleil/lune en haut à droite ; au premier lancement, l'outil suit le
mode de Windows.

1. **Ajouter des images** : **Files** ou **Folder**, un glisser-déposer sur la fenêtre, ou des chemins
   collés dans la barre du haut (séparés par `;`, puis Entrée). Une image déjà dans la file n'est pas ajoutée
   deux fois ; un chemin introuvable ou un fichier d'un autre format est signalé en bas de la fenêtre. Un clic
   sur la zone de dépôt ouvre aussi le choix de fichiers. **Files** et **Folder** s'ouvrent dans le dernier
   dossier choisi.
2. **Max width** : la largeur maximale selon l'usage de l'image (HD par défaut), ou **Custom…**.
3. **Format** : **WebP** (recommandé), ou **Keep** (JPEG, PNG, GIF et WebP gardent leur format ; BMP et TIFF
   passent en WebP).
4. **Output** : par défaut, chaque image optimisée va dans le dossier de son original, avec `_optimized` à la
   fin du nom (`D:\Photos\cover.jpg` → `D:\Photos\cover_optimized.webp`). Un dossier choisi garde les noms
   d'origine ; la croix revient au réglage par défaut. Deux images qui donneraient le même fichier ne
   s'écrasent pas : la 2e reçoit `-2`. Les fichiers `*_optimized` d'un dossier ajouté sont laissés de côté,
   pour ne pas réoptimiser un résultat.
5. **Original HD** (option) : garde aussi une copie WebP de haute qualité, à la taille d'origine plafonnée à
   1920 px, dans le dossier `originals` à côté de l'exe. Ces copies sont **gardées 7 jours**, puis effacées
   au lancement suivant ; **Open** montre ce dossier.
6. **Optimize** : la file est traitée en fond, image par image. Chaque carte passe de « waiting » à
   « working », puis donne son poids avant → après et son gain.
7. **Le centre a trois onglets** :
   - **Preview** : l'image en cours, ou celle dont on a cliqué la carte, avec sa taille en pixels et son
     poids avant → après. Avant de lancer le lot, on peut y **retoucher l'image choisie** :
     - **tourner** : le curseur **Angle** et le champ des degrés règlent la même rotation totale, de −179° à
       180° (on peut aussi la taper) ; les boutons à gauche et à droite y ajoutent ou retirent un quart de tour,
       et le bouton juste après le champ la remet à 0° ;
     - **recadrer** : **Crop** pose un cadre à tirer sur l'image (**Maj** garde le rapport, **Alt** tire depuis
       le centre, le cadre reste dans l'image ; ces touches sont rappelées au survol du bouton). Le bouton
       devient **Full**, qui revient à l'image entière ; un nouveau clic sur **Crop** remet le cadre d'avant.
       Changer la rotation retire le cadre.

     Chaque image garde sa retouche jusqu'à l'export ; l'original HD reçoit la même. Après une rotation libre,
     les coins vides sont transparents (WebP, PNG, GIF) ou blancs (JPEG), sauf si le cadre les laisse dehors :
     **Crop** pose alors d'emblée le plus grand cadre sans coin vide ;
   - **Compare** : la même image avant et après, coupée par un rideau à faire glisser (souris, ou flèches
     gauche / droite) ; le poids de chaque côté est écrit sur l'image ;
   - **Weight** : tout le lot en barres, poids d'origine et poids obtenu, hachuré pour l'image en cours, et
     le poids déjà gagné avec le pourcentage du lot.
8. **Fin du lot** : le bilan s'affiche au centre (poids total avant → après, gain, erreurs, dossier).
   **Open folder** l'ouvre, **Redo** relance toute la file avec les réglages du moment, **Clear** vide la
   file. Un clic sur un onglet ou une carte quitte le bilan.

![Onglets Compare et Weight](docs/tabs.png)

![Rotation libre et cadre dans Preview](docs/edit.png)

Une image illisible n'arrête pas le lot : sa carte passe en erreur (le message est dans l'infobulle), et les
autres sont traitées. Un dossier qui ferait écraser une image du lot (sortie = dossier d'une source `.webp`,
ou sortie dans le dossier des originaux) est refusé : Optimize se grise et une ligne dit pourquoi. Chaque
fichier est écrit sous un nom temporaire puis renommé : jamais de fichier à moitié écrit. Fermer la fenêtre
pendant un lot demande confirmation ; l'image en cours se termine avant la fermeture.

### Tailles

| Taille | Largeur max | Pour |
|---|---|---|
| Icon | 128 px | icône, petit logo carré |
| Logo | 300 px | logo, vignette |
| Classic | 800 px | image dans le texte d'une page |
| HD | 1280 px | image large d'une page (par défaut) |
| Semi HD | 1400 px | capture d'écran détaillée |
| Full HD | 1920 px | image plein écran |
| Custom | au choix | |

### Règles appliquées

- Les **photos de téléphone** sont redressées d'après leur orientation EXIF avant tout traitement (aussi en
  ligne de commande).
- Une image n'est **jamais agrandie** : si elle est déjà plus petite que la taille choisie, elle garde sa taille.
- La **transparence** est gardée (PNG ou WebP transparent → WebP transparent).
- Les **GIF animés** passent en WebP animé, ou restent en GIF réduit avec **Keep**. La cadence
  est plafonnée à **15 images/s** : des images sont retirées, mais la durée de l'animation ne change pas.
- Qualité WebP 80 pour les images optimisées, 92 pour les originaux HD ; JPEG 85.
- Formats lus : JPG, PNG, WebP, GIF, BMP, TIFF.

## Ligne de commande

Le même moteur s'utilise en ligne de commande, par exemple depuis un script ou un agent IA. Il faut
[uv](https://docs.astral.sh/uv/), qui installe Pillow tout seul.

```powershell
# Analyser : format, taille, poids, transparence, animation, et s'il faut l'optimiser
uv run src/image_optimizer.py analyze photo.png capture.jpg

# Optimiser en HD (1280 px) vers le dossier out
uv run src/image_optimizer.py process photo.png --preset hd --out out

# Largeur précise, format d'origine gardé, original HD gardé à part
uv run src/image_optimizer.py process anim.gif --width 1000 --format keep --out out --originals originals
```

`analyze` signale `needs_work` quand l'image n'est pas en WebP, fait plus de 1920 px de large ou pèse
plus de 300 Ko.

Options de `process` :

| Option | Rôle |
|---|---|
| `--preset icon\|logo\|classic\|hd\|semi-hd\|full-hd` | largeur selon l'usage (ou `--width`) |
| `--width N` | largeur maximale en pixels |
| `--out DOSSIER` | dossier de sortie (obligatoire) |
| `--format webp\|keep` | WebP (par défaut) ou format d'origine |
| `--name NOM` | nom du fichier de sortie (une seule image) |
| `--originals DOSSIER` | garde aussi un original HD (WebP, max 1920 px) |
| `--keep-days N` | efface d'abord les `.webp` de `--originals` plus vieux que N jours (PC de travail : 7, réglé par `ORIGINALS_KEEP_DAYS` de claude-env) |
| `--manifest FICHIER.csv` | ajoute une ligne par image : date, nom, objet, preset, largeur, poids avant / après, original, note |
| `--object ID`, `--note TEXTE` | colonnes libres du manifeste (ex. l'id de la page qui affiche l'image) |

Le résultat s'affiche en JSON : chemins, dimensions, poids avant et après, nombre d'images d'un GIF. Une image
illisible donne `{"source", "error"}`, le lot continue et le code de sortie est 1 ; un dossier refusé par les garde-fous donne un message
et le code de sortie 1. Deux images du lot au même nom : la 2e reçoit `-2`.

Vérifier le moteur (images fabriquées dans un dossier temporaire) :

```powershell
uv run src/image_optimizer.py --selftest
```

## Depuis le code source

```powershell
uv run src/image_optimizer_gui.py
```

Construire l'exe (PyInstaller, un seul fichier ; l'icône est tirée du logo `src/image_optimizer.svg`, et un raccourci
est posé dans le menu Démarrer) :

```powershell
uv run src/build_exe.py
```

## Fichiers

| Fichier | Rôle |
|---|---|
| `src/image_optimizer.py` | le moteur et la ligne de commande |
| `src/image_optimizer_gui.py` | l'interface (PySide6) |
| `src/build_exe.py` | construit `ImageOptimizer.exe` et le raccourci du menu Démarrer |
| `src/image_optimizer.svg` | le logo, qui fait foi |
| `src/image_optimizer.ico` | l'icône, tirée du logo par `build_exe.py` |
| `src/icons/` | les icônes de l'interface ([Tabler Icons](https://tabler.io/icons), MIT, voir `THIRD_PARTY.md`) |
| `DESIGN.md` | couleurs, polices et composants de l'interface |
| `docs/interface.png` | la capture de ce README |

Les réglages (mode, taille, format, sortie, Original HD) sont gardés dans
`%APPDATA%\ImageOptimizer\settings.json`, hors du dépôt. Les originaux HD de l'interface vont dans `originals\`
à côté de l'exe (ou à la racine du dépôt quand on lance le script), ignoré par git et vidé après 7 jours.
