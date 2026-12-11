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
  input-angle:
    backgroundColor: "{colors.ardoise-creux}"
    textColor: "{colors.ardoise-texte}"
    rounded: "{rounded.md}"
    padding: "4px 6px"
    width: "64px"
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
dans un panneau à droite avec le bouton Optimize en bas, la file des images en cartes et une ligne de messages en
bas. On pose des images, on règle, on lance, on lit le gain. L'ambiance est calme et précise : surfaces plates,
traits fins, l'accent seulement sur ce qui agit, ce qui est choisi ou ce qui mesure le lot, le vert seulement sur
un gain.

Le centre change selon le moment : une zone de dépôt en pointillés quand la file est vide (propositions n°6 et 13) ;
dès qu'il y a une image, trois onglets au-dessus du centre : **Preview** (l'image choisie ou en cours avec sa ligne
de chiffres, n°11 ; on l'y tourne et la recadre), **Compare** (avant / après sous un rideau, n°7) et **Weight** (une barre par image du lot,
n°12) ; le bilan en grand à la fin du lot (n°10), sans onglet coché. L'app existe en deux thèmes de même structure,
**Ardoise** (sombre) et **Clair** ; au premier lancement elle suit Windows, la bascule soleil/lune garde ensuite le
choix. Les jetons du code (`THEMES` et `qss()` dans `src/image_optimizer_gui.py`) reprennent ceux de la maquette
retenue, sauf trois couleurs de texte assombries en Clair pour tenir 4,5:1.

