---
name: Image Optimizer
description: Petit atelier Windows qui réduit et convertit des images en WebP, en lot, avec poids avant et après.
colors:
  ardoise-fond: "#10141c"
  ardoise-panneau: "#161b25"
  ardoise-creux: "#0b0e14"
  ardoise-trait: "#253041"
  ardoise-texte-doux: "#8b97ab"
  ardoise-accent: "#3fb6ff"
  ardoise-accent-texte: "#3fb6ff"
  ardoise-sur-accent: "#0b0e14"
  ardoise-texte: "#e6edf7"
  ardoise-alerte: "#ffb547"
  ardoise-gain: "#4fd1a5"
  clair-fond: "#f5f5f7"
  clair-panneau: "#ffffff"
  clair-creux: "#e6e6eb"
  clair-trait: "#dcdce2"
  clair-texte-doux: "#62626a"
  clair-accent: "#2f6fed"
  clair-accent-texte: "#285fcb"
  clair-sur-accent: "#ffffff"
  clair-texte: "#1a1a1c"
  clair-alerte: "#b7393d"
  clair-gain: "#12744f"
typography:
  body:
    fontFamily: "Segoe UI Variable Text, Segoe UI, sans-serif"
    fontSize: "13px"
    fontWeight: 400
  label:
    fontFamily: "Segoe UI Variable Text, Segoe UI, sans-serif"
    fontSize: "12px"
    fontWeight: 400
  label-bold:
    fontFamily: "Segoe UI Variable Text, Segoe UI, sans-serif"
    fontSize: "12px"
    fontWeight: 700
  action:
    fontFamily: "Segoe UI Variable Text, Segoe UI, sans-serif"
    fontSize: "13px"
    fontWeight: 700
  bilan-titre:
    fontFamily: "Segoe UI Variable Text, Segoe UI, sans-serif"
    fontSize: "30px"
    fontWeight: 700
  bilan-gain:
    fontFamily: "Segoe UI Variable Text, Segoe UI, sans-serif"
    fontSize: "16px"
    fontWeight: 700
  depot:
    fontFamily: "Segoe UI Variable Text, Segoe UI, sans-serif"
    fontSize: "15px"
    fontWeight: 700
rounded:
  sm: "4px"
  md: "6px"
  depot: "12px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "12px"
components:
  button-primary:
    backgroundColor: "{colors.ardoise-accent}"
    textColor: "{colors.ardoise-sur-accent}"
    typography: "{typography.action}"
    rounded: "{rounded.md}"
    padding: "7px"
  button-primary-disabled:
    backgroundColor: "{colors.ardoise-trait}"
    textColor: "{colors.ardoise-texte-doux}"
  button:
    backgroundColor: "transparent"
    textColor: "{colors.ardoise-texte}"
    rounded: "{rounded.md}"
    padding: "6px 12px"
  button-flat:
    backgroundColor: "transparent"
    textColor: "{colors.ardoise-texte-doux}"
    typography: "{typography.label}"
    rounded: "{rounded.sm}"
    padding: "3px 6px"
  taille-selected:
    backgroundColor: "{colors.ardoise-accent}"
    textColor: "{colors.ardoise-sur-accent}"
    typography: "{typography.label-bold}"
    rounded: "{rounded.sm}"
    padding: "3px 2px"
  taille:
    backgroundColor: "transparent"
    textColor: "{colors.ardoise-texte-doux}"
    typography: "{typography.label}"
    rounded: "{rounded.sm}"
    padding: "3px 2px"
  segment-selected:
    backgroundColor: "{colors.ardoise-accent}"
    textColor: "{colors.ardoise-sur-accent}"
    typography: "{typography.action}"
    rounded: "{rounded.sm}"
    padding: "4px 6px"
  segment:
    backgroundColor: "transparent"
    textColor: "{colors.ardoise-texte-doux}"
    rounded: "{rounded.sm}"
    padding: "4px 6px"
  input:
    backgroundColor: "{colors.ardoise-creux}"
    textColor: "{colors.ardoise-texte}"
    rounded: "{rounded.md}"
    padding: "6px 8px"
  carte:
    backgroundColor: "transparent"
    textColor: "{colors.ardoise-texte}"
    rounded: "{rounded.md}"
    height: "62px"
    width: "206px"
  carte-selected:
    backgroundColor: "{colors.ardoise-creux}"
    textColor: "{colors.ardoise-texte}"
    rounded: "{rounded.md}"
  alerte:
    backgroundColor: "{colors.ardoise-creux}"
    textColor: "{colors.ardoise-texte}"
    typography: "{typography.label}"
    padding: "4px 6px"
---

# Design System: Image Optimizer

## Overview

**Creative North Star: "L'établi du lot"**

Image Optimizer est un poste de travail de la même famille que Video Clip : même squelette, mêmes couleurs, même
police. Une seule fenêtre : la barre d'entrée en haut, l'image au centre sur le fond le plus creux, les réglages
dans un panneau à droite avec le bouton Optimiser en bas, la file des images en cartes et une ligne de messages en
bas. On pose des images, on règle, on lance, on lit le gain. L'ambiance est calme et précise : surfaces plates,
traits fins, l'accent seulement sur ce qui agit ou ce qui est choisi, le vert seulement sur un gain.

Le centre change selon le moment : une zone de dépôt en pointillés quand la file est vide (propositions n°6 et 13),
l'image choisie ou en cours avec sa ligne de chiffres pendant le travail (n°11), le bilan en grand à la fin du lot
(n°10). L'app existe en deux thèmes de même structure, **Ardoise** (sombre) et **Clair** ; au premier lancement
elle suit Windows, la bascule soleil/lune garde ensuite le choix. Les jetons du code (`THEMES` et `qss()` dans
`src/image_optimizer_gui.py`) reprennent ceux de la maquette retenue,
sauf trois couleurs de texte assombries en Clair pour tenir 4,5:1.

**Key Characteristics:**
- Une fenêtre, quatre zones fixes : entrée en haut, image au centre, réglages à droite, file en bas.
- Plat, en couches de ton (creux, fond, panneau) et en traits de 1 px ; aucune ombre.
- L'accent signale l'action et la sélection ; le vert dit « gagné » ; l'ambre ou le rouge dit « attention ».
- Une seule police, celle du système (Segoe UI Variable) ; les grands chiffres n'apparaissent qu'au bilan.
- Icônes Tabler au trait, teintes dans la couleur du texte.

## Colors

Deux palettes jumelles : chaque rôle existe en Ardoise et en Clair, le code ne change que les valeurs.

### Primary
- **Bleu ciel Ardoise / Bleu Windows Clair** (`*-accent`) : le bouton Optimiser et Ouvrir le dossier, la taille et
  le format choisis, la carte au centre, l'interrupteur allumé, le cadre en pointillés de la zone de dépôt (avec
  un voile d'accent à 6 %), les barres de progression, le contour au focus des champs.