L'interface est en anglais (libellés, infobulles, noms accessibles, messages, bilan), avec les nombres à l'anglaise
(« 1,277 KB », « −89% ») ; les noms de fichiers (`_optimized`, `originals\`) et les clés des réglages ne changent
pas. Ce document reste en français et cite les libellés tels que le code les écrit.

**Key Characteristics:**
- Une fenêtre, quatre zones fixes : entrée en haut, image au centre (trois onglets), réglages à droite, file en bas.
- Plat, en couches de ton (creux, fond, panneau) et en traits de 1 px ; aucune ombre.
- L'accent signale l'action et la sélection ; le vert dit « gagné » ; l'ambre ou le rouge dit « attention ».
- Une seule police, celle du système (Segoe UI Variable) ; les grands chiffres n'apparaissent qu'au bilan.
- Icônes Tabler au trait, teintes dans la couleur du texte.

## Colors

Deux palettes jumelles : chaque rôle existe en Ardoise et en Clair, le code ne change que les valeurs.

### Primary
- **Bleu ciel Ardoise / Bleu Windows Clair** (`*-accent`) : les boutons Optimize et Open folder, la taille, le
  format et l'onglet choisis, la carte au centre, l'interrupteur allumé, le cadre en pointillés de la zone de dépôt
  (avec un voile d'accent à 6 %), les barres de progression, la barre du poids obtenu et les hachures de l'image en
  cours dans Weight, le contour au focus des champs, le curseur d'angle (piste parcourue et poignée), le cadre de
  retouche et le trait de ses poignées.
- **Accent en texte** (`*-accent-texte`) : l'état « en cours » d'une carte. Égal à l'accent en Ardoise, plus foncé
  en Clair (#285fcb) pour être lisible sur le blanc et le creux.

### Secondary
- **Vert du gain** (`*-gain`) : le gain d'une carte finie, de la ligne de chiffres, d'une barre de Weight et du lot
  dans la légende de Weight, la coche et la ligne de gain du bilan. Rien d'autre n'est vert.
- **Ambre / rouge d'alerte** (`*-alerte`) : l'état « error » d'une carte et d'une barre de Weight, l'erreur de la
  ligne de chiffres, le bilan sans image traitée, un fichier qui grossit (« +x% »), le filet gauche de la ligne de
  garde-fou, et le trait et la pastille du rideau de Compare.

### Neutral
- **Creux** (`*-creux`) : le fond du centre, des champs (dont celui de l'angle), de la ligne de garde-fou et de la
  carte choisie.
- **Fond** (`*-fond`) : le fond de la fenêtre.
- **Panneau** (`*-panneau`) : la barre d'entrée, les réglages, la file, le pied, les infobulles, le fond des
  poignées du cadre de retouche.
- **Trait** (`*-trait`) : les bordures de 1 px, le fond des vignettes (avant l'image), la piste de l'interrupteur
  éteint, la piste du curseur d'angle, le bouton désactivé, les barres de défilement (file, Weight), la barre du
  poids d'origine dans Weight.
- **Texte doux** (`*-texte-doux`) : les étiquettes de section (« Max width », « Output »), les poids et états des
  cartes, les messages du pied, les options et onglets non choisis, le texte d'aide des champs, le rond de
  l'interrupteur éteint, le contour des barres d'origine et la légende de Weight, « Angle » et la ligne « Editing
  is off while a batch runs » de la retouche, le curseur d'angle grisé. Au moins 4,8:1 sur le panneau et
  le creux.
- **Texte** (`*-texte`) : le texte et les icônes, les noms de Weight et le poids gagné de sa légende, le pointillé
  de la zone de dépôt au focus clavier.

### Named Rules
**La règle de l'accent qui agit.** L'accent ne se pose que sur une action, une sélection ou une mesure du lot
(progression, poids obtenu), jamais sur un titre ou un ornement.

**La règle du vert qui compte.** Le vert ne dit qu'une chose : du poids gagné. Un fichier qui grossit passe en
couleur d'alerte, jamais en vert.

## Typography

**Body Font:** Segoe UI Variable Text (repli : Segoe UI)

**Character:** la police du système, pour un outil de Windows. La hiérarchie vient du poids et du gris ; la taille
ne grandit qu'au bilan, où le chiffre est le message.

### Hierarchy
- **Body** (400, 13px) : boutons, champs, onglets, noms des cartes, nom de l'image dans la ligne de chiffres (en
  600).
- **Label** (400, 12px, texte doux) : étiquettes de section, pastilles de taille, poids et états des cartes,
  chiffres de l'aperçu, noms, poids et légende de Weight, « Angle » et la ligne d'état de la barre de retouche, messages,
  détail du bilan. Le titre de la file
  (« Queue · 3 images ») est en 600, couleur du texte.
- **Label en gras** (700, 12px) : la taille choisie, l'état d'une carte, le gain d'une barre et du lot dans Weight, les
  étiquettes « Before · 1,277 KB » / « After · 145 KB » de Compare.
- **Action** (700, 13px) : Optimize, Open folder, le format et l'onglet choisis.
- **Dépôt** (700, 15px) : « Drop images or a folder ».
- **Bilan** (700, 30px, puis 700, 16px en vert) : poids avant → après, puis gain en % et en Ko.

### Named Rules
**La règle du gras qui choisit.** Le gras marque ce qui est choisi (taille, format, onglet) ou ce qui lance
l'action.

## Layout

La fenêtre fait 1040 × 700 au départ (860 × 560 au moins). Bandes pleine largeur, séparées par des traits :
1. **Entrée** (marges 12 × 10) : champ des chemins (icône dossiers en tête, `;` entre deux chemins, Entrée pour
   ajouter), Files, Folder (tous deux ouverts dans le dernier dossier choisi), bascule du thème (36 px).
   Glisser-déposer sur toute la fenêtre.
2. **Centre** : la zone de travail s'étire (marges 14) ; de haut en bas, 10 px entre chaque : les trois onglets
   (Preview, Compare, Weight, parts égales sur toute la largeur, 4 px d'écart, visibles dès qu'il y a une image),
   la barre de retouche (dans Preview seulement, quand il y a des images et hors bilan), la vue, puis la ligne de
   chiffres (cachée dans Weight et au bilan). Le panneau des réglages fait 228 px à
   droite. Dans le panneau, de haut en bas : Max width (6 tailles en grille de 2, puis Custom… sur toute la largeur
   et son champ), Format, Output (bouton dossier, « next to (_optimized) » par défaut, et croix pour y revenir),
   Original HD (interrupteur, puis « Kept 7 days » et Open), « Never enlarged · transparency kept · GIF 15 fps » en
   texte doux, la ligne de garde-fou, puis en bas Optimize et sa barre, ou Open folder et Redo à la fin du lot.
3. **File** : titre « Queue · N images », poids, Clear à droite (loin d'Optimize) ; cartes de 206 × 62 en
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
pastilles de taille, les segments et onglets, les vignettes, les boutons sans trait et les étiquettes posées sur
l'image ; 3 px pour les barres de Weight (14 px de haut) ; 2 px pour les barres de progression ; 12 px pour la zone
de dépôt, seule grande forme, en pointillés de 2 px. L'interrupteur est une pilule de 30 × 16, la poignée du
rideau un rond de 26 px. Le curseur d'angle a une piste de 4 px (coins de 2 px) et une poignée ronde de 14 px ;
les poignées du cadre de retouche sont des carrés de 8 px, sans arrondi. La ligne de garde-fou est un bloc creux avec un filet de 3 px à gauche.

## Components

### Buttons
- **Shape :** coins de 6 px, trait de 1 px (2 px pour le primaire).
- **Primaire (Optimize, « Optimize N images », Open folder) :** fond accent, texte sur-accent en gras, pleine
  largeur du panneau, icône teinte en sur-accent. Au focus, contour en couleur du texte. Désactivé : fond trait,
  texte doux. Pendant le lot : « Optimizing · 4 / 7 » grisé, barre de progression dessous.
- **Ordinaire (Files, Folder, Output, Redo, et ceux de la barre de retouche) :** transparent, trait, icône Tabler et texte. Au survol et au
  focus, le trait passe à l'accent.
- **Sans trait (Clear, Open, croix de la sortie) :** texte doux en 12px, fond creux au survol ; nom lisible pour
  les lecteurs d'écran quand il n'y a que l'icône.
- **Thème (soleil/lune) :** bouton ordinaire de 36 px, icône seule.

### Chips
- **Tailles :** six pastilles en grille de deux (« HD  1280 »), celle choisie pleine (accent, gras). Custom…
  est en trait pointillé, plein une fois choisie ; son champ de largeur n'apparaît qu'alors.
- **Format (WebP / Keep) :** deux segments de même largeur ; le choisi en accent et en gras. Les onglets du centre
  reprennent ce style (voir Navigation).
- Au focus clavier, une pastille ou un segment choisi prend un trait de 2 px en couleur du texte.

### Cards / Containers
- **Cartes de la file :** transparentes, trait de 1 px, coins de 6 px, 206 × 62. Vignette 44 × 44 (recadrée au
  centre), nom du fichier gardé, poids (« 1,277 KB · 3440×1440 », puis « 1,277 KB → 145 KB »), état avec petite
  icône : horloge « waiting » (doux), « working » (accent texte, barre qui défile), gain en vert (« −89% »), ou
  « error » (alerte, message en infobulle et en description accessible). La carte au centre prend le fond creux
  et le trait accent ; au focus clavier, un trait de 2 px.
- **File vide :** boîte en trait pointillé, « Added images show up here, with their weight before and after. »

### Inputs / Fields
- **Style :** fond creux, trait, coins de 6 px, marges 6 × 8. Au focus, trait accent ; sélection en accent.
- **Interrupteur (Original HD) :** icône, libellé, pilule à droite : accent et rond sur-accent allumé, piste trait et
  rond texte doux éteint ; anneau accent au focus.
- **Ligne de garde-fou :** fond creux, filet d'alerte à gauche, texte normal en 12px ; elle dit pourquoi Optimiser
  est grisé (largeur invalide, image du lot écrasée, sortie dans le dossier des originaux).
- **Curseur (QSlider, angle) :** piste trait de 4 px, partie parcourue et poignée ronde de 14 px en accent ; grisé,
  poignée et partie parcourue en texte doux ; au focus clavier, un anneau de 2 px en texte clair sur la poignée, sans cadre autour du curseur.
- **Champ numérique (QSpinBox, angle) :** le style des champs en plus serré (marges 4 × 6), sans flèches (clavier
  et molette) ; trait accent au focus, texte doux grisé.

### Barre de retouche
Une ligne entre les onglets et la vue, dans Preview seulement, pour l'image au centre, 6 px entre les éléments.
À gauche : deux boutons ordinaires à icône seule, Tabler `rotate` et `rotate-clockwise` tournées de 180° (pointe
en haut, ↺ et ↻ ; quart de tour, nom accessible et infobulle « Rotate 90° left / right ») ; « Angle » en texte
doux ; le curseur de −179 à 180, de 140 à 374 px selon la place (un degré par pixel au plus large ; flèches 1°, Page 10°, infobulle), et le champ des degrés, 64 px, qui montrent la même rotation totale
(« -6° », en boucle, infobulle « Total rotation: the 90° buttons add to it, or type a value ») ; une
valeur tapée est prise à Entrée. Puis « Reset », bouton à icône seule (`arrow-back-up`, infobulle « Reset rotation
to 0° ») : il remet seulement la rotation à 0, et il est grisé quand elle vaut 0. Puis 8 px et une
ligne en texte doux qui prend la place restante, vide sauf pendant le lot : « Editing is off while a batch runs ».
À droite, le bouton bascule « Crop » (`crop`) / « Full » (`arrows-maximize`), de la largeur du plus long des deux
pour que la barre ne bouge pas ; son infobulle porte l'aide « Drag to crop · Shift: ratio · Alt: from center ».
Crop pose un cadre à 10 % des bords, ou après une rotation libre le plus grand cadre sans coin vide ; il est grisé
si le cadre ferait moins de 8 px. Full retire le cadre ; un nouveau clic sur Crop remet ce cadre. Sans cadre,
glisser sur l'image ne fait rien. Pendant le lot, tout est grisé. Les boutons 90° ajoutent ou retirent un quart de tour au
total, et le curseur suit. Changer la rotation retire le cadre (Crop repart du cadre par défaut). La
retouche reste sur l'image jusqu'à l'export ; si l'image est déjà faite, le pied dit qu'elle comptera au prochain Redo.

### Navigation
- **Onglets du centre (Preview / Compare / Weight) :** les segments du Format, trois parts égales sur toute la
  largeur du centre, au-dessus de la vue, visibles dès qu'il y a une image ; l'onglet ouvert en accent et en gras.
  Au bilan, aucun n'est coché ; un clic sur un onglet ou sur une carte quitte le bilan.
- **La file :** un clic (ou Entrée) sur une carte met son image au centre ; depuis Weight, il ouvre Preview.

### Le centre (composant signature)
- **Zone de dépôt :** rectangle en pointillés d'accent de 2 px, coins de 12 px, voile d'accent à 6 %, icône
  photo-down de 40 px, « Drop images or a folder » et « JPG, PNG, WebP, GIF, BMP, TIFF · click to choose files, or
  paste paths in the bar » en texte doux. Elle est cliquable (main, Entrée ou Espace au clavier) et ouvre le choix
  des fichiers ; au focus clavier, le pointillé passe de l'accent à la couleur du texte.
- **Preview (l'éditeur) :** l'image tournée en direct et ajustée par sa boîte englobante, centrée (jamais agrandie
  au-delà de 2x), puis une ligne sur la même ligne de base : nom (600), taille en pixels avant → après (avec la
  retouche avant le lot : « 3440×1440 · rotated −6° · cropped »), poids avant → après, gain en vert gras.
  « Loading… » le temps de la lecture, faite en fond. Le cadre posé par Crop se tire (Maj garde le rapport, Alt
  part du centre) : trait accent de 2 px, l'extérieur assombri par un noir à 55 % (alpha 140), et quand la
  retouche est possible, quatre poignées carrées de 8 px aux coins, fond panneau, trait accent de 1,5 px. Le
  curseur de la souris dit ce qu'on attrape (croix, déplacement, bord, coin). Un cadre de moins de 8 px de
  l'image est ignoré ; un cadre sur toute l'image n'en est pas un.
- **Compare :** l'original (retouché s'il y a une retouche, en face de l'image obtenue) à gauche du rideau, l'image obtenue à droite, dans le même cadre ajusté (l'image
  obtenue est mise à l'échelle de l'original). Le rideau se tire à la souris (clic ou glisser sur toute la vue,
  curseur de redimensionnement) ou aux flèches gauche / droite, par pas de 5 %. Trait de 2 px qui dépasse l'image
  de 6 px en haut et en bas, pastille ronde de 26 px au milieu, tous deux en couleur d'alerte, icône Tabler
  `arrows-horizontal` de 16 px en sur-accent ; au focus, un anneau de 2 px en couleur du texte autour de la
  pastille. Étiquettes « Before · 1,277 KB » en haut à gauche et « After · 145 KB » en haut à droite, à 8 px des
  coins de l'image : blanc gras 12px sur noir à 60 %, 20 px de haut, coins de 4 px. Image pas encore traitée :
  l'original seul avec « Before », et « optimize it to compare before and after » en texte doux dans la ligne de
  chiffres.
- **Weight :** une ligne de 24 px par image du lot (ou de la file avant le premier lot) : nom élidé au milieu
  (160 px, couleur du texte), barre du poids d'origine (fond trait, contour texte doux de 1 px), barre du poids
  obtenu (accent) par-dessus, hachures d'accent sur 60 % de la barre pour l'image en cours ; barres de 14 px de
  haut, coins de 3 px, à l'échelle de l'image la plus lourde. À droite, sur 70 px : le gain en vert gras (alerte
  gras si l'image grossit), « error » en alerte gras, sinon le poids en texte doux. Légende en texte doux :
  « ■ before ■ after saved so far: X KB » pendant le lot, « saved: » après, « nothing optimized yet » avant, le
  poids gagné en gras couleur du texte, puis le pourcentage du lot en vert gras (« saved: 4,136 KB −97% » ; en
  alerte après « … KB more » si le lot grossit). Le bloc est centré en hauteur ; un long lot défile (barre verticale de
  8 px, stylée comme celle de la file).
- **Bilan :** coche verte de 34 px, « 3,972 KB → 512 KB » en 30px gras, « −87% · 3,460 KB saved » en vert
  (« … KB more » en alerte si le lot grossit), détail en texte doux (images, réduites, erreurs, originaux gardés),
  « Folder: … », puis la liste des erreurs alignée à gauche. Tout en échec : triangle d'alerte, « No image
  processed ».

### Infobulles
Une seule infobulle pour toute l'app : fond panneau, texte normal, trait de 1 px. Les explications vont là, jamais
dans les libellés.

## Do's and Don'ts

### Do:
- **Do** reprendre chaque couleur de `THEMES` dans les deux thèmes, et vérifier un nouveau texte coloré à 4,5:1 au
  moins sur le panneau et sur le creux (en Clair, le creux #e6e6eb est le cas le plus dur).
- **Do** garder des libellés anglais de 1 à 3 mots en casse de phrase (« Open folder », « Original HD ») et mettre
  l'explication dans l'infobulle.
- **Do** prendre les icônes dans Tabler (`src/icons/`, licence MIT) et les teindre par `icon()`.
- **Do** garder Clear loin d'Optimize, et dire dans le pied ce qui a été laissé de côté.

### Don't:
- **Don't** ajouter d'ombre, de dégradé ou de flou : la profondeur vient du ton et du trait.
- **Don't** mettre du vert ailleurs que sur un gain, ni l'accent sur un ornement.
- **Don't** ajouter une deuxième police ; les tailles au-delà de 13 px restent au bilan et à la zone de dépôt.
- **Don't** styler une couleur ailleurs que dans `qss()` et `THEMES` (écarts : l'alignement à gauche du bouton de
  sortie ; la couleur d'état des cartes, de la ligne de chiffres et du bilan, posée par le code selon l'état ; les
  couleurs de la légende de Weight, écrites en HTML dans son texte ; les étiquettes de Compare, blanc #ffffff sur
  noir à 60 % dans `tag()`, et le voile noir à 55 % hors du cadre de retouche, seules couleurs hors `THEMES`, pour
  rester lisibles sur n'importe quelle image).