- **Accent en texte** (`*-accent-texte`) : l'état « en cours » d'une carte. Égal à l'accent en Ardoise, plus foncé
  en Clair (#285fcb) pour être lisible sur le blanc et le creux.

### Secondary
- **Vert du gain** (`*-gain`) : le gain d'une carte finie, le gain de l'aperçu, la coche et la ligne de gain du
  bilan. Rien d'autre n'est vert.
- **Ambre / rouge d'alerte** (`*-alerte`) : l'état « erreur » d'une carte, l'erreur de l'aperçu, le bilan sans
  image traitée, un fichier qui grossit (« +x % »), et le filet gauche de la ligne de garde-fou.

### Neutral
- **Creux** (`*-creux`) : le fond du centre, des champs, de la ligne de garde-fou et de la carte choisie.
- **Fond** (`*-fond`) : le fond de la fenêtre.
- **Panneau** (`*-panneau`) : la barre d'entrée, les réglages, la file, le pied, les infobulles.
- **Trait** (`*-trait`) : les bordures de 1 px, le fond des vignettes (avant l'image), la piste de l'interrupteur
  éteint, le bouton désactivé, la barre de défilement de la file.
- **Texte doux** (`*-texte-doux`) : les étiquettes de section (« Taille max », « Sortie »), les poids et états des
  cartes, les messages du pied, les options non choisies, le texte d'aide des champs, le rond de l'interrupteur
  éteint. Au moins 4,8:1 sur le panneau et le creux.
- **Texte** (`*-texte`) : le texte et les icônes.

### Named Rules
**La règle de l'accent qui agit.** L'accent ne se pose que sur une action ou une sélection, jamais sur un titre ou
un ornement.

**La règle du vert qui compte.** Le vert ne dit qu'une chose : du poids gagné. Un fichier qui grossit passe en
couleur d'alerte, jamais en vert.

## Typography

**Body Font:** Segoe UI Variable Text (repli : Segoe UI)

**Character:** la police du système, pour un outil de Windows. La hiérarchie vient du poids et du gris ; la taille
ne grandit qu'au bilan, où le chiffre est le message.

### Hierarchy
- **Body** (400, 13px) : boutons, champs, noms des cartes, nom de l'image sous l'aperçu (en 600).
- **Label** (400, 12px, texte doux) : étiquettes de section, pastilles de taille, poids et états des cartes,
  chiffres de l'aperçu, messages, détail du bilan.
- **Action** (700, 13px) : Optimiser, Ouvrir le dossier, le format choisi.
- **Dépôt** (700, 15px) : « Dépose des images ou un dossier ».
- **Bilan** (700, 30px, puis 700, 16px en vert) : poids avant → après, puis gain en % et en Ko.

### Named Rules
**La règle du gras qui choisit.** Le gras marque ce qui est choisi (taille, format) ou ce qui lance l'action.

## Layout

La fenêtre fait 1040 × 700 au départ (860 × 560 au moins). Bandes pleine largeur, séparées par des traits :
1. **Entrée** (marges 12 × 10) : champ des chemins (icône dossiers en tête, `;` entre deux chemins, Entrée pour
   ajouter), Fichiers, Dossier, bascule du thème (36 px). Glisser-déposer sur toute la fenêtre.
2. **Centre** : la zone de travail s'étire (marges 14) ; le panneau des réglages fait 228 px à droite. Dans le
   panneau, de haut en bas : Taille max (6 tailles en grille de 2, puis Personnalisée… sur toute la largeur et son
   champ), Format, Sortie (bouton dossier et croix pour revenir à « à côté »), Original HD (interrupteur, puis
   « Gardés 7 jours » et Ouvrir), les règles en texte doux, la ligne de garde-fou, puis en bas Optimiser et sa
   barre, ou Ouvrir le dossier et Refaire à la fin du lot.
3. **File** : titre « File · N images », poids, Vider tout à droite (loin d'Optimiser) ; cartes de 206 × 62 en
   ligne, 8 px d'écart, défilement horizontal ; la carte suivante dépasse au bord.
4. **Pied** : une ligne de messages (ajouts, laissés de côté, introuvables, fin du lot).

Rythme : 4 px entre éléments serrés (pastilles, segments), 6 à 8 px entre éléments, 12 px de marge dans les
panneaux.

## Elevation & Depth

Aucune ombre. La profondeur passe par trois tons (creux, fond, panneau) et des traits de 1 px. La carte au centre
descend au ton creux avec un trait d'accent.

### Named Rules
**La règle du plat.** Rien ne flotte. Ce qui doit ressortir prend l'accent ou un autre ton, jamais une ombre.

## Shapes

Coins doux et petits, imbriqués : 6 px pour les boutons, les champs, les cartes et la file vide ; 4 px pour les
pastilles de taille, les segments, les vignettes et les boutons sans trait ; 2 px pour les barres de progression ;
12 px pour la zone de dépôt, seule grande forme, en pointillés de 2 px. L'interrupteur est une pilule de 30 × 16.
La ligne de garde-fou est un bloc creux avec un filet de 3 px à gauche.

## Components

### Buttons
- **Shape :** coins de 6 px, trait de 1 px (2 px pour le primaire).
- **Primaire (Optimiser N images, Ouvrir le dossier) :** fond accent, texte sur-accent en gras, pleine largeur du
  panneau, icône teinte en sur-accent. Au focus, contour en couleur du texte. Désactivé : fond trait, texte doux.
  Pendant le lot : « Optimisation · 4 / 7 » grisé, barre de progression dessous.
- **Ordinaire (Fichiers, Dossier, Sortie, Refaire) :** transparent, trait, icône Tabler et texte. Au survol et au
  focus, le trait passe à l'accent.
- **Sans trait (Vider, Ouvrir, croix de la sortie) :** texte doux en 12px, fond creux au survol ; nom lisible pour
  les lecteurs d'écran quand il n'y a que l'icône.
- **Thème (soleil/lune) :** bouton ordinaire de 36 px, icône seule.

### Chips
- **Tailles :** six pastilles en grille de deux (« HD  1280 »), celle choisie pleine (accent, gras). Personnalisée…
  est en trait pointillé, plein une fois choisie ; son champ de largeur n'apparaît qu'alors.
- **Format (WebP / D'origine) :** deux segments de même largeur ; le choisi en accent et en gras.
- Au focus clavier, une pastille ou un segment choisi prend un trait de 2 px en couleur du texte.

### Cards / Containers
- **Cartes de la file :** transparentes, trait de 1 px, coins de 6 px, 206 × 62. Vignette 44 × 44 (recadrée au
  centre), nom du fichier gardé, poids (« 1 277 Ko · 3440×1440 », puis « 1 277 Ko → 145 Ko »), état avec petite
  icône : horloge « en attente » (doux), « en cours » (accent texte, barre qui défile), gain en vert, ou
  « erreur » (alerte, message en infobulle et en description accessible). La carte au centre prend le fond creux
  et le trait accent ; au focus clavier, un trait de 2 px.
- **File vide :** boîte en trait pointillé, « Les images ajoutées s'affichent ici, avec leur poids avant et après. »

### Inputs / Fields
- **Style :** fond creux, trait, coins de 6 px, marges 6 × 8. Au focus, trait accent ; sélection en accent.
- **Interrupteur (Original HD) :** icône, libellé, pilule à droite : accent et rond sur-accent allumé, piste trait et
  rond texte doux éteint ; anneau accent au focus.
- **Ligne de garde-fou :** fond creux, filet d'alerte à gauche, texte normal en 12px ; elle dit pourquoi Optimiser
  est grisé (largeur invalide, image du lot écrasée, sortie dans le dossier des originaux).

### Navigation
Pas de navigation : la file en tient lieu. Un clic (ou Entrée) sur une carte met son image au centre.

### Le centre (composant signature)
- **Zone de dépôt :** rectangle en pointillés d'accent de 2 px, coins de 12 px, voile d'accent à 6 %, icône
  photo-down de 40 px, « Dépose des images ou un dossier » et la liste des formats en texte doux.
- **Aperçu :** l'image ajustée et centrée (jamais agrandie au-delà de 2x), puis une ligne sur la même ligne de
  base : nom (600), taille en pixels avant → après, poids avant → après, gain en vert gras. « Chargement… » le temps
  de la lecture, faite en fond.
- **Bilan :** coche verte de 34 px, « 3 972 Ko → 512 Ko » en 30px gras, « −87 % · 3 460 Ko gagnés » en vert,
  détail en texte doux (images, réduites, erreurs, originaux gardés), dossier, puis la liste des erreurs alignée à
  gauche. Tout en échec : triangle d'alerte, « Aucune image traitée ».

### Infobulles
Une seule infobulle pour toute l'app : fond panneau, texte normal, trait de 1 px. Les explications vont là, jamais
dans les libellés.

## Do's and Don'ts

### Do:
- **Do** reprendre chaque couleur de `THEMES` dans les deux thèmes, et vérifier un nouveau texte coloré à 4,5:1 au
  moins sur le panneau et sur le creux (en Clair, le creux #e6e6eb est le cas le plus dur).
- **Do** garder des libellés de 1 à 3 mots en casse de phrase (« Ouvrir le dossier », « Original HD ») et mettre
  l'explication dans l'infobulle.
- **Do** prendre les icônes dans Tabler (`src/icons/`, licence MIT) et les teindre par `icon()`.
- **Do** garder Vider loin d'Optimiser, et dire dans le pied ce qui a été laissé de côté.

### Don't:
- **Don't** ajouter d'ombre, de dégradé ou de flou : la profondeur vient du ton et du trait.
- **Don't** mettre du vert ailleurs que sur un gain, ni l'accent sur un ornement.
- **Don't** ajouter une deuxième police ; les tailles au-delà de 13 px restent au bilan et à la zone de dépôt.
- **Don't** styler une couleur ailleurs que dans `qss()` et `THEMES` (écarts : l'alignement à gauche du bouton de
  sortie, la couleur d'état des cartes et de l'aperçu, posée par le code selon l'état).
