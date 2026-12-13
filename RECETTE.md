# Recette finale de la refonte Lemon (application de bureau)

Points à vérifier avant la publication de la version 1.6.0. Ils sont consignés pendant les lots et ne sont pas
corrigés tant qu'une décision n'est pas prise.

## Validations faites par l'utilisateur sur macOS

Le 26 novembre 2026, sur Apple Silicon, avec une compilation de développement (`npm run tauri dev`, commit `5c9de6c`),
l'utilisateur a testé et validé :

- le rendu Lemon ;
- les menus natifs, leur localisation en français, anglais et espagnol, et les raccourcis sur clavier AZERTY ;
- la protection contre les doubles déclenchements ;
- l'édition de texte dans les champs et la gestion des fenêtres ;
- la synchronisation des réglages entre les fenêtres et l'ouverture de l'onglet À propos ;
- le catalogue Google Fonts réel et le téléchargement des familles ;
- l'ouverture du dossier des résultats dans le Finder.

Vérifiés sur macOS Apple Silicon au lot 6C.1 (voir « Lot 6C.1 ») : migration depuis une installation 1.5.5, icônes,
barre de titre intégrée et tailles minimales, échec d'un téléchargement Google Fonts et nouvel essai (après C6-17),
« Rétablir les réglages par défaut », fermeture de la fenêtre principale (après C6-16), Cmd+Q pendant une conversion.
Restent : Mac Intel (non couvert : 6C.4 limité au pipeline 1.5.5) ; pastilles de fichier de l'écran Résultats et
changement de langue pendant une conversion, non établis. Windows 11 client : vérifié au lot 6C.2 (voir « Lot 6C.2 ») ; Linux de bureau : 6C.3.
(Vérification et installation d'une mise à jour : faites au lot 5 en recette native réelle sur macOS Apple Silicon et
Linux AppImage.)

Le 26 novembre 2026, sur Apple Silicon, avec une compilation de développement (commit `a3b6218`, lot 4B),
l'utilisateur a testé et validé dans l'Aperçu avancé :

- les trois modes d'aperçu (Spécimen, Cascade, Paragraphe) ;
- les polices statiques et variables ;
- le panneau de réglages repliable ;
- le défilement de la cascade au pavé tactile et au clavier ;
- les fonds indépendants du thème ;
- le téléchargement réel d'une famille statique depuis Google Fonts ;
- la génération effective des fichiers pour les trois exports d'une police variable (variable complète, cette
  position, toutes les instances).

Le 26 novembre 2026, sur Apple Silicon, avec une compilation de développement (commit `56cc6e9`, lot 4C, dépôt local
synchronisé et intégrité Git vérifiée), l'utilisateur a testé et validé dans le mode Comparer :

- la permutation des colonnes A et B ;
- la conversion réelle de deux positions d'Inter (opsz 14, wght 350 et opsz 14, wght 650) : quatre fichiers WOFF et
  WOFF2 distincts, un CSS conforme avec les deux graisses, des références exactes et `font-display: swap` ;
- le correctif du `DataCloneError`, pour ce scénario.

Défaut relevé à cette occasion : la navigation au clavier entre A et B (flèches) ne fonctionnait qu'après un clic sur
le nom de la police, pas après un clic ailleurs dans la carte. Corrigé au lot 4D (finitions UX/UI avant gel
fonctionnel, voir plus bas), à revérifier sur macOS.

## Contrastes préexistants des thèmes conservés

Mesurés au lot 1 sur les tokens servis (`src/lib/theme/palette.js`) avec des seuils plus stricts que ceux d'origine :
4,5:1 pour un texte, 3:1 pour un contour, un trait ou la pastille d'un interrupteur. Les valeurs de ces thèmes n'ont
pas été modifiées. Lemon passe toutes les paires contrôlées (115) en clair et en sombre.

À faire : vérifier dans l'application si chaque combinaison apparaît réellement, puis décider d'un ajustement.

| Thème | Apparence | Paire | Contraste |
|---|---|---|---|
| Champagne & Encre | clair | contour des contrôles (`borderStrong`) sur zone en creux, sur barre latérale | 2,94 · 2,81 |
| Champagne & Encre | clair | accent (traits) sur zone en creux, sur sélection | 2,89 · 2,69 |
| Champagne & Encre | sombre | texte tertiaire sur sélection et sur badge | 4,02 |
| Champagne & Encre | sombre | pastille d'interrupteur sur l'aplat | 1,80 |
| Navy & Electric Blue | clair | contour des contrôles sur zone en creux, sur barre latérale | 2,90 · 2,79 |
| Navy & Electric Blue | clair | texte tertiaire sur sélection et sur badge | 4,38 |
| Burgundy & Blush | clair | contour des contrôles sur zone en creux, sur barre latérale | 2,91 · 2,79 |
| Burgundy & Blush | sombre | texte tertiaire sur sélection et sur badge | 3,84 |
| Burgundy & Blush | sombre | pastille d'interrupteur sur l'aplat | 1,35 |
| Raspberry & Rose | clair | contour des contrôles sur zone en creux, sur barre latérale | 2,94 · 2,82 |
| Raspberry & Rose | sombre | texte tertiaire sur sélection et sur badge | 4,39 |
| Raspberry & Rose | sombre | pastille d'interrupteur sur l'aplat | 2,52 |
| Plum & Lavender | clair | contour des contrôles sur zone en creux, sur barre latérale | 2,91 · 2,79 |
| Plum & Lavender | sombre | texte tertiaire sur sélection et sur badge | 4,00 |
| Plum & Lavender | sombre | pastille d'interrupteur sur l'aplat | 1,74 |

## Synchronisation native des préférences entre fenêtres

Le lot 1 a été vérifié dans un navigateur, où les fenêtres se synchronisent par `BroadcastChannel` et l'événement
`storage`. Dans l'application, elles passent par les événements Tauri (`fontaine:prefs`, fonctions `broadcast` et
`listenAll` de `src/lib/platform.ts`). Sur l'application compilée, vérifier :

- un changement de thème, d'apparence et de langue dans Réglages, appliqué aussitôt à la fenêtre principale ;
- « Rétablir les réglages par défaut » : Lemon, apparence et langue du système dans les deux fenêtres, options de
  conversion conservées ;
- la fermeture puis la réouverture des Réglages, et une conversion en cours pendant un changement de langue ;
- le test de bout en bout `e2e/run.py` (Linux), qui couvre déjà la synchronisation du thème, de l'apparence et de la langue.

## Vérifications dans les applications natives

À faire sur macOS (WKWebView, Apple Silicon et Intel), Windows 10 et 11 (WebView2) et Linux (WebKitGTK 4.1) :

- contrôle ciblé de non-régression depuis une installation de la 1.5.5 (version interne, jamais publiée ; obligatoire
  sur macOS Apple Silicon, complémentaire ailleurs, lot 6C) : Emerald & Mint devient Lemon, les autres thèmes,
  l'apparence, la langue, les options et le dossier de destination sont conservés ;
- rendu de Lemon en clair et en sombre : filet olive des boutons, interrupteurs, boutons radio, focus clavier,
  et apparence « Système » qui suit le réglage du système ;
- barre de titre intégrée de macOS, polices de l'interface, fenêtre à sa taille minimale (900 × 640) ;
- icônes de l'application (lot 2) : Dock et Finder, barre des tâches et menu Démarrer, lanceurs Linux ; vider le
  cache des icônes si l'ancienne icône persiste ;
- planche des thèmes `design/brand/preview/fontshift-themes.png` à refaire avec `e2e/themes_board.py` : elle montre
  encore Emerald & Mint. Refaite au lot 6A (Lemon par défaut, interface actuelle).

## Écrans harmonisés au lot 3B

Vérifiés dans un navigateur de test, sans réseau ni Tauri. À refaire dans l'application compilée :

- Google Fonts : chargement réel du catalogue, aperçus servis par fonts.googleapis.com (la politique de sécurité
  autorise ce domaine), téléchargement puis ajout à la conversion, échec de téléchargement et nouvel essai. Dans le
  navigateur, le catalogue a été simulé en mémoire avec des familles installées localement ;
- Résultats : « Ouvrir le dossier » et les pastilles de fichier, qui ouvrent l'emplacement du fichier dans le Finder,
  l'Explorateur ou le gestionnaire de fichiers ;
- À propos : vérification et installation d'une mise à jour (faites au lot 5 en recette native réelle sur macOS
  Apple Silicon et Linux AppImage ; restent macOS Intel, Windows et Linux `.deb` et `.rpm`) ;
- fenêtre Réglages à sa taille minimale (520 × 560) avec la barre de titre native.

## Faiblesses préexistantes relevées au lot 3B (corrigées au lot 6A)

- Liste de la conversion : la pastille de fin affiche « ✓ 0 % » sur fond de succès, la coche indiquant que la police
  est convertie et non un gain. Le bilan de la barre d'action et l'écran Résultats restent neutres pour un écart nul.
  Corrigé au lot 6A.
- Coloration du code (`src/lib/css.ts`) : une ligne vide est rendue par une espace. Sans effet sur la copie, qui
  reprend le code d'origine. Corrigé au lot 6A (la copie par sélection ajoutait cette espace).
- Clé de traduction `res.cssFile` inutilisée dans les trois langues. Retirée au lot 6A.

## Menus natifs et raccourcis clavier (lot 4A)

Testé réellement sous Linux (WebKitGTK, X11 virtuel sans gestionnaire de fenêtres), avec l'application compilée en
mode développement (`cargo build`, interface servie par Vite), le clavier et la souris injectés au niveau du système
(XTEST) et l'état lu dans l'interface (WebDriver) :

- barre de menus Fichier, Affichage, Aide de la fenêtre principale, en français, anglais et espagnol, reconstruite au
  changement de langue ; aucune barre de menus dans la fenêtre Réglages ;
- Ctrl+1 à 4 (une seule action par appui, y compris depuis un champ de saisie, sans y insérer de chiffre),
  Ctrl+O (une seule fenêtre de choix, même avec un second appui), Ctrl+virgule (une seule fenêtre Réglages,
  fermeture puis réouverture), Aide › À propos (onglet À propos), Ctrl+Q ;
- « Convertir » désactivé sans police, pendant une conversion et après une conversion terminée, actif quand des
  polices sont prêtes ; Ctrl+Entrée appuyé quatre fois : une seule conversion ; quand la conversion est impossible,
  Ctrl+Entrée ne change pas d'écran (Google Fonts, Aperçu avancé, Résultats) ;
- Ctrl+Q pendant une conversion : l'application se ferme en moins d'une seconde, sans blocage, comme lorsque l'on
  ferme sa fenêtre ;
- Ctrl+A, Ctrl+C, Ctrl+V et Ctrl+X dans un champ, non interceptés par les menus.

Validé ensuite par l'utilisateur sur macOS (Apple Silicon, voir « Validations faites par l'utilisateur sur macOS ») :
menus natifs dans les trois langues, raccourcis sur clavier AZERTY, absence de double déclenchement, édition de
texte, gestion des fenêtres.

Hors de portée de cet environnement ; vérifié depuis en recette native ou restant à vérifier :

- macOS : Mac Intel (non couvert : 6C.4 limité au pipeline 1.5.5) ; le reste est vérifié au lot 6C.1 (voir
  « Lot 6C.1 ») ;
- Windows : vérifié au lot 6C.2 (voir « Lot 6C.2 ») : barre Fichier, Affichage, Aide de la fenêtre principale,
  Quitter, Ctrl+A, C et V dans les champs ; les raccourcis Ctrl+O, Ctrl+Entrée, Ctrl+virgule et Ctrl+1 à 4 ne se
  déclenchaient pas quand le focus était dans la vue WebView2 (D-W1-7) ; depuis `b14f19b`, le gestionnaire clavier de
  l'interface les prend en charge quand la vue a le focus, validé en recette native ciblée ; touche Alt non vérifiée
  séparément ;
- Linux : bureau réel avec gestionnaire de fenêtres (GNOME, KDE), Wayland, clavier AZERTY (Ctrl+1 à 4).

Constats préexistants (non corrigés) :

- sous WebKitGTK, Ctrl+Z n'annule pas la saisie dans un champ. Comportement identique avec la version de référence
  `97120f7`, qui n'a aucun menu ; il ne vient pas du lot 4A ;
- quitter ou fermer la fenêtre pendant une conversion l'interrompt sans demander de confirmation : les fichiers déjà
  écrits restent, le dossier de la conversion est incomplet. C'était déjà le cas en fermant la fenêtre ; sur macOS,
  Cmd+Q et Cmd+W figuraient déjà dans le menu par défaut. Le lot 4A ajoute seulement Ctrl+Q sous Linux et
  « Quitter » sous Windows, qui se comportent de la même façon.

## Aperçu avancé en espace typographique (lot 4B)

Testé réellement dans Chrome (profil de test isolé, interface servie par Vite) : 55 contrôles sur 55.

- polices variable (Inter, axes `opsz` et `wght`, 9 instances) et statiques (Playfair Display SemiBold Italic et Bold) :
  axes et instances pour la variable ; aucun axe, style réel affiché et « Aller à la conversion » pour les statiques ;
- modes Spécimen, Cascade et Paragraphe ; dans chacun, le CSS affiché est identique au style calculé de l'aperçu
  (taille, interligne, interlettrage, graisse, chasse, style, `font-variation-settings`) ; la police d'aperçu est
  déclarée avec ses plages réelles, sans graisse ni italique simulé ;
- axes aux valeurs extrêmes au clavier (Début, Fin), taille au clavier et saisie, interlettrage, interligne,
  réinitialisation (le texte saisi est conservé) ; copie : presse-papiers identique au CSS ;
- texte long et accentué sans débordement horizontal (cascade : voir les finitions ci-dessous) ;
- fonds Clair et Sombre indépendants du thème de l'application ;
- export « Variable complète », « Cette position » (coordonnées des axes seules) et « Toutes les instances » :
  inchangés, la mise en forme de l'aperçu n'y entre jamais ;
- 1280 × 840 et 900 × 640, en français, anglais et espagnol : rien de coupé, barre d'export visible, aucun mot du
  texte par défaut coupé en spécimen ; six thèmes clairs et sombres sans violation axe ; mouvements réduits.

Finitions, contrôles ciblés dans Chrome : 25 sur 25.

- 900 × 640 : les réglages se replient par un bouton placé à côté des modes (l'aperçu passe de 344 à 616 px de
  large) ; Entrée et Espace replient et déplient, le focus reste sur le bouton ; repliés, ils sortent de l'ordre de
  tabulation ; barre d'export visible, aucun défilement horizontal de la fenêtre, en français, anglais et espagnol ;
  à 1280 × 840, le bouton n'existe pas et les réglages restent affichés, même repliés auparavant ;
- cascade : neuf tailles réelles, lignes entières, défilement horizontal limité à la cascade (zone focusable,
  flèches, Début et Fin sans faire défiler la page), tailles toujours visibles à gauche sur le fond de l'aperçu ;
- CSS : en Paragraphe, `max-width: 68ch` et les marges des paragraphes (`p { margin: 0; }`,
  `p + p { margin-top: 0.9em; }`) correspondent au rendu ; en Cascade, aucune déclaration `font-size` unique, les
  neuf tailles sont listées en commentaire ; copie identique ;
- Google Fonts ouvert depuis l'Aperçu avancé : « Variables uniquement » n'est plus imposé ; le choix de
  l'utilisateur est conservé ; une famille statique téléchargée revient dans l'Aperçu avancé avec son style réel
  (catalogue et téléchargement simulés : Google n'est pas joignable depuis cet environnement) ;
- axe sans violation à 900 × 640, réglages dépliés et repliés, trois modes, Lemon clair et sombre.

Testé réellement sous Linux natif (WebKitGTK, mode développement, clavier injecté par XTEST) : 9 contrôles sur 9
(police d'aperçu chargée avec ses plages, CSS identique au rendu dans les trois modes, curseurs et champ de taille au
clavier, copie acceptée, police statique italique, fond clair dans l'application sombre, cascade parcourue au
clavier avec Début et Fin).

Validé ensuite par l'utilisateur sur macOS (Apple Silicon, commit `a3b6218`, voir « Validations faites par
l'utilisateur sur macOS ») : trois modes, polices statiques et variables, panneau repliable, défilement de la cascade
au pavé tactile et au clavier, fonds indépendants, téléchargement réel d'une famille statique depuis Google Fonts,
fichiers générés pour les trois exports d'une police variable.

Restent à vérifier sur macOS : curseurs des réglages au clavier, champ de taille (flèches du champ numérique), copie
du CSS puis collage dans un autre logiciel, défilement de la cascade à la souris, Mac Intel. Windows (WebView2) et un
bureau Linux réel : tous les points ci-dessus.

## Mode Comparer de l'Aperçu avancé (lot 4C)

Testé réellement dans Chrome (profil de test isolé, interface servie par Vite) : 64 contrôles sur 64.

- une variable et une statique, deux statiques (Playfair Display Bold et SemiBold Italic), deux positions d'une même
  variable (Inter Light et Black, puis axes modifiés d'un côté sans effet de l'autre) ; chaque colonne dans le style
  réel de sa police, sans graisse ni italique simulé ;
- colonnes par défaut : A reprend la police en cours et sa position, B une autre police ;
- permutation : polices et positions échangées, la colonne active suit sa police, CSS inchangé ;
- réglages communs (texte, taille, interlettrage, interligne, fond) appliqués aux deux colonnes ; réglages des modes
  Spécimen, Cascade et Paragraphe intacts après la comparaison ; « Réinitialiser » limité au mode Comparer ;
- CSS de la colonne active identique au rendu et copié à l'identique ; exports « Variable complète », « Cette
  position » (coordonnées des axes seules) et « Toutes les instances » sur la police de la colonne active, nommée
  dans la barre ; colonne statique active : « Aller à la conversion » ;
- navigation entre les quatre modes au clavier ; colonne active au clavier (flèches), sélecteurs de police au
  clavier ; contour de focus sur chaque arrêt ;
- police retirée de la session : police d'aperçu libérée, colonne reprise ;
- 1280 × 840 (colonnes côte à côte) et 900 × 640 (empilées réglages dépliés, côte à côte réglages repliés), en
  français, anglais et espagnol : quatre onglets sur une ligne, rien de coupé, barre d'export visible, aucun
  défilement horizontal ; autres modes à 900 × 640 revérifiés (disposition des onglets modifiée par ce lot) ;
- six thèmes clairs et sombres et trois fonds de l'aperçu sans violation axe ; mouvements réduits.

Testé réellement sous Linux natif (WebKitGTK, mode développement, clavier injecté par XTEST) : 3 contrôles sur 3
(colonnes côte à côte et CSS de la colonne active exact, colonne active à la flèche droite, permutation).

À vérifier sur macOS, Windows et un bureau Linux réel : mode Comparer avec deux polices statiques, une statique et
une variable, deux positions d'une même variable ; permutation ; colonne active au clavier ; export de la colonne
active ; fenêtre de 900 × 640, réglages dépliés et repliés.

Finitions du lot 4C, contrôles ciblés dans Chrome : 17 sur 17.

- deux statiques d'une même famille : sélecteurs A et B sur la hauteur d'une ligne (44 px), famille puis style réel
  (« Playfair Display », « Bold · 700 » ; « SemiBold Italic · 600 »), nom accessible complet, rien de tronqué, à
  900 × 640 et 1280 × 840 ; listes : « Inter — Variable », « Playfair Display — Bold », « Playfair Display — SemiBold
  Italic », avec le fichier et les axes ou la graisse ; colonnes, titre du CSS et barre d'export nomment le style ;
- une entrée par fichier dans les sélecteurs, même après des ajouts à la conversion (copies du même fichier) ;
- une seule variable sans instance nommée : A et B en position libre, indépendantes, « 0 instance » désactivé ;
- une seule statique : A et B sur la même police, permutation et réinitialisation sans erreur ;
- dernière police retirée en mode Comparer : écran vide, colonnes vidées, polices d'aperçu libérées ; une police
  ajoutée ensuite reprend dans A et B ;
- quatre positions d'une même variable ajoutées depuis A puis B (Light, Black, wght 350, wght 650) : quatre éléments
  distincts dans la conversion, aucun fusionné ni écrasé ; le moteur, appelé avec ces quatre positions en objets
  simples, produit huit fichiers distincts (Inter-Light, Inter-Black, Inter-opsz14wght350, Inter-opsz14wght650, en
  WOFF2 et WOFF) ; à l'écriture, l'application native ne remplace jamais un fichier existant (suffixe « (2) »).

Défaut préexistant corrigé au lot 4C : la conversion d'un export « Cette position » échouait (« La conversion a
échoué ») sous Chromium (moteur de WebView2 sous Windows) et sous WebKitGTK (Linux), constaté sur `a3b6218` comme
pendant le lot 4C ; le code concerné date de la version 1.2. La position, rangée dans la session réactive, était un
objet observé par Svelte (proxy) que le navigateur refuse de transmettre au moteur (`DataCloneError`). `jobsFor`
transmet désormais une copie simple (`$state.snapshot`). Sur macOS, l'utilisateur avait validé ces exports au lot 4B.

Contrôles du correctif, dans un dossier de destination de test isolé :

- Chrome (6 sur 6) : `jobsFor` produit une copie transmissible aux valeurs exactes (opsz 20,25 et wght 487,375
  conservés) ; quatre positions ajoutées depuis A puis B (Light, Black, wght 350, wght 650) envoyées au moteur sans
  proxy, converties en huit fichiers (quatre WOFF2, quatre WOFF), statiques, graisses 300, 350, 650 et 900, contours
  identiques aux instances calculées avec FontTools 4.62.1 aux mêmes coordonnées (témoin : une autre position
  diffère) ; CSS : quatre @font-face, chaque fichier référencé une fois avec sa graisse ; non-régression « Variable
  complète », « Toutes les instances » et Playfair Display Bold statique (22 fichiers, CSS cohérent) ;
- application native sous Linux (4 sur 4) : mêmes quatre positions converties, mêmes huit fichiers et même CSS ;
  « Reconvertir » vers la même destination écrit dans un nouveau dossier « Inter (2) », le premier reste intact
  (empreintes identiques) ; non-régression identique à Chrome.

Validé ensuite par l'utilisateur sur macOS (Apple Silicon, commit `56cc6e9`, voir « Validations faites par
l'utilisateur sur macOS ») : permutation A/B ; conversion réelle d'Inter opsz 14 wght 350 et opsz 14 wght 650 (quatre
fichiers distincts, CSS conforme) ; correctif du `DataCloneError` pour ce scénario.

Restent à vérifier sur macOS : colonne active au clavier après un clic ailleurs que sur le nom de la police (défaut
relevé, corrigé dans les finitions), mode Comparer avec deux polices statiques et avec une statique et une variable,
export de la colonne active depuis B, « Reconvertir » vers la même destination, fenêtre de 900 × 640 réglages dépliés
et repliés, Mac Intel. Windows (WebView2) et un bureau Linux réel : tous les points ci-dessus.

## Lot 4D : finitions UX/UI avant gel fonctionnel

Direction artistique validée par l'utilisateur : sobriété d'Apple au repos, dynamisme de Figma dans l'interaction.
Logo, palettes, typographie, dimensions et architecture des écrans conservés ; moteur Python et menus natifs inchangés.

Validé par l'utilisateur le 26 novembre 2026, sur les captures, les journaux de contrôle et le diff (pas encore en
natif sur macOS) : focus clavier (anneau, halo, couleurs d'accent), six thèmes clairs et sombres (Burgundy clair
conservé en l'état), boutons, champs et curseurs, fonds identiques des cartes A/B, distinction sélection et focus,
option font-display, compatibilité WebKit sur la base des contrôles disponibles. Aucune nouvelle retouche graphique.

Recette native macOS du lot 4D faite par l'utilisateur sur Apple Silicon, après synchronisation du dépôt (HEAD
`80841e6`, 29 commits, `main` en avance de 8 commits sur `origin/main`, arbre de travail propre, `git fsck --full
--strict` sans erreur) : globalement concluante, avec cinq remarques chromatiques (carte active du Comparer et barres
de progression en Lemon clair, navigation active en Burgundy clair, accents de Burgundy sombre et de Plum sombre),
traitées au lot 4E.

Arbitrages validés par l'utilisateur (première passe) : liseré olive à 28 % du bouton Lemon clair ; choix retenus avec
liseré de 1 px, fond de sélection, coche et couleur d'accent ; curseurs personnalisés au clavier natif ; option CSS et
font-display figées au lancement ; suppression de `color-mix()` et génération centralisée des tokens. Champs de
saisie : filet ≥ 3:1 quand la bordure les identifie (appliqué dans la seconde passe, ci-dessous).

### Design à plat (première passe)

- boutons principaux sur l'aplat d'accent sans contour lourd (le filet olive de Lemon clair devient un liseré à 28 %),
  appui par un aplat légèrement plus foncé au lieu d'une ombre intérieure ; boutons secondaires sur un fond neutre
  subtil, sans contour ; boutons discrets (icônes, « Reconvertir ») sans fond ni contour au repos ;
- choix à bascule (formats, styles, segments, instances, catégories) sur fond neutre sans contour ; choix retenus :
  fond de sélection, texte d'accent, liseré d'accent d'un pixel, et coche pour les formats et les styles ;
- sélecteurs (listes, dossier de destination) : filet fin et discret (`controlLine`, environ 2:1), la valeur et le
  chevron ou l'icône les identifient ; menus, bulles d'aide et notifications cernés du filet clair ; interrupteur
  éteint sur un rail neutre sans contour ; zone de dépôt en pointillé d'un pixel ;
- épaisseurs régulières : plus aucun filet de 1,5 px (rendu irrégulier sur écran standard), 1 px partout et 2 px pour
  les sélections fortes (thème choisi, colonne active) ;
- curseurs : apparence propre au lieu du contrôle natif de chaque système (rail neutre, partie parcourue en accent,
  pastille claire), identique sous WebKit (macOS, Linux) et Chromium (WebView2), clavier natif.

Tokens dérivés (`src/lib/theme/palette.js`, `tokens.css` régénéré) : `fill`, `fillHover`, `fillActive`, `track`,
`controlLine`, `accentEdgeSoft`, `thumb`, en couleurs calculées (pas de `color-mix()`, absent de WebKit avant
Safari 16.2 alors que l'application accepte macOS 13.0).

### Focus clavier, champs, curseurs et cartes A/B (seconde passe)

- Focus clavier centralisé (`src/app.css`, couche de base) : écart de 2 px à la couleur du fond où le composant est
  posé, bande de 2 px à l'accent vif du thème (`focusRing` : Lemon #D5F855, or #DDB66E, bleu électrique #3B82F6, blush
  #F3D5D8, rose #F472B6, lavande #C4B5FD), filet extérieur de 1 px (`focusEdge`) et halo doux (`focusHalo`). En
  sombre, filet et bande sont de la même couleur (anneau de 3 px). En clair, quand la bande ne se détache pas assez
  des fonds, le filet prend la couleur de focus contrastée du thème (olive pour Lemon, encre dorée pour Champagne,
  bordeaux, framboise, violet) : l'indicateur ne repose jamais sur le halo seul. Navy clair : bleu électrique ≥ 3:1,
  anneau plein.
- Dessiné en ombres portées : il suit le rayon du composant, ne déplace rien, apparaît sans transition ; chaque
  composant compose sa propre ombre (`--sh-own` : filet, sélection) avec celle du focus (`--sh-focus`), déclarées sur
  chaque élément pour ne pas se transmettre aux enfants. Contour transparent conservé pour le mode de contraste
  élevé de Windows. Éléments atteints au clavier dans une zone qui défile : arrêt à 12 px du bord. Cas particuliers :
  champ entier pour la saisie, rail de l'interrupteur, pastille du curseur, carte A/B, zone de code des Résultats
  (anneau intérieur, la zone étant rognée par sa carte). Onglets : rayon complet pour un anneau régulier.
- Champs de saisie (jeu personnalisé, texte d'aperçu, taille, recherche) : filet `fieldLine` ≥ 3:1 contre leur fond,
  calculé par thème (le plus discret de la rampe filet discret → contour fort → texte secondaire).
- Curseurs : pastille blanche cernée de `fieldLine` en clair ; en sombre, pastille claire détachée de la partie
  parcourue par un liseré à la couleur de la surface (`thumbRing`) ; halo neutre au survol ; anneau du système au
  focus.
- Comparer : les cartes A et B gardent le fond de l'aperçu (plus de teinte sur la carte active) ; sélection = filet de
  2 px, pastille et « active » ; anneau de focus seulement à l'arrivée au clavier (Tab, flèches, Début, Fin), jamais
  après un clic. L'heuristique `:focus-visible` diffère selon les moteurs (WebKitGTK ne l'applique pas aux flèches
  après un clic, ou l'applique au clic qui suit un usage du clavier) : l'interface suit elle-même l'origine du focus.

### Option font-display

Sélecteur « Affichage au chargement » sous « Générer le CSS @font-face », visible seulement si le CSS est généré ;
swap (par défaut, recommandé), auto, block, fallback, optional, avec une aide en français, anglais et espagnol.
Enregistrée avec les options existantes (réglages antérieurs ou valeur inconnue : swap). La valeur et l'option CSS
sont figées au lancement : toutes les règles @font-face de la conversion utilisent la même valeur, et le CSS
enregistré, affiché et copié est identique. Polices et moteur Python inchangés. Validée par l'utilisateur.

Constat (préexistant, non modifié) : formats, styles et jeu de caractères sont lus police par police pendant la
conversion et restent modifiables à l'écran ; un changement en cours s'applique aux polices suivantes. Retenu pour le
lot 4E (instantané de toutes les options au lancement, contrôles désactivés pendant la conversion) ; voir
`audit-transfonter.md` et `ROADMAP.md`. Corrigé au lot 4E (ci-dessous).

### Contrôles réalisés dans Chrome (profil de test isolé, interface servie par Vite)

Première passe :

- Comparer (10 sur 10) : clic dans l'aperçu, la légende ou la marge d'une carte puis flèches, Début, Fin ; sélection de
  texte dans l'aperçu toujours possible ; Tab jusqu'aux colonnes ; carte active sur 36 combinaisons ;
- états des contrôles (12 sur 12, Lemon clair et sombre) : repos, survol, appui, sélection, désactivé ; aucune ombre
  intérieure ; aucune épaisseur fractionnaire ; 900 × 640 sans défilement horizontal parasite ;
- contours visibles, Lemon clair, avant → après : Conversion 27 → 14 (dont sombres ≥ 2,5:1 : 20 → 0), Google Fonts
  18 → 9 (14 → 0), Aperçu 20 → 9 (17 → 0), Comparer 24 → 16 (21 → 1, la carte active), Résultats 15 → 7 (9 → 0) ;
- font-display (15 sur 15) : réglages antérieurs et valeur inconnue → swap ; choix enregistré et repris ; sélecteur
  masqué sans CSS ; clavier ; aide en trois langues ; conversions réelles (Inter variable et Playfair Display Bold,
  WOFF2 et WOFF) avec les cinq valeurs : deux @font-face par CSS, la valeur dans chacune, CSS enregistré = affiché =
  copié ; polices identiques d'une valeur à l'autre (hors date du fichier) ; valeur changée pendant la conversion
  sans effet ; CSS désactivé : aucun fichier CSS, mêmes quatre polices ;
- axe (WCAG 2.1 A et AA) : 140 analyses (cinq écrans, six thèmes clairs et sombres, trois fonds de l'aperçu, Lemon
  à 900 × 640, Réglages et À propos) : aucune violation nouvelle. Non relancé à la seconde passe (couleurs de texte et
  contenus inchangés ; les contrastes nouveaux sont mesurés ci-dessous).

Seconde passe (11 sur 11) :

- contrastes des tokens servis : filet extérieur du focus ≥ 3:1 contre les sept fonds de chaque thème (12 jeux,
  minimum 3,33) et contre les fonds Clair et Sombre de l'aperçu (3,68 et 5,22) ; curseurs : pastille ≥ 3:1 (3,08),
  partie parcourue ≥ 3:1 (3,21) ; champs de saisie ≥ 3:1 dans le DOM, 12 jeux (3,08) ;
- parcours au Tab, Lemon clair et sombre, cinq écrans à 1280 × 840 et 900 × 640, Réglages à 760 × 800 et
  520 × 560 : 592 arrêts, anneau présent sur chacun (y compris champ, interrupteur, curseur, carte A/B, zone de code),
  jamais rogné, sans transition, aucune boîte déplacée ; anglais et espagnol à 900 × 640 (Conversion, Aperçu,
  Comparer) : 168 arrêts, même résultat ;
- anneau mesuré sur les pixels (six thèmes, clair et sombre ; choix, bouton principal, liste, navigation, champ :
  60 mesures) : bande et filet de même épaisseur sur les quatre côtés au pixel réel près, anneau à 5 px du composant ;
- cartes A/B (36 combinaisons : six thèmes, clair et sombre, trois fonds) : même fond, en style calculé et en pixels ;
  sélection au clic sans anneau, anneau ajouté au clavier ;
- mouvements réduits : focus sans transition ni animation.

### Contrôles réalisés sous Linux natif (WebKitGTK, mode développement, souris et clavier par XTEST)

- Première passe (5 sur 5) : font-display optional écrit sur le disque et affiché à l'identique ; CSS désactivé :
  nouveau dossier « (2) » sans CSS, mêmes polices ; clic réel dans une carte puis flèches ; curseurs sans apparence
  native.
- Seconde passe (3 sur 3) : Tab réel jusqu'aux formats, à la liste et au bouton principal : anneau du système ; champ
  de saisie au clavier ; Comparer : cartes au même fond, clic réel = sélection sans anneau, flèche réelle = anneau.

### Restent à vérifier

Recette native macOS du lot 4D faite sur Apple Silicon (globalement concluante, voir plus haut). Restent :

- macOS (WKWebView, Intel ; Apple Silicon pour les points non couverts par la recette) : anneau de focus sur tous les composants en Lemon clair et sombre et dans
  un autre thème ; clic dans une carte A ou B puis flèches, Tab jusqu'aux colonnes ; rendu des curseurs, des champs et
  des boutons ; Réglages ; option font-display et conversion réelle ; macOS 13.0–13.1 si disponible (WebKit sans
  `color-mix()`).
- Windows (WebView2) : mêmes points, plus le mode de contraste élevé (contour de focus du système).
- Un bureau Linux réel : mêmes points.

## Lot 4E : dernière intervention fonctionnelle avant le gel de la version 1.6.0

Lot autorisé après la recette native macOS du lot 4D. Moteur Python, dépendances, version, menus natifs, logo et
typographie inchangés.

Validé par l'utilisateur le 26 novembre 2026, sur les captures, le diff et les journaux de contrôle (pas encore en
natif sur macOS) : carte active du Comparer et progression en Lemon clair, sélection blush de Burgundy clair
(navigation, formats et styles), Burgundy sombre #FF9EB0, Plum sombre #C49AFF, chemin CSS personnalisable,
réinitialisation des options, instantané des paramètres et du plan de conversion, désactivation des contrôles pendant
la conversion, références CSS des fichiers homonymes. Principe des deux règles @font-face et du descripteur
`font-variation-settings: "ital" 1` validé, sous réserve de la recette Safari (ci-dessous). Correctif EOT autorisé
ensuite et réalisé (ci-dessous). Aucune nouvelle retouche graphique.

### Retouches chromatiques (remarques de la recette macOS du lot 4D)

Dans les tokens centralisés (`src/lib/theme/palette.js`, `design/brand/source/themes_build.py`, `tokens.css`
régénéré) ; autres thèmes et modes inchangés (comparaison des tokens servis, 12 jeux).

- Lemon clair, carte active du Comparer : aplat Lemon #D5F855 de 2 px, bordé d'un filet olive d'un pixel vers
  l'extérieur (contraste) ; l'olive ne domine plus. Règle générale : filet de 2 px à l'aplat d'accent quand il se
  détache du fond (≥ 3:1), sinon aplat bordé du filet contrasté (`Variables.svelte`, `--st-sel`). Focus clavier
  inchangé (écart, anneau, filet, halo à l'extérieur de la carte), distinct de la sélection.
- Lemon clair, barres de progression (liste et pied) : aplat Lemon pur ; filet de tête olive d'un pixel
  (`progressEdge`, transparent dans les autres thèmes), qui marque l'avancement sans liseré autour de la barre.
- Burgundy clair : élément actif de la navigation en blush #F3D5D8 (avant #FBF2F1, contraste avec la barre latérale
  1,02 → 1,21:1) ; texte principal sur l'élément actif 11,89:1, secondaire 5,51:1. La teinte de sélection étant
  commune, choix retenus (formats, styles) et police sélectionnée de la liste prennent la même teinte.
- Burgundy sombre : accent #FF9EB0 (avant #F3D5D8), survol #FEB9C4, teintes de sélection recalculées ; texte du
  bouton principal 10,07:1, accent sur la surface 8,86:1.
- Plum sombre : accent #C49AFF (avant #C4B5FD), survol #CFB1FC ; texte du bouton principal 8,79:1, accent sur la
  surface 7,70:1.
- Focus : en sombre, l'anneau prend l'accent du mode (identique à l'accent du trio pour les quatre autres thèmes,
  plus vif pour Burgundy et Plum) ; contraste minimal de l'anneau contre les fonds : 8,08:1 et 7,01:1. Formules,
  épaisseurs, écart et halo inchangés.

### Chemin CSS des polices

- Champ « Chemin CSS des polices » sous « Affichage au chargement », visible seulement si le CSS est généré ; aide et
  libellés en français, anglais et espagnol ; aperçu discret d'une adresse générée (« Exemple : ./police.woff2 », avec
  la première police de la liste et le premier format choisi).
- Défaut `./` (CSS identique octet pour octet à celui de `80841e6`) ; champ vide → `./`. Chemins relatifs (`./`,
  `fonts/`, `../fonts/`) ou depuis la racine du site (`/assets/fonts/`) ; « \ » → « / », barres doublées réduites,
  barre finale ajoutée.
- Refusés, avec un motif affiché pendant la saisie (`aria-invalid`, bordure d'erreur) : protocoles et adresses
  complètes (`https:`, `data:`, `javascript:`, `file:`, `//…`, `C:\…`), caractères de contrôle, guillemets doubles,
  accent grave, `? # < > { } ; *`, `url(`, `%` qui n'introduit pas un octet encodé, plus de 200 caractères. Une
  valeur refusée n'est jamais enregistrée : à la validation, le champ reprend la valeur en vigueur et l'indique.
- Adresse = chemin + nom réellement écrit (fichiers renommés « (2) » compris), entre guillemets échappés ; `%`, `#` et
  `?` du nom encodés ; espaces, parenthèses et lettres accentuées conservés. EOT inchangé (`src` seul, puis
  `?#iefix`). CSS enregistré, affiché et copié identique.
- Valeur mémorisée avec les options ; réglages antérieurs (sans chemin) ou valeur invalide enregistrée → `./` ;
  figée au lancement de la conversion.
- Règles regroupées par police d'origine : deux fichiers homonymes renommés « (2) » à l'écriture gardent chacun leur
  règle (auparavant, une seule règle citait le second fichier).

### Réinitialiser les options

Bouton discret « Réinitialiser les options » (composant `Button` existant, style discret) sous Destination : formats
(WOFF2 et WOFF), styles (Variable), jeu de caractères (complet), texte personnalisé, génération du CSS, font-display
(swap) et chemin (`./`) reprennent leurs valeurs par défaut, enregistrées. Polices chargées, positions ajoutées,
destination, thème, apparence, langue et résultats précédents inchangés. Désactivé quand les options sont déjà par
défaut et pendant une conversion.

### Paramètres figés au lancement

Corrige le constat du lot 4D. Au lancement, un instantané simple et sérialisable (formats, styles, jeu de
caractères, texte personnalisé, CSS, font-display, chemin, destination) et le plan complet des travaux du moteur
(positions et instances comprises, fusions) sont calculés une fois ; chaque police de la conversion les utilise.
Pendant la conversion, styles, formats, listes, texte personnalisé, interrupteur CSS, chemin, destination,
réinitialisation, « Tout supprimer » et le retrait d'une police sont désactivés (les actions de la session refusent
aussi toute modification) ; Annuler, la navigation entre les écrans et l'aperçu restent disponibles. Après une
réussite, une erreur (police en échec ou erreur inattendue) ou une annulation, la conversion n'est jamais laissée « en
cours » : contrôles réactivés. Messages au moteur sans proxy Svelte.

### Polices variables à axe ital

Métadonnées suffisantes côté interface (axes lus par le moteur à l'ouverture ; le fichier variable produit garde ses
axes) : aucune modification du moteur. Pour un fichier variable dont la police d'origine a un axe `ital` couvrant 0
à 1, deux règles sur les mêmes fichiers : droite (`font-style: normal` explicite) et italique (`font-style: italic`,
`font-variation-settings: "ital" 1`), plages de graisse et de largeur conservées. Fusions, axe `slnt` (oblique en
plage), italiques statiques et autres polices : règles inchangées.

Rendu mesuré au pixel (police de test à axe ital dont l'italique est plus étroit de 15 %, `<em>` et `<i>` comparés à
« ital 1 » posé à la main) :

| CSS | Chrome 153 | WebKitGTK (application) |
|---|---|---|
| une règle (avant) | dessin droit incliné par simulation | axe ital et inclinaison simulée cumulés |
| deux règles sans `font-variation-settings` | texte droit | vraie variation |
| deux règles avec `"ital" 1` (retenu) | vraie variation, identique au pixel | vraie variation, identique au pixel |

### Contrôles réalisés dans Chrome (profil de test isolé, interface servie par Vite ; référence `80841e6` servie à part)

56 sur 56 :

- normalisation (38 chemins acceptés ou refusés avec le bon motif), adresses de noms particuliers, EOT, échappements ;
- champ (12) : défaut, aperçu, visibilité, saisie normalisée et enregistrée, refus avec explication, champ vidé,
  mémorisation, réglages antérieurs et invalides ;
- conversions (15) : défaut et cinq formats (EOT compris) identiques octet pour octet à `80841e6` (CSS et polices) ;
  `../fonts/`, `/assets/fonts/`, `fonts/`, `./` avec cinq formats et un nom avec espaces, parenthèses, é, % et # :
  une adresse par fichier écrit, CSS enregistré = affiché = copié ; sites servis en HTTP : toutes les adresses
  répondent, les règles se chargent (sauf la règle EOT seule, avant le correctif EOT ci-dessous) ;
- fiabilité (14) : contrôles désactivés pendant la conversion ; options, chemin, destination et positions modifiés en
  cours de route sans effet (mêmes fichiers et même CSS qu'avec les paramètres du lancement) ; position exportée ;
  réactivation après réussite, échec d'une police, erreur inattendue et annulation ; réinitialisation ;
- axe ital (6) : deux règles, non-régression slnt, italique statique, polices produites identiques, nombre de règles
  des Résultats, rendu réel ;
- mise en page (6) : 1280 × 840 et 900 × 640, français, anglais, espagnol, avec et sans message d'erreur ;
- axe (WCAG 2.1 A et AA) : Conversion (avec et sans erreur de chemin) et Comparer, Lemon clair, Burgundy clair et
  sombre, Plum sombre, avant et après : aucune violation ;
- contrastes : 124 contrôles de `themes_build.py` réussis, tokens identiques à `palette.js`.

### Contrôles réalisés sous Linux natif (WebKitGTK, application de développement)

8 sur 8 : chemin saisi au clavier et aperçu ; adresse complète refusée ; contrôles désactivés pendant la
conversion ; CSS écrit sur le disque = CSS des résultats = CSS affiché, valeurs du lancement ; fichiers renommés
« (2) » cités sous leur nom réel, chacun dans sa règle ; nom avec caractères particuliers ; rendu de l'axe ital avec
le CSS et le WOFF2 écrits par l'application.

### Correctif EOT des polices variables (générateur CSS seul)

Défaut préexistant (code de `80841e6`) : avec EOT et une police variable, le moteur produit un EOT statique (instance
par défaut, « Famille-Regular.eot »), décrit jusqu'ici par une règle à part, sans autre format. Dans Chrome, cette
règle masquait la police variable à sa graisse (400) : règle choisie, chargement impossible, police de secours.
WebKitGTK retombait sur la police variable.

Correction dans `faceRules` (`src/lib/css.ts`) : l'EOT statique est rangé dans la règle de la police variable de même
origine, en tête (`src` seul, puis `?#iefix`), comme pour une police statique ; les navigateurs actuels l'ignorent et
chargent les formats modernes, plages de graisse et de largeur conservées. Inchangés : polices statiques (EOT
compris), conversion en EOT seul (aucune police variable : l'EOT garde sa règle), chemins CSS, noms réellement écrits.
Police à axe ital : l'EOT (instance droite) reste dans la règle droite.

Particularité : dans la règle, l'EOT statique figure parmi les sources d'une règle qui porte les plages de la police
variable. Seul Internet Explorer lit l'EOT ; il ne comprend pas les plages (syntaxe de CSS Fonts 4) et le traite en
graisse normale, comme l'ancienne règle à part. Les solutions qui gardent une règle séparée reposent sur un
départage non spécifié entre règles de plages différentes, ou retirent la ligne `src` destinée au mode de
compatibilité d'IE 9.

Contrôles (Chrome, 19 sur 19 ; Linux natif, 4 sur 4) :

- WOFF2 + WOFF, WOFF2 seul, WOFF seul, EOT seul : CSS identique octet pour octet à `80841e6` ; polices identiques ;
- WOFF2 + WOFF + EOT et cinq formats : plus aucune règle EOT seule ; EOT de chaque police variable en tête de sa
  règle ; règle de la police statique identique à `80841e6` ; chaque fichier écrit cité une fois sous son nom réel ;
  CSS enregistré = affiché = copié ; chemin `../fonts/` appliqué à toutes les adresses, EOT compris ;
- rendu servi en HTTP, Inter variable 300, 400 et 700 et Playfair Display variable 400 et 700, comparé au pixel à
  une référence sans EOT : identique dans Chrome et dans WebKitGTK (CSS corrigé et CSS écrit par l'application),
  aucune police en erreur ni de secours ; témoin `80841e6` dans Chrome : graisse 400 en police de secours ;
- application sous Linux : conversion réelle WOFF2 + WOFF + EOT avec `../fonts/`, CSS écrit = résultats = affiché.

### Axe ital et Safari

`font-variation-settings` dans `@font-face` : pris en charge par Chromium depuis la version 140 et par Firefox depuis
la version 62 ; non pris en charge par Safari d'après les données de compatibilité (la propriété du même nom,
appliquée aux éléments, l'est). WebKitGTK ignore aussi le descripteur mais règle de lui-même l'axe ital d'une règle
italique ; WebKitGTK n'est pas Safari : le comportement de Safari reste à constater. Avec un Chromium antérieur à 140,
un texte en italique resterait droit. Firefox non vérifié ici (non installé).

Fichiers de recette fournis hors du dépôt (page HTML autonome, police de test « Recette Ital » sous licence OFL,
axes wght 400–700 et ital 0–1, CSS produit par Fontshift) : droit, `<em>`, `<i>` et vraie variation `ital 1` sur
l'élément, aux graisses 400, 550 et 700, largeurs mesurées et superpositions. Résultats sous Linux : Chrome 153 et
WebKitGTK, vraie variation aux trois graisses. Aucun mécanisme de compatibilité supplémentaire sans autorisation.

Recette faite par l'utilisateur sur macOS avec cette page, dans Safari, Chrome et Firefox (versions des navigateurs
non relevées), aux graisses 400, 550 et 700 : chasses identiques à la référence et superpositions visuellement
uniformes dans les trois navigateurs.

### Recette native macOS du lot 4E

Faite par l'utilisateur après synchronisation (HEAD `d52e455`, 30 commits, `main` en avance de 9 commits sur
`origin/main`, arbre de travail propre, intégrité Git vérifiée) : tous les tests de la recette native macOS validés.
Lot 4E validé définitivement ; gel fonctionnel de la version 1.6.0 prononcé (seuls le lot 5, mises à jour
automatiques, et les points « Avant publication » de `ROADMAP.md` restent ouverts).

### Restent à vérifier

- Windows (WebView2) et un bureau Linux réel : retouches chromatiques, champ du chemin, réinitialisation, contrôles
  désactivés pendant une conversion réelle, fichiers renommés, EOT d'une police variable.

## Lot 5 : mises à jour (validé, commit `7c79166`)

Autorisé après la recette native macOS du lot 4E. Détail de l'architecture, de la signature, du manifeste, de la
première version publique (1.6.0) et du protocole de mise à jour réelle : `MISES-A-JOUR.md`.

### Retouche chromatique : curseurs en Lemon clair

Partie parcourue des curseurs à l'aplat Lemon #D5F855 (token `rangeFill`, `tokens.css` régénéré) ; identique à
l'accent dans les onze autres combinaisons thème et mode (aucun changement). Pastille blanche et son filet (3,54:1)
inchangés ; focus clavier inchangé. Contraste de la partie parcourue avec le rail : 4,53:1 (olive) → 1,16:1 (Lemon),
comme les barres de progression validées au lot 4E. Validé.

Contrôle d'identification indépendant du remplissage (Chrome, Aperçu avancé, curseurs au minimum, au milieu, au
maximum, en couleur et en niveaux de gris) : le curseur reste identifiable sans la couleur de la partie parcourue :
pastille blanche cerclée (filet 3,54:1 sur le panneau blanc, 2,93:1 contre la partie parcourue sur les 4 px du rail),
rail visible (1,40:1, inchangé depuis le lot 4), valeur chiffrée affichée au-dessus de chaque curseur, bord du focus
clavier 6,34:1 sur le panneau et 5,25:1 sur la partie parcourue.

### État initial de l'updater (audit)

- `tauri-plugin-updater` 2.14.1 déjà déclaré et initialisé (Rust) ; clé publique configurée (identifiant
  `A8FB709CA44EBE03`, depuis la 1.5.0) ; adresse vide (programme en veille) ; installation Windows passive.
- Commandes `update_enabled`, `update_check`, `update_install` : installation sans progression, nouvelle recherche
  avant d'installer, redémarrage forcé aussitôt après, aucune garde de conversion ni de concurrence.
- Interface : bandeau dans la barre latérale ; ligne des Réglages jamais affichée (état propre à chaque fenêtre, non
  initialisé dans la fenêtre des Réglages) ; ni notes, ni date, ni progression, ni message d'erreur détaillé.
- Publication : secret `TAURI_SIGNING_PRIVATE_KEY` présent (masqué dans les journaux) ; l'exécution du 25 novembre
  2026 a produit des signatures de mise à jour (macOS, Windows NSIS et MSI, Linux AppImage, .deb et .rpm). Les
  journaux montrent aussi des installeurs et signatures d'anciennes compilations restaurés par le cache. Notarisation
  macOS acceptée. `latest.json` jamais produit (adresse vide).
- Correspondance entre la clé privée de production et la clé publique configurée : non confirmée ici (contenu des
  signatures inaccessible depuis cet environnement).

### Contrôles

Natifs, exécutés sous Linux (WebKitGTK, application de développement, programme de mise à jour réel de Tauri,
serveur local de recette en HTTP, artefacts factices signés avec une clé de test ; mode essai : installation et
redémarrage simulés après la signature vérifiée), 46 sur 46 :

- vérification automatique : silencieuse sans connexion ; une seule requête, carte affichée quand une version est
  publiée ; aucune nouvelle vérification dans la session (ouverture des Réglages comprise) ;
- recherche manuelle : sans connexion, adresse en 404 ou 500, manifeste illisible, incomplet, version invalide,
  plateforme absente : erreur explicite ; version publiée plus ancienne ou identique : à jour, aucune rétrogradation ;
- nouvelle version : versions, date, nouveautés ; « Plus tard » retire la carte pour la session, détail conservé dans
  les Réglages ; quatre recherches simultanées depuis les deux fenêtres : une seule requête ;
- conversion réelle en cours : téléchargement et installation refusés, bouton désactivé, explication ; blocage levé
  à la fin ;
- téléchargement interrompu, artefact absent, signature d'un autre fichier, artefact altéré, artefact signé pour une
  autre version (`requireSignedVersion`) : refusés, rien d'installé ; clé de production configurée et artefact signé
  par la clé de test : refusé ;
- réussite : progression réelle (taille connue) et indéterminée (taille inconnue), signature vérifiée, installation
  simulée, deux demandes simultanées pour un seul téléchargement, « Redémarrer » proposé, aucune nouvelle recherche.

Simulés (Chrome, côté natif remplacé par des états injectés), 51 sur 51 : seize états des Réglages et huit de la
carte ; Windows (fermeture et relance annoncées) ; six thèmes en clair et en sombre ; français, anglais et espagnol
aux tailles minimales (Réglages 520 × 560, fenêtre principale 900 × 640) ; axe (WCAG 2.1 A et AA) sans violation ;
zone des nouveautés défilante atteinte au clavier.

Autres : tests Rust (règles de l'état, classement des erreurs) 8 sur 8, `cargo clippy` et `cargo check --release`
sans avertissement ; validateur du manifeste (clé de test) 17 sur 17 ; `npm run check` sans erreur.

### Derniers contrôles avant le commit

Architecture et interface validées sur le principe ; notes de version trilingues par version validées.

**Conversion, installation et redémarrage : réservation atomique côté natif.** L'ancien mécanisme (conversion
signalée au côté natif par un `$effect` asynchrone) laissait une fenêtre où une conversion démarrait sans que
l'installation le sache. Désormais, chaque conversion est réservée avant son lancement (`conversion_begin`), sous le
même verrou que le début de l'installation et l'engagement du redémarrage ; libérée à la fin, ou si la fenêtre est
fermée ou rechargée. Tests Rust 11 sur 11 (dont un test à quatre fils, 20 000 opérations : jamais de conversion
pendant l'installation ni après l'engagement du redémarrage). Natifs Linux (application de développement, programme
réel, artefacts signés avec la clé de test, installation et redémarrage simulés pendant 2,5 s), 22 sur 22 :

- conversion lancée pendant le téléchargement : accordée ; téléchargement terminé, installation non engagée ;
  « Installer » refusé depuis les Réglages, bouton désactivé, explication ; fin de la conversion : fichiers écrits,
  mise à jour en attente ;
- courses au même instant depuis les deux fenêtres (conversion dans la principale, installation dans les Réglages) :
  une seule des deux accordée à chaque tour, les deux issues observées ;
- conversion pendant l'installation : bouton désactivé, appel direct refusé par le côté natif, avis « Conversion non
  lancée », aucun fichier ; réservation directe refusée (`installing`) ;
- redémarrage demandé pendant une conversion : refusé, conversion poursuivie ; conversion après l'engagement du
  redémarrage : refusée ; quatre courses redémarrage contre conversion : une seule accordée, les deux issues
  observées ;
- fenêtre principale rechargée pendant une conversion : réservation libérée ;
- relevé toutes les 5 ms dans la fenêtre principale et journal des évènements dans les Réglages : jamais de
  conversion pendant `installing`.

Session 1 du banc natif précédent rejouée sur le nouveau mécanisme : 39 sur 39. Incident non reproductible à la
première exécution : le scénario « téléchargement interrompu » (le serveur de test coupe la connexion au tiers du
fichier) n'a pas échoué aussitôt ; la coupure n'a été détectée par l'application que plusieurs contrôles plus tard,
si bien que les cinq contrôles suivants (artefact absent, signature d'un autre fichier, artefact altéré) ont trouvé un
téléchargement encore en cours et échoué en chaîne (31 sur 39, plus un contrôle de texte attendant une espace
ordinaire devant « : »). Rejouée deux fois ensuite, sans changement de code : téléchargement interrompu refusé en
2,1 s (« download »), 39 sur 39 les deux fois. Le chemin du téléchargement n'a pas changé dans ces derniers contrôles
(seules la réservation et l'installation ont changé) ; cause attribuée au serveur de test (fermeture de la connexion
coupée non transmise aussitôt), non démontrée. Journaux conservés dans la livraison du lot.

**Manifeste.** Adresse permanente `https://fontshift.app/updates/latest.json`, installeurs sous
`https://fontshift.app/updates/<version>/<nom fixe>`. Publication officielle : lot complet obligatoire (dix cibles,
installeurs et signatures), notes trilingues obligatoires, `--targets` refusé ; recette : version, adresse et clé de
test lues dans la configuration de recette, clé de production refusée. Intégration continue : étiquette sans clé de
mise à jour refusée, artefact `fontshift-mises-a-jour`. Banc du manifeste (ligne de commande réelle, artefacts
factices signés par la clé de test), 45 sur 45 : lot complet écrit et revalidé sur l'arborescence publiée ; signature
absente, installeur absent, notes absentes ou introuvables, clé de test en publication, `--targets` en publication,
clé de production ou adresse absente en recette : refusés sans rien écrire ; adresses non versionnées, d'une autre
version, nom non fixe, HTTP, cible absente ou générique, signature vide ou d'un autre fichier, artefact altéré,
version signée différente, date ou version invalides : refusés ; notes trilingues (section absente, ordre, section
vide, texte avant) ; `verify` et `keyid`.

**Recette réelle signée (Linux, AppImage), 23 sur 23.** Deux compilations de publication (A 1.6.0-recette.1,
B 1.6.0-recette.2) signées avec la clé de test, compilées depuis une copie du dépôt (dépôt inchangé) avec une
configuration de recette hors du dépôt ; lot de B fabriqué et validé par `updater-manifest.mjs --config --targets
linux-x86_64-appimage` ; serveur HTTPS local (autorité de recette transmise par `SSL_CERT_FILE`) ; dossier personnel
jetable. Rien de simulé :

- A : vérification automatique en HTTPS, carte ; thème Burgundy & Blush, apparence sombre, espagnol choisis dans les
  Réglages ; formats WOFF2, TTF, EOT (WOFF retiré), chemin CSS `../polices/` ; conversion réelle ;
- artefact B altéré d'un octet : refusé (« signature »), AppImage A intacte ;
- B intacte : téléchargement réel (90 Mo, progression), signature vérifiée, AppImage remplacée à son emplacement
  (`~/Applications/Fontshift.AppImage`, empreinte de B), A toujours en cours, « Reiniciar ahora » proposé ;
- redémarrage réel : ancien processus terminé, nouveau processus lancé depuis le même fichier, exécutable identique
  à celui de B (empreinte SHA-256, dossier d'extraction à l'empreinte MD5 de B) ; écran : espagnol, Burgundy sombre,
  formats et chemin CSS conservés ;
- B relancée : version 1.6.0-recette.2, préférences et options enregistrées identiques avant et après, interface
  conforme, aucune carte, « Fontshift está actualizado (versión 1.6.0-recette.2). », même dossier de données
  (identifiant inchangé).

Limite constatée pendant la recette : la carte « À propos » affichait la version de `package.json` (1.5.5), lue à
la compilation de l'interface, alors que la configuration de recette ne remplace que la version native. Corrigé à la
clôture (ci-dessous).

Autres : `cargo clippy` et `npm run check` sans erreur.

### Clôture du lot 5

Derniers contrôles validés : réservation atomique, manifeste strict et adresses versionnées, mise à jour réelle signée
Linux A → B, refus d'un artefact altéré, conservation des préférences ; curseurs Lemon clair (partie parcourue
#D5F855, pastille blanche) définitivement validés.

Dernière correction : version affichée dans Réglages › À propos. Dans l'application, c'est désormais la version réelle
du côté natif (`current` de l'état des mises à jour, la même que « Version installée » du panneau des mises à jour,
configurations de recette comprises) ; dans le navigateur, ou si le côté natif ne répond pas, celle de `package.json`.
Rien n'est affiché le temps de la première réponse du côté natif, pour ne jamais montrer une autre version. C'est la
seule version de l'application affichée dans l'interface. Contrôles ciblés :

- Chrome (côté natif simulé, réponse retardée de 800 ms, version 1.6.0-recette.2) : « Version 1.6.0-recette.2 »,
  aucune autre version apparue pendant le chargement ; côté natif en échec et navigateur seul : « Version 1.5.5 »
  (repli). 3 sur 3.
- Application native de développement (WebKitGTK) : « Version 1.5.5 », identique à la version native. En
  développement, l'interface servie module par module par Vite laisse la ligne vide une à deux secondes à
  l'ouverture des Réglages ; en compilation de publication (recette réelle), le panneau était rempli dès la première
  lecture, une seconde après l'ouverture.
- AppImages de recette non recompilées pour cette correction d'affichage : vérifié pendant la recette native macOS
  (versions de recette affichées correctement, ci-dessous).

`npm run check` sans erreur. `scripts/latest-json.mjs` conservé comme garde contre l'ancienne commande. Clé de test,
autorité et certificats de la recette Linux supprimés ; compilations de recette supprimées.

### Recette native macOS Apple Silicon (28 novembre 2026)

Réalisée par l'utilisateur sur un compte macOS standard dédié, à partir du commit
`7c7916696164df5722071665d789465c5c510d0c`, selon le protocole de `MISES-A-JOUR.md`. 14 sur 14, aucune
modification du code nécessaire :

- deux compilations de publication distinctes, `1.6.0-recette.1` et `1.6.0-recette.2` ;
- clé de signature temporaire distincte de la clé de production ;
- manifeste fabriqué et validé cryptographiquement ;
- serveur HTTPS local avec certificat temporaire approuvé dans le trousseau personnel du compte de recette ;
- détection automatique de la mise à jour ;
- versions natives et notes trilingues affichées correctement (la correction de la version de « À propos » est ainsi
  vérifiée en compilation de publication) ;
- téléchargement et installation réels, sans simulation ;
- redémarrage sur la version B après le clic sur « Redémarrer maintenant » (aucun redémarrage spontané) ;
- recherche suivante confirmant que Fontshift est à jour ;
- thème Burgundy & Blush, mode sombre, langue française, options de conversion et fichiers convertis conservés ;
- serveur arrêté et certificat temporaire retiré.

### Bilan du lot 5

**Validations acquises**

- Réservation atomique conversion, installation et redémarrage : tests Rust 11 sur 11, natifs Linux 22 sur 22
  (installation simulée), session 1 du banc natif rejouée 39 sur 39.
- Manifeste strict et adresses versionnées : banc de la ligne de commande 45 sur 45.
- Interface (états, thèmes, langues, tailles minimales, accessibilité) : simulée dans Chrome 51 sur 51 ; natifs Linux
  (programme réel, installation simulée) 46 sur 46.
- Mise à jour réelle signée, recette native, sans simulation :
  - Linux AppImage, 26 novembre 2026 : 23 sur 23 (A → B, artefact altéré refusé, redémarrage réel, préférences et
    options conservées) ;
  - macOS Apple Silicon, 28 novembre 2026 : 14 sur 14.
- Curseurs Lemon clair (partie parcourue #D5F855, pastille blanche) : validés.
- Version de l'application dans « À propos » : lue côté natif, vérifiée en simulation et sur macOS en publication.

**Tests natifs de mise à jour restant à réaliser** (protocole de `MISES-A-JOUR.md`)

- macOS Intel (`.app.tar.gz` Intel).
- Windows NSIS (`.exe`, installation passive : fermeture puis relance par l'installeur) et Windows MSI.
- Linux `.deb` et `.rpm` sur un bureau réel (session graphique, installation par pkexec).

**Prérequis de publication liés aux mises à jour**

- Correspondance de la clé de production : commandes `keyid` et `verify` sur un artefact signé par une exécution
  « Publication » (`MISES-A-JOUR.md`).
- Notes de version définitives `notes-de-version/1.6.0.txt` (FR, EN, ES) : reportées au lot 6, obligatoires avant
  l'étiquette ; `latest.json` de la 1.6.0 à publier avec elle.
- Refus d'une adresse HTTP par une compilation de publication : comportement du greffon vérifié dans son code, non
  exécuté (risque faible : l'adresse de production est en HTTPS).

## Lot 6A : dernières corrections sous gel fonctionnel

Autorisé après la clôture du lot 5 (commit `03bd041`), finalisé après relecture (action par défaut du dialogue,
noms des positions, message espagnol, limite macOS). Aucune autre évolution fonctionnelle, graphique ou
architecturale. Contrôles ciblés : Linux natif (WebKitGTK, application de développement, Xvfb sans gestionnaire de
fenêtres, clavier et souris réels par XTEST), Chrome (profil temporaire isolé, moteur Pyodide réel), banc du moteur
(CPython et Pyodide), compilation de publication de contrôle.

### Confirmation avant de quitter ou de fermer pendant une conversion

- « Quitter » devient un élément de l'application, avec le même libellé et le même raccourci : Cmd+Q sous macOS
  (menu Fontshift), Ctrl+Q sous Linux, menu Fichier sous Windows (sans raccourci : Alt+F4 ferme la fenêtre).
  L'élément natif quittait sans pouvoir être retenu (`terminate:` sous macOS, `PostQuitMessage` sous Windows).
- Pendant une conversion réservée (état du lot 5), « Quitter » et la fermeture de la fenêtre principale (bouton,
  Cmd+W, Alt+F4) ouvrent un dialogue natif : « Une conversion est en cours », « Continuer la conversion » puis
  « Quitter » ou « Fermer la fenêtre ». Un seul dialogue à la fois. Sans conversion : rien ne change. La fenêtre
  Réglages se ferme toujours sans dialogue.
- Action par défaut : « Continuer la conversion ». Entrée et Échap ne quittent jamais ; seul un clic sur « Quitter »
  ou « Fermer la fenêtre » interrompt la conversion. Possibilités réelles des dialogues natifs (code de
  tauri-plugin-dialog 2.8.4 et de rfd 0.17.2, sa bibliothèque native) : aucun choix du bouton par défaut ; Entrée
  active le premier bouton (GTK : premier bouton ciblé ; macOS : premier bouton d'une alerte ; Windows : premier
  bouton d'un TaskDialog) ; Échap et la fermeture du dialogue rendent « annuler », que le greffon confond avec le
  second bouton sous Linux et Windows (il aurait donc quitté). Le dialogue est désormais demandé directement à rfd
  (même version, mêmes fonctions, déjà compilé avec le greffon : `Cargo.lock` gagne une ligne de dépendance, aucun
  paquet ni version ajouté ou changé) : « Continuer la conversion » en premier, et sortie seulement sur le libellé
  du bouton cliqué. GTK : appel bloquant sur un fil dédié (l'appel asynchrone de rfd rend « annuler » pour le second
  bouton comme pour Échap) ; macOS : feuille attachée à la fenêtre, comme avec le greffon, aucun bouton ne répondant à
  Échap ; Windows : TaskDialog sur un fil dédié, comme avec le greffon. Aucun dialogue web.
- Avant correction (sonde Linux) : avec l'ordre « Quitter », « Continuer la conversion », Entrée quittait
  l'application pendant la conversion.
- Linux natif, 18 sur 18 : Ctrl+Q pendant une conversion (dialogue, conversion maintenue) ; second Ctrl+Q (un seul
  dialogue) ; Échap ; Entrée (bouton par défaut « Continuer la conversion ») ; fermeture de la fenêtre retenue, puis
  Entrée, Échap et clic sur « Continuer la conversion » (fenêtre gardée) ; conversion terminée normalement ;
  Réglages fermés sans dialogue ; « Fermer la fenêtre » confirmé (fenêtre fermée, application terminée, dernière
  fenêtre) ; espagnol (« Continuar la conversión », « Salir » confirmé) ; sans conversion, Ctrl+Q quitte aussitôt ;
  lien Aide (trois langues). Une conversion terminée pendant un contrôle compte comme poursuivie (elle dure quelques
  secondes) ; l'application et la fenêtre sont vérifiées présentes.
- Limite connue, sans refonte : sous macOS, « Quitter » du menu du Dock, la fermeture de session, l'arrêt et le
  redémarrage du Mac passent par `terminate:` (tao n'offre pas `applicationShouldTerminate`) et ne sont pas
  retenus : la conversion s'interrompt sans confirmation, avec le même résultat qu'après « Quitter » confirmé
  (fichiers déjà enregistrés conservés, les autres non créés, rien d'endommagé). Cmd+Q, le menu Fontshift et la
  fenêtre (bouton rouge, Cmd+W) sont retenus.
- Vérifié au lot 6C.1 sur macOS (Cmd+Q, bouton rouge ; Retour et Échap) et au lot 6C.2 sur Windows (bouton de
  fermeture, menu Quitter ; Entrée et Échap) ; Alt+F4 non vérifié séparément.

### Lien Aide vers le site officiel

- Menu Aide : « Site web de Fontshift » (FR, EN, ES), au-dessus de « À propos » sous Windows et Linux, seul élément
  du menu Aide de macOS. Adresses fixes selon la langue de l'interface : `https://fontshift.app/fr/`,
  `https://fontshift.app/es/`, `https://fontshift.app/` (anglais et autres langues).
- Ouvertes par le côté natif (`tauri-plugin-opener`, appel Rust) : aucune permission d'ouverture d'adresse n'est
  accordée aux fenêtres, plus strict qu'une permission `opener:allow-open-url` limitée à `https://fontshift.app/*`.
- Linux natif, 3 sur 3 (navigation au clavier F10, flèches, Entrée ; `xdg-open` remplacé par un script témoin) :
  adresse française, espagnole et anglaise selon la langue.

### Polices d'aperçu de l'écran Conversion

Fuite confirmée (Chrome) : les polices « ftn-<id> » restaient dans `document.fonts` après le retrait de la liste et
une nouvelle session (3, puis 6, puis 9 après trois cycles), chacune avec ses octets. Corrigé : une police d'aperçu est
libérée dès qu'aucune police de la liste (copies « Cette position » comprises) ni aucun résultat affiché ne s'en
sert. Chrome, 7 sur 7 : trois cycles (3, 2 après un retrait, 0 après une nouvelle session) ; copie qui partage la
police gardée puis libérée ; aperçus des résultats gardés après une nouvelle session ; libérés quand une conversion
suivante remplace les résultats.

### Noms des positions exportées

Les coordonnées étaient arrondies à l'entier (« ital0 » pour 0,3 comme pour 0,4) et le moteur retirait aussi le point
et le signe moins du nom de fichier (« ital0.5 » et « ital0.05 », « GRAD-50 » et « GRAD50 » auraient donné le même
fichier). Corrigé : coordonnées au centième sans zéros inutiles (interface) ; nom de fichier d'une position choisie
gardant le point décimal et le signe moins (moteur, `_safe_position`, seul changement du moteur ; identique à
l'ancien nom pour une position entière ou une instance nommée usuelle). Banc du moteur (CPython et Pyodide) réussi,
avec un cas ajouté (cinq positions, cinq fichiers). Chrome : police de test à axe ital, positions 0,3 et 0,4 →
`ItalTest-ital0.3.ttf` et `ItalTest-ital0.4.ttf`, noms internes « ital0.3 » et « ital0.4 ».

Vérification de la précision (sans correction nécessaire) :
- Pas des curseurs : 0,01 pour une plage de 2 ou moins, 0,5 pour la chasse, 1 sinon ; le centième les représente
  tous. Balayage de toutes les valeurs atteignables (bornes entières, demies et au centième, 79 218 axes,
  9,7 millions de valeurs relues comme le navigateur) : aucun nom partagé par deux valeurs.
- Hors grille : seule une valeur par défaut d'axe au millième (rare) peut être arrondie au nom d'une voisine.
- Aucun écrasement silencieux possible : le moteur rend une liste (pas de table par nom) ; `write_file` choisit
  toujours un nom libre (« Nom (2).woff2 », test `finds_free_name`) ; l'écran Résultats et le CSS reprennent le nom
  réellement écrit. Commentaire de l'interface précisé en ce sens.

### Accessibilité (WCAG 2.5.3)

axe-core 4.14 (`label-content-name-mismatch`), FR, EN, ES : 6 violations → 0.
- Google Fonts, famille ajoutée : nom accessible « Ajoutée : Inter » (texte visible compris), info-bulle « Retirer
  Inter » conservée.
- Aperçu avancé, sélecteur de police : l'échantillon décoratif « Aa » est dessiné par un pseudo-élément, hors du nom
  accessible ; rendu identique au pixel près (Lemon clair, Burgundy sombre).
- axe WCAG 2.1 A et AA sur Conversion, Aperçu avancé, Google Fonts et Résultats : aucune violation.

### Autres corrections

- JetBrains Mono : aucun import, aucune règle CSS ; dépendance retirée de `package.json` et de `package-lock.json`
  (11 lignes, aucune autre modification) ; `npm ls --package-lock-only` et `npm run build` sans erreur.
- Pastille « ✓ 0 % » : teinte de succès pour une vraie réduction du poids seulement (même règle que le bilan et
  l'écran Résultats), neutre pour un écart nul ou une hausse ; coche conservée. Chrome, Lemon clair et Burgundy
  sombre : −42 % succès, 0 % et +12 % neutres, contrastes 5,6:1 à 7,5:1, axe sans violation.
- Ligne vide du code coloré : mesurée dans Chrome, la copie par sélection ajoutait une espace ; une ligne simplement
  vide perdait la ligne blanche ; rendue désormais par un saut de ligne (`<br>`), texte copié identique au code,
  hauteur inchangée (Résultats et Aperçu avancé).
- Clé `res.cssFile` : inutilisée (aucune clé construite dynamiquement), retirée des trois langues.
- Espagnol : « Conversión no iniciada » (mise à jour en cours d'installation) tutoyait mal : « Vuelve a iniciar la
  conversión en un momento; tus fuentes y tus ajustes se conservan. » ; aucune autre forme de vouvoiement dans les
  textes espagnols (les « su » restants désignent une police ou un fichier).
- Planche des six thèmes refaite avec `e2e/themes_board.py` (application de développement, interface identique) :
  Lemon par défaut, interface actuelle, clair et sombre.

### Refus d'une adresse HTTP en compilation de publication

Compilation de publication de contrôle (copie isolée du dépôt, sans paquet ni signature, adresse
`http://127.0.0.1:8797/latest.json`) : l'application ne démarre pas (« The configured updater endpoint must use a
secure protocol like `https` », code 134), aucune requête reçue par le serveur. Compilation supprimée après le contrôle.
Une adresse d'installeur en HTTP dans le manifeste n'est que signalée par le greffon : le générateur du manifeste la
refuse (lot 5).

### Surveillance

Incident non reproductible du téléchargement interrompu (lot 5) : surveillance seulement, aucune correction.

### Contrôles généraux

`npm run check` sans erreur ; `cargo clippy` sans avertissement ; tests Rust 13 sur 13 (dont l'adresse du site selon
la langue et la sortie sur un clic explicite seulement) ; banc du moteur CPython et Pyodide réussi ; `npm run build`
réussi.

## Lot 6B.1 : infrastructure de recette multiplateforme (prototype)

Workflow `.github/workflows/recette.yml`, indépendant de « Publication » : `workflow_dispatch` seulement, jeton en
lecture (`contents: read`), aucun secret référencé, runners standard, actions épinglées par empreinte de commit,
concurrence limitée à une campagne, durées maximales par job. Banc partagé `e2e/recette/` (voir son `LISEZMOI.md`).
- Compilation (ubuntu-22.04, comme « Publication ») : clé de test créée puis supprimée dans le job ; A et B signées ;
  seuls les installeurs, leurs signatures et la configuration publique passent aux jobs suivants (garde contre toute
  clé ou certificat privé avant chaque dépôt d'artefact).
- Scénarios (ubuntu-24.04) : `.deb` voie pkexec (règle polkit de recette limitée au compte « recette » et à
  `dpkg -i` du paquet de mise à jour), `.deb` voie sudo (règle sudoers limitée à la même commande), AppImage
  (réutilisation du banc seulement). Autorité HTTPS propre à chaque job. Rapport réussi, échoué, partiel ou non
  couvert ; résumé de la campagne.

Exécution locale du prototype (machine Ubuntu 24.04 jetable, sans systemd : D-Bus système et polkitd lancés à la main ;
compilations de publication A et B signées par une clé de test supprimée ensuite) :
- `.deb`, voie pkexec : 19 réussis, 1 non couvert (dialogue de mot de passe réel) ; voie prouvée par le journal de la
  règle polkit, sudo inutilisé ; `/usr/bin/fontshift` identique au binaire extrait de B ; paquet 1.6.0-recette.2.
- `.deb`, voie sudo : 19 réussis, 1 non couvert (zenity ou kdialog) ; voie prouvée par le journal sudo de recette,
  règle polkit inutilisée.
- AppImage : 18 réussis (même parcours, aucune adaptation du banc).
- Contrôles de chaque parcours : manifeste servi en HTTPS ; A installée par son installeur ; compilation de
  publication sans simulation ; vérification automatique ; préférences choisies dans Réglages ; conversion réelle ;
  artefact altéré refusé (A intacte) ; téléchargement réel suivi ; B installée ; « Redémarrer maintenant » ;
  redémarrage réel ; B relancée (version, préférences et options conservées, aucune nouvelle mise à jour).
- Témoins négatifs : sans aucune voie préparée, l'installation échoue (« install »), A reste en place, le banc
  rapporte « échoué » ; polkitd lancé par D-Bus avec `--no-debug` n'écrit pas le journal de la règle : la voie est
  alors « partielle » (preuve absente), jamais « réussie » par défaut. En CI, le journal de pkexec
  (« Executing command ») complète celui de la règle.
- Limites : le runner n'est pas une session de bureau ; dialogue de mot de passe réel, zenity et kdialog restent à
  valider à la main ; la compilation locale était sous Ubuntu 24.04 (CI : 22.04, comme « Publication »).
- Corrections demandées avant le commit :
  - dépôts d'artefacts : chaque `upload-artifact` (installeurs, journaux de compilation, résultats `.deb` et
    AppImage) n'a lieu que si l'étape de son garde a réussi, et ne dépose que le dossier validé créé par le garde
    en cas de succès ; journaux masqués avant le garde ; clé supprimée à la sortie de `compiler.sh` quelle qu'elle
    soit, extraits affichés masqués ;
  - rapports : marqueur de fin, contrôles obligatoires et limites déclarées par scénario, doublons et statuts
    inconnus refusés, verdict sur le périmètre distinct des contrôles non couverts ; campagne vide refusée par le
    plan et par le résumé ;
  - dernières sécurisations : le garde distingue les codes de grep (0 motif trouvé, 1 aucun motif, autre : erreur)
    et refuse toute inspection incomplète (erreur de lecture ou de parcours, lien symbolique, fichier spécial) ; le
    contrôle de publication vérifie chaque chemin ajouté ou modifié sous son propre nom, même quand l'objet Git est
    dédupliqué (contenu déjà public réutilisé sous un nom sensible, renommage, même contenu sous deux noms) ;
  - témoins négatifs (`temoins.py`, 60 sur 60, lancés par le job « plan ») ; chacune des 16 protections retirée
    tour à tour fait échouer au moins un témoin ; rapports réels du prototype acceptés, rapport réel tronqué refusé ;
  - contrôle de confidentialité avant push (`scripts/controle-publication.py`) : tous les commits, chaque chemin
    ajouté ou modifié et tous les nouveaux objets, fichiers supprimés ensuite compris, messages et adresses de
    commit, sans afficher aucune valeur ; plage `448daac..3986e07` (12 commits, 246 chemins, 241 objets de
    fichier) : aucun constat.
- Aucune exécution GitHub Actions à ce stade : un lancement manuel exige le workflow sur la branche par défaut
  (push sur autorisation, selon la procédure de push contrôlée).

## Lot 6B.2a : recette Windows NSIS et MSI (implémentation)

Arbitrages : versions de recette A `1.6.0-1` et B `1.6.1-1` (troisième champ différent : véritable montée de version
pour Windows Installer, qui ignore le quatrième ; version officielle inchangée) ; Selenium et ses dépendances
transitives épinglés avec leurs empreintes ; runner `windows-2025` seulement ; cases du workflow toutes décochées par
défaut, campagne vide refusée ; compte standard et autres limites de Windows client reportés au lot 6C ; une seule
campagne de non-régression Linux en fin de lot 6B.
- Workflow : cases `windows_nsis` et `windows_msi` ; le plan publie les sorties `linux` et `windows` ; chaque job de
  plateforme porte sa condition de sélection, un job sauté ne bloque pas l'autre plateforme et le résumé s'exécute
  toujours après le plan (graphe des jobs éprouvé par les témoins pour chaque sélection et chaque échec). Compilation
  Windows (clé de test supprimée, garde avant dépôt), puis un job par format : témoins des gardes sous Windows,
  outils, autorité, scénario, nettoyage `always()`, garde des résultats.
- Parcours : français choisi dans Réglages (runner en anglais) ; préférences, conversion réelle, artefact altéré refusé
  sans installeur lancé ; B téléchargée (installeur de son format seulement) et vérifiée, rien d'installé avant le
  clic sur « Installer et redémarrer » ; A se ferme d'elle-même et lance l'installeur ; pilotes WebDriver arrêtés ;
  relance de B par l'installeur prouvée sur l'historique des processus (installeur du greffon lancé après le clic et
  aucun avant, pilotes tous terminés avant la création du processus, ni le banc ni un pilote pour parent ; parent :
  l'installeur lancé par le greffon ; pour le MSI seulement, Windows Installer — service ou serveur d'actions —
  tant que ce msiexec est encore observé ; tout msiexec, y compris celui du greffon, doit être l'exécutable de
  `%SystemRoot%\System32` ou `%SystemRoot%\SysWOW64` (chemin normalisé ; absent ou ailleurs : jamais réussi) ; pour le NSIS seulement, le shell de session pendant l'installation,
  `RunAsUser` ; tout autre parent : partiel), compte, activité (demande du manifeste) ; puis seulement, session
  pilotée sur B : version, préférences (langue comprise), à jour.
- Pilote : msedgedriver de la version exacte du moteur WebView2, relue après l'installation de A (l'installeur peut
  l'installer ou le mettre à jour) et choisi de nouveau si elle a changé ; la session confirme la version du moteur
  réellement chargé (capacité `browserVersion`).
- Installation : empreintes de référence extraites des installeurs sans les installer (7-Zip pour le NSIS,
  installation administrative pour le MSI) ; unicité dans le registre de désinstallation (HKLM et HKCU, vues 64 et
  32 bits) et parmi les produits Windows Installer liés au code de mise à niveau, sans `Win32_Product` ; voie NSIS
  (entrée utilisateur, `%LOCALAPPDATA%`, `/P /UPDATE /R`) ou MSI (produit A retiré, B installé, événements 1033 et
  1034, journaux détaillés de Windows Installer pendant le scénario).
- Autorité HTTPS : nom unique, contraintes de noms critiques (`localhost`, `127.0.0.1`), un jour, clé supprimée ;
  avant l'import, refus exigé de la validation du certificat elle-même (poignée de main par la pile Windows, erreur
  de chaîne seule, racine non approuvée ou émetteur introuvable ; erreur réseau, délai, nom incorrect ou date
  invalide : échoué), puis acceptation sans aucune erreur de validation après l'import ; import dans le magasin racine de la machine, retrait par le scénario et par une
  étape `always()` en échec si elle subsiste ; aucune vérification TLS désactivée. Les contraintes de noms ne sont
  pas tenues pour une garantie absolue.
- Gardes : noms de fichiers de clé sans distinction de casse ; sous Windows, tout point d'analyse (lien, jonction)
  et toute erreur du parcours PowerShell refusés ; éprouvés sur le runner avant chaque scénario (`--garde-windows`).
- Limites déclarées « non couvert » dans chaque rapport : dialogue UAC, compte standard, SmartScreen et Authenticode,
  Windows client.
- Revue : trois corrections ciblées (version du moteur relue après l'installation de A, refus TLS attribuable à la
  validation du certificat, parent msiexec réservé au MSI et lié à l'installation en cours), puis chemin système de
  msiexec.exe exigé.
- Contrôles : témoins 199 sur 199 ; 64 mutations ciblées détectées (dont 17 pour les corrections de revue et 7 pour
  le chemin de msiexec.exe), et les 16 du lot 6B.1 rejouées ; actionlint, ShellCheck, `git diff --check` ; contrôle de confidentialité. Avant les
  corrections, simulation du scénario et du parcours sous Linux contre un Windows simulé (enchaînement complet NSIS
  et MSI, variantes en échec), non rejouée ensuite. Aucune exécution Windows réelle : la campagne de recette
  Windows est l'objet du lot 6B.2b.

## Lot 6B.2a : recette GitHub nº 2 (`ea7341d`), incident et correctif

Recette nº 2, 29 novembre 2026, sur `ea7341d` (run 46275546214, job 141385954850) : témoins 199 sur 199,
initialisation du runner Windows et `npm ci` réussis, puis échec de `preparer.py --cle` avant toute compilation
(`IndexError` à la lecture de l'identifiant de la clé de test).
- Cause : `scripts/updater-manifest.mjs` ne reconnaissait son lancement direct que si
  `` import.meta.url === `file://${process.argv[1]}` ``. Sous Windows, `process.argv[1]` vaut `D:\a\…\updater-manifest.mjs`
  et `import.meta.url` `file:///D:/a/…/updater-manifest.mjs` : la commande `keyid` n'exécutait rien, n'affichait
  rien et sortait avec le code 0. Même défaut sous Linux pour un chemin à espaces ou caractères non ASCII, ou un lien
  symbolique. La publication officielle (Ubuntu, chemin simple) n'était pas touchée.
- Conséquence : la clé de TEST générée n'a pas été supprimée (`compiler.sh` n'a pas été lancé) ; elle est restée sur
  le disque du runner jusqu'à sa destruction, sans être déposée (seul le dossier des journaux part vers la garde).
- Correctif :
  - `updater-manifest.mjs` : lancement direct reconnu par `pathToFileURL` du chemin lancé, avec ou sans résolution des
    liens symboliques ; importé par un autre module, le script n'exécute toujours rien ;
  - `preparer.py` : identifiant de clé contrôlé (une ligne de seize chiffres hexadécimaux majuscules ; sortie vide ou
    inattendue refusée par un message clair, sans reproduire la sortie) ; clé de test supprimée si la préparation
    échoue avant `compiler.sh` ;
  - `publier.py` : générateur ou validateur muet (code 0 sans `latest.json` ou sans verdict « valide ») refusé ;
  - job « plan » de `recette.yml` : le script du manifeste et les fichiers qu'il lit au chargement sont extraits, pour
    que les témoins s'y exécutent.
- Autres comparaisons de chemins examinées : objets `URL` de `copy-engine.mjs` et `build-tokens.mjs` portables ;
  `engine/tests/pyodide_test.mjs` (`URL.pathname`, non portable sous Windows) exécuté seulement sous Ubuntu, hors de
  la recette, inchangé ; chemins des exécutables du banc Windows comparés sans tenir compte de la casse (un nom court
  8.3 ferait échouer la preuve, jamais réussir à tort), inchangés.
- Contrôles : témoins 222 sur 222 (lancement du manifeste par chemin relatif, absolu à espaces et non ASCII, lien
  symbolique ; import sans exécution ; identifiant ; suppression de la clé ; publication) ; mutations 90 sur 90 (dont
  10 pour ce correctif et les 16 du lot 6B.1) ; tests du manifeste updater du lot 5 rejoués, 49 sur 49 (nouvelle clé
  de TEST hors du dépôt, clé privée supprimée après signature) ; actionlint, ShellCheck, `node --check` ; contrôle de
  confidentialité. Prochaine étape : relancer la recette Windows (lot 6B.2b).

## Lot 6B.2a : recette GitHub nº 3 (`8895af7`), incident et correctif

Recette nº 3, 29 novembre 2026, sur `8895af7` (run 46279818378, job Windows NSIS 141402461737). Acquis : témoins
222 sur 222 ; clé de test et configurations A et B (correctif nº 2 confirmé) ; compilation Windows de A et B ;
gardes et dépôt des artefacts de compilation. Arrêt à l'étape `python e2e/recette/temoins.py --garde-windows`.
- Cause : sans mode UTF-8, Python écrit ses sorties redirigées en cp1252 sous Windows. Le premier témoin affichait
  « garde (Windows) : dossier propre (espaces, Unicode) → validé, noms conservés » ; « → » (U+2192, position 59)
  n'existe pas en cp1252 : `UnicodeEncodeError` dans `temoin()`. Le garde lui-même avait réussi. Reproduit à
  l'identique sous Linux en forçant cp1252. Le scénario aurait échoué de même plus tard (« ≠ », « − »).
- Encodage :
  - `PYTHONUTF8=1` et `PYTHONIOENCODING=utf-8` posés sur les deux jobs Windows ; garde `exiger_utf8()` au démarrage
    des scripts lancés sous Windows (arrêt immédiat avec la cause si l'encodage n'est pas conforme, sans effet hors
    de Windows) ;
  - revue préventive du banc Windows : sortie de PowerShell en UTF-8 sans BOM (`[Text.Encoding]::UTF8` de Windows
    PowerShell 5.1 porte un BOM qui rendait le JSON illisible) et décodage `utf-8-sig` ; plus aucun remplacement
    silencieux de caractères (octet invalide : erreur explicite avec l'octet et sa position) ; sorties de Node, npx,
    openssl, msedgedriver et des sous-processus des témoins décodées en UTF-8 explicite et strict ; `masquer.py` en
    filtre conserve à l'identique les octets d'un journal non UTF-8 (sans quoi l'entrée stricte aurait fait échouer
    la compilation Windows au premier octet en page de code locale).
- Observateur de processus : chaque relevé est validé en entier avant toute modification de l'historique (`ok`
  booléen, instant numérique, liste des processus présente, chaque processus typé et unique) ; un relevé invalide est
  compté illisible, laisse l'historique strictement intact et l'observation continue. Une liste réellement vide
  reste un relevé valide ; un champ absent, nul ou d'un autre type ne l'est plus (il terminait à tort tous les
  processus observés). Le fil de lecture ne peut plus s'arrêter sur un relevé mal formé.
- Nettoyage (`nettoyage_windows.py`) : retrait de l'autorité HTTPS de recette d'abord, journalisation de Windows
  Installer retirée même si ce retrait échoue, encodage vérifié ensuite (non conforme : signalé, code 1, sans jamais
  empêcher le retrait) ; messages en ASCII, affichables dans toute page de code.
- Contrôles : témoins 262 sur 262 (environnement cp1252 reproduit, garde d'encodage, masquage d'un journal non
  UTF-8, sorties PowerShell avec BOM ou invalides, 17 relevés invalides, nettoyage en cp1252) ; mutations 116 sur 116
  (dont 26 pour ce correctif et les 16 du lot 6B.1) ; actionlint, ShellCheck, `node --check` ; contrôle de
  confidentialité. Tests du manifeste updater non rejoués : `updater-manifest.mjs` inchangé (49 sur 49 au correctif
  nº 2). Prochaine étape : relancer la recette Windows (lot 6B.2b).

## Lot 6B.2a : recette GitHub nº 4 (`05d4836`), incident, correctif et prévalidation Windows

Recette nº 4, 29 novembre 2026, sur `05d4836` (run 46310695233, job Windows NSIS 141499480695). Acquis : témoins
262 sur 262 ; compilation Windows de A et B (10 min 30) ; correctif UTF-8 confirmé ; 5 témoins des gardes Windows
sur 7 ; nettoyage final. Échec des témoins « fichier illisible (accès refusé) » et « dossier illisible (accès
refusé) », 17 secondes après le début du job de scénario.
- Cause : la préparation des témoins, pas le garde. Le runner exécute les jobs en administrateur, jeton élevé (UAC
  actif, élévation sans invite : recette nº 9, la formulation « UAC désactivé » était inexacte) ; le runtime MSYS2 de
  Git Bash (git-for-windows/msys2-runtime) active SeBackupPrivilege et SeRestorePrivilege au démarrage de chaque
  processus et ouvre fichiers et dossiers avec `FILE_OPEN_FOR_BACKUP_INTENT` : grep, find et cp lisent à travers
  toute ACL de refus, et le PowerShell lancé par le garde hérite de ce jeton. Le garde avait donc inspecté
  complètement, puis validé à juste titre (comme root sous Linux, que les témoins Linux contournent déjà par le
  compte nobody). Reproduit sous Linux (root, `chmod 000`) : 5 sur 7, mêmes échecs. Dans le contexte réel du
  workflow, le garde lit au moins tout ce que lit le dépôt (sens sûr) ; seule une ouverture exclusive peut lui rendre
  un chemin illisible. `garde_artefact.sh` est inchangé.
- Témoins des gardes sous Windows (7 → 14) :
  - lecture refusée par ACL (refus posé sur le SID du jeton) avec le garde lancé sans privilèges de sauvegarde :
    lanceur `temoins.py --sans-sauvegarde --delai=N` (privilèges retirés du jeton, absence prouvée par une sortie de
    `whoami /priv` concluante, sinon code 125 sans rien exécuter ; commande finale bornée, 124 au-delà), équivalent du
    compte nobody et situation d'un compte standard (lot 6C) ; dossier propre sous le lanceur : validé ;
  - lecture impossible par verrou exclusif (ouverture sans partage), garde lancé exactement comme dans le workflow ;
  - précondition relevée par les lecteurs du garde (Git Bash, PowerShell lancé depuis Git Bash) : lisible avant,
    illisible pendant, lisible après. Une lecture impossible n'est établie que par la sonde elle-même (marque et code
    appariés) ; chemin absent, 124, 125, 126, 127, code sans marque ou délai dépassé : indéterminé, jamais illisible ;
  - verdicts distincts : préparation du témoin, défaillance du garde, refus non attribuable. Un refus n'est reconnu
    que s'il est prononcé par le garde (code 1, refus final, motif du cas) avec le dossier validé absent ; un délai
    dépassé ou une erreur du lanceur n'en est jamais un ;
  - restriction levée en `finally` et contrôlée par un témoin distinct ; diagnostics masqués (identité effective,
    état des privilèges par processus, précondition, code du garde, dossier validé, levée ; SID et matière de clé
    masqués, aucun contenu de fichier) ;
  - récursion bornée : une suite de témoins lancée depuis une suite est refusée (code 3), seul le lanceur passe ;
    chaque lancement par le lanceur est attendu délai plus marge, le lanceur s'interrompant le premier.
- Prévalidation Windows (niveau 1) : case `windows_prevalidation`, décochée par défaut, et obligatoire dès qu'un
  scénario Windows est coché. Job `prevalidation-windows` : windows-2025, 15 minutes au plus (témoins : 10), garde des
  variables de signature, extraction de `e2e/recette` seule sans identifiants persistés, puis `temoins.py
  --garde-windows` ; ni compilation, ni clé, ni secret, ni artefact, ni cache ; jeton en lecture seule, actions
  épinglées. La compilation Windows n'a lieu qu'après une prévalidation réussie du même run : en cas d'échec, rien
  n'est compilé et la campagne est en échec. Prévalidation seule acceptée (aucun scénario, donc pas de résumé :
  l'issue de la campagne est la sienne) ; campagne totalement vide refusée ; critères de `resume.py` inchangés. Une
  prévalidation réussie ne valide pas la recette native : rien n'y est installé ni lancé.
- Contrôles : témoins 379 sur 379 sous Linux (dont 117 pour ce correctif : verdicts, sondes, lanceur, récursion,
  plan, graphe des jobs pour les campagnes Linux, Windows, mixtes et prévalidation seule, structure du job de
  prévalidation, documentation) ; les 14 témoins Windows éprouvés en simulation sous Linux avec le vrai garde (14 sur
  14 avec un verrou infranchissable ; garde affaibli ou garde hors délai : échecs attendus) ; mutations distinctes
  196 sur 196 (dont 80 pour ce correctif et les 16 du lot 6B.1) ; actionlint et ShellCheck (seul SC2024, antérieur) ;
  pyflakes ; contrôle de confidentialité. Non éprouvés hors d'un runner Windows : retrait des privilèges, `icacls`,
  verrous, sondes PowerShell. Prochaine étape : campagne en prévalidation seule, puis recette Windows (lot 6B.2b).

## Lot 6B.2a : recette GitHub nº 5 (`f636c71`), incident et correctif

Recette nº 5, 30 novembre 2026, sur `f636c71`, prévalidation Windows seule (run 46397002823, job « plan »
141773466074) : échec du job « plan », avant le runner Windows ; la prévalidation n'a pas été exécutée.
- Cause : dans son `finally`, `temoins_sondes()` rétablissait le mode du fichier `a.png` avant celui de son dossier
  `sous`, encore en mode 000. Sous le compte non-root du runner : `PermissionError` (ligne 1626), qui arrêtait toute
  la suite. Sous root, qui passe outre les permissions, le défaut était masqué ; or toutes les validations locales
  précédentes avaient été faites sous root. Reproduit à l'identique dans les conditions du job « plan » sous un compte
  non-root (plantage après 366 témoins réussis, aucun échec avant) ; sous root : 379 sur 379.
- Correctif (témoins seulement) : `restaurer_modes()` rétablit les dossiers avant leur contenu quel que soit l'ordre
  donné, tente chaque restauration et relève les échecs sans s'interrompre ; restrictions des sondes posées dans le
  `try`, le `finally` couvrant aussi un échec pendant la préparation ; témoin des modes réellement rétablis ; ordre et
  exhaustivité éprouvés avec un `chmod` simulé (règle hors root, donc valable aussi sous root) et sur le système de
  fichiers réel. Audit des 30 changements de permissions des témoins : aucun autre défaut de ce type.
- Exigence de validation locale : les témoins généraux sont exécutés sous root et sous un compte non-root, dans les
  conditions du job « plan » (extraction partielle, `/usr/bin/python3`, `LANG=C.UTF-8`, sans `PYTHONUTF8`) ; un
  résultat n'est validé que si les deux exécutions réussissent, avec les mêmes témoins (`e2e/recette/LISEZMOI.md`).
- Contrôles : témoins 383 sur 383 sous root et 383 sur 383 sous un compte non-root, mêmes témoins ; 13 mutations
  concernées rejouées sous les deux comptes, 13 sur 13 (2 nouvelles, 11 de la recette nº 4 détectées par les témoins
  des sondes) ; 198 mutations distinctes détectées au total depuis le lot 6B.1 (196 au correctif nº 4, plus 2), sans
  rejeu intégral ; pyflakes ; contrôle de confidentialité. Workflow, garde et application inchangés. Prochaine
  étape : relancer la campagne en prévalidation seule.

## Lot 6B.2a : recette GitHub nº 6 (`3df26f2`), incident et correctif

Recette nº 6, 30 novembre 2026, sur `3df26f2`, prévalidation Windows seule (run 46427786559, job 141879397240) :
plan Ubuntu 383 sur 383 ; prévalidation 11 sur 14, en 30 secondes, sans aucune compilation. Acquis : privilèges de
sauvegarde effectivement retirés par le lanceur ; refus attribuables par ACL (fichier et dossier) ; verrou de
dossier refusé puis levé.
- Levée des ACL en échec : `icacls /remove:d` échouait, refus resté en place. Cause exacte non relevée (sortie
  d'icacls non capturée) ; hypothèse principale : icacls ne peut plus rouvrir l'objet après son propre refus
  (READ_CONTROL, SYNCHRONIZE). Correctif : refus toujours posé par icacls ; objet et descendants énumérés (toute
  erreur d'énumération bloquante) et leurs DACL sauvegardées en entier avant toute pose ; levée par restauration exacte
  (`SetSecurityInfo` sur un descripteur ouvert en intention de sauvegarde, héritage maîtrisé, privilèges activés
  explicitement, fixtures des témoins seulement), vérifiée par relecture identique puis par les sondes ; diagnostics
  masqués (descripteurs, sortie d'icacls, privilèges du processus qui restaure).
- Verrou de fichier lu par Git Bash : le runtime MSYS2 ouvre en lecture avec l'intention de sauvegarde et un partage
  total, sans traitement de la violation de partage ; sur le runner, Windows laisse passer un détenteur qui ne fait
  que lire, pas un détenteur qui écrit (observation publiée concordante). Aucune fuite : le garde avait réellement lu,
  inspecté puis copié le contenu. Nouveau témoin de verrou en écriture (refus exigé) ; verrou en lecture conservé
  (copie validée identique octet pour octet, ou refus attribuable ; refus exigé si la lecture est réellement
  impossible) ; les deux contextes de privilèges sont comparés en diagnostic.
- Garde : décalage possible entre l'inspection de la source et sa copie. Désormais : structure de la source
  contrôlée (aucun lien copié), copie dans un dossier neuf et privé à côté du dossier validé, inspection complète de
  cette copie (refus immédiat si sa structure est invalide), validation de cette seule copie ; toute erreur est un refus
  explicite, sans dossier validé, et la copie privée est supprimée. Aucun contrôle natif supplémentaire.
- Masquage : 9 occurrences du dossier temporaire restées en clair (formes longue et 8.3, séparateurs doublés).
  Désormais motif de préfixe, et variantes littérales longue et courte (dont le nom court du dossier), séparateurs et
  forme MSYS.
- Contrôles : témoins 411 sur 411 sous root et 411 sur 411 sous un compte non-root (mêmes témoins) ; 16 témoins
  Windows en prévalidation, éprouvés en simulation (16 sur 16 avec un verrou réellement bloquant ; garde affaibli,
  garde qui valide l'illisible ou garde hors délai : échecs attendus) ; 22 mutations nouvelles, plus les mutations du
  garde et du déroulé rejouées (sous les deux comptes pour le garde), toutes détectées ; 220 mutations distinctes
  détectées au total depuis le lot 6B.1, sans rejeu intégral ; ShellCheck, pyflakes, contrôle de confidentialité.
  Workflow et application inchangés. Non éprouvés hors d'un runner Windows : descripteurs de sécurité, verrou en
  écriture, formes des chemins, `cygpath` et `mktemp` dans le garde. Prochaine étape : campagne en prévalidation seule.

## Lot 6B.2a : recette GitHub nº 7 (`0fe385f`), incident et correctif

Recette nº 7, 30 novembre 2026, sur `0fe385f`, prévalidation Windows seule (run 46465353798, job 142012714292) :
plan Ubuntu 411 sur 411 ; prévalidation 14 sur 16, sans aucune compilation. Acquis : tous les refus du garde, tous
les verrous (dont le verrou en écriture), levée effective des deux restrictions par ACL (chemins de nouveau lisibles).
- Levée des ACL en échec à la vérification : les DACL restaurées ne différaient des DACL sauvegardées que par le
  drapeau AI (SE_DACL_AUTO_INHERITED), sur les trois objets concernés. Les fixtures, créées par Python, n'avaient
  jamais reçu de DACL écrite par SetSecurityInfo, qui pose ce drapeau sur toute DACL qu'il écrit (propagation
  automatique des ACE héritables, comportement documenté par Microsoft). Correctif : normalisation des fixtures avant
  la sauvegarde de leur DACL ; chacune est réécrite à l'identique (dossiers d'abord) par la fonction qui sert à la
  restaurer, puis relue. Seul l'ajout de AI est admis ; entrées (ordre compris), protection et autres drapeaux doivent
  être identiques, sinon la normalisation est bloquante et le refus n'est pas posé. La comparaison après restauration
  reste stricte ; garde, verrous et mécanisme de restauration inchangés. Une ligne de diagnostic par objet montre la
  DACL avant et après normalisation.
- Masquage : une occurrence restée en clair, `/tmp/fontshift-temoins-…`, forme que `cygpath -u` donne au dossier
  validé dans le garde (Git Bash monte le dossier temporaire Windows sur `/tmp`). Le motif de masquage reconnaît
  désormais aussi cette racine, pour les seuls chemins menant au dossier unique des témoins.
- Contrôles : témoins 430 sur 430 sous root et 430 sur 430 sous un compte non-root (mêmes témoins) ; 16 témoins
  Windows en prévalidation, éprouvés en simulation avec ajout de AI à toute DACL écrite (14 sur 16 avec le code de
  `0fe385f`, soit l'incident reproduit ; 16 sur 16 avec le correctif, avec ou sans ajout de AI) ; 10 mutations
  nouvelles et 9 mutations concernées rejouées sous les deux comptes, toutes détectées ; 230 mutations distinctes
  détectées au total depuis le lot 6B.1, sans rejeu intégral ; pyflakes, contrôle de confidentialité. Workflow,
  garde et application inchangés. Comportement réel de SetSecurityInfo pendant la normalisation à éprouver par la
  prochaine campagne en prévalidation seule.

## Lot 6B.2a : recette GitHub nº 8 (`2710045`), niveau 1 validé

Recette nº 8, 30 novembre 2026, sur `2710045`, prévalidation Windows seule (run 46476024922, conclusion « success ») :
plan Ubuntu 430 sur 430 (24 secondes) ; prévalidation 16 sur 16 sur un vrai runner `windows-2025`, en 25 secondes
(témoins 16 secondes), sans aucune compilation ; jobs de compilation et de scénario sautés comme prévu.
- DACL des fixtures normalisées puis restaurées à l'identique sur les trois objets (3 sur 3), chemins de nouveau
  lisibles ; aucun chemin temporaire resté en clair dans le journal.
- Le niveau 1 (gardes des artefacts et témoins des lectures impossibles sous Windows) est validé définitivement et
  clos : gardes et témoins des gardes ne sont plus modifiés sans incident réel. Une prévalidation réussie ne valide
  pas la recette native.

## Lot 6B.2b : banc Windows à vide (niveau 2), implémentation

Plan de conception validé (arbitrages A1 à A10), implémenté avec cinq ajustements : job borné à 45 minutes ;
`pip check` limité aux paquets épinglés (un constat d'un paquet préinstallé étranger aux exigences est signalé sans
être bloquant, aucun contrôle des dépendances épinglées assoupli) ; nettoyage après échec provoqué limité aux
processus identifiés comme ceux du banc, y compris si l'enfant s'interrompt avant d'écrire tous ses PID, et absence
de stratégie de journalisation résiduelle vérifiée ; shell de session absent : partiel accepté au niveau 2, arbitrage
obligatoire avant toute campagne NSIS ; succès du banc seulement si chaque contrôle attendu figure une seule fois avec
un statut admis (aucun succès par omission).
- Case `windows_a_vide` (décochée par défaut) : impose la prévalidation, n'ajoute jamais de scénario attendu. Job
  `banc-windows-a-vide` sur `windows-2025`, après une prévalidation réussie du même run, indépendant des scénarios
  (ni la compilation ni le résumé ne l'attendent) ; ni Node, ni rustup, ni clé, ni installeur, ni cache, ni secret ;
  outils installés par la même ligne que le job `windows` ; nettoyage et garde des résultats `always()` ; artefact
  `banc-windows-a-vide`, hors du motif que télécharge le résumé.
- `banc_windows.py` : 17 contrôles exécutés par les fonctions de la recette native (environnement, privilèges, shell
  de session, Selenium, tauri-driver 2.1.0, moteur WebView2 et pilote exact, `/status` des deux pilotes, observateur
  sur leurs processus réels, registre, Windows Installer en lecture seule, journalisation de Windows Installer, TLS
  en quatre temps, nettoyage après un échec provoqué, nettoyage final) ; chacun exige une valeur relue égale à
  l'attendue. Aucun installeur, aucune application de substitution, aucune session WebDriver. Critères des privilèges
  et des contraintes de noms, commande et port de tauri-driver identiques à ceux de la recette native (témoin
  statique). Rapport distinct : scénario inconnu du résumé, « recette-native » et dix autres limites toujours non
  couvertes ; résumé d'étape « ne valide pas la recette native ».
- Inchangés : application, gardes acquis et leurs témoins, scénarios natifs, `windows.py`, `commun.py`,
  `nettoyage_windows.py`, `preparer.py`, `resume.py`, chemins Linux.
- Finition après revue : processus de l'enfant interrompu arrêtés quoi qu'il arrive (bloc `finally`), même si
  `nettoyage_windows.py` échoue ou dépasse son délai ; leur identité (PID, date de création, parent, nom, exécutable)
  est conservée dans l'état du banc et revérifiée sur un relevé récent et valide de l'observateur avant chaque arrêt,
  de nouveau par le nettoyage final (identification refaite si elle est absente ou partielle, identités établies
  conservées, défauts d'identification rapportés), jamais un processus étranger au banc ; fenêtre de course
  résiduelle de taskkill (arrêt par PID) acceptée sur le runner jetable ; absence de processus résiduels conclue seulement sur un tel relevé ; banc réussi : son rapport doit
  figurer, avec un verdict réussi, dans le dossier validé par le garde avant le dépôt (`--verifier-depot`).
- Contrôles : témoins 516 sur 516 sous root et 516 sur 516 sous un compte non-root (mêmes témoins ; 86 de plus que
  `2710045`, avec les témoins du workflow étendus : plan, graphe, structure du job, rapport non confondable,
  équivalence avec la recette native, verdict, processus du banc, arrêt revérifié, relevé frais, rapport déposé,
  pip check) ; 65 mutations nouvelles, 9 recalées (ancres devenues ambiguës ou déplacées) et les mutations existantes
  directement concernées, rejouées sous les deux comptes, toutes détectées ; 295 mutations distinctes détectées au total
  depuis le lot 6B.1, sans rejeu intégral ; actionlint, pyflakes, contrôle de confidentialité.
- Non éprouvé hors d'un runner Windows : chaque contrôle d'exécution du banc (il lit l'état réel de Windows). Prochaine
  étape : campagne « banc seul » (case `windows_a_vide`, prévalidation comprise). Un banc réussi ne valide pas la
  recette native.

## Lot 6B.2b : recette GitHub nº 9 (`f5525d7`), banc à vide, incident et correctif

Recette nº 9, 1er décembre 2026, sur `f5525d7`, banc à vide (run 46603654832) : plan Ubuntu 516 sur 516 ; prévalidation
Windows 16 sur 16 ; banc 15 sur 17, sans aucune compilation de Fontshift. Acquis : shell de session présent
(explorer.exe) ; Selenium, 17 dépendances conformes ; tauri-driver 2.1.0 compilé en 60 secondes ; moteur WebView2 et
msedgedriver de sa version exacte (157.0.4341.60, signature Microsoft valide) ; `/status` des deux pilotes,
observateur, TLS en quatre temps, nettoyage après interruption et nettoyage final ; garde et dépôt des 6 fichiers.
Deux contrôles échoués, `privileges` et `windows-installer` : deux défauts de `windows.py`, non du runner. Ces deux
fonctions servent aussi à la recette native, qui aurait échoué de même.
- `privileges` : « élevé False » alors que le jeton était élevé. `whoami` était appelé sans chemin, donc cherché par
  PowerShell dans `PATH` ; sous Git Bash, `Git\usr\bin` y précède System32 et contient le whoami de GNU coreutils,
  qui ignore `/groups` (sortie vide ; Windows PowerShell 5.1 n'examine pas le code de sortie d'un programme externe).
  Correctif : groupe Administrateurs actif lu sur le jeton effectif (`WindowsPrincipal.IsInRole`), niveau
  d'intégrité lu par `System32\whoami.exe` (chemin absolu, sortie CSV, code de sortie contrôlé) ; « élevé » exige les
  deux ; `administrateur`, `integrite` et `FilterAdministratorToken` relevés au contexte et affichés au détail du
  banc. Critère du contrôle inchangé (identique à la recette native).
- `windows-installer` : `InvokeMethodOnNull` sur la collection de `RelatedProducts` (GUID inconnu). La StringList,
  renvoyée par un bloc de script, était déroulée par PowerShell (vide : `$null` ; un élément : une chaîne ; plusieurs :
  un tableau) : `Count` ne pouvait être lu dans aucun cas. Correctif conforme à Microsoft (`Count` à ne lire que sur
  une StringList existante et non vide ; parcours recommandé par For Each) : StringList affectée directement, existence
  vérifiée (collection absente : erreur explicite), parcours par énumération, ni `Count` ni `Item`. Collection vide :
  `[]` ; non vide : un élément par produit ; erreur COM : erreur. Contrôle du banc : première erreur des tentatives
  positives conservée au détail ; négatif (GUID aléatoire) évalué indépendamment, son erreur fait échouer le contrôle
  sans masquer le résultat du positif.
- Contexte d'élévation du runner. Observations établies : UAC actif (`EnableLUA` 1), élévation des administrateurs
  sans invite (`ConsentPromptBehaviorAdmin` 0), session 2, compte `runneradmin` (job du banc) ; Administrateur intégré
  (RID 500), groupe Administrateurs actif, intégrité élevée S-1-16-12288 (job de prévalidation du même run, whoami du
  système) ; dans le job du banc, import de l'autorité dans le magasin de la machine et écriture dans HKLM réussis. La
  formulation « UAC désactivé » des documents antérieurs était inexacte ; elle est rectifiée (lot 6B.2a ci-dessus,
  `LISEZMOI.md`, commentaire des témoins, scénario natif et limite `uac-dialogue`). Hypothèses à confirmer : jeton non
  filtré parce que le compte intégré échappe au mode d'approbation Administrateur (`FilterAdministratorToken`, relevé
  à partir de ce correctif) ; aucun dialogue lors d'une installation par machine (msiexec) ou par utilisateur (NSIS),
  attendu d'un jeton déjà élevé (recette native) ; StringList vide, et non absente, pour un GUID inconnu (prochain
  passage du banc ; sinon échec explicite du négatif) ; positif sur un produit réellement installé, non prouvé par ce
  run (erreurs des tentatives alors comptées sans détail).
- Contrôles : témoins 523 sur 523 sous root et 523 sur 523 sous un compte non-root (7 de plus : scripts PowerShell
  des deux fonctions capturés, détail des privilèges, première erreur du positif, négatif indépendant) ; avec le code
  de `f5525d7`, ces 7 témoins échouent (défauts décelés statiquement) ; 11 mutations (6 du diagnostic, 5 des
  ajustements) sous les deux comptes, toutes détectées ; 306 mutations distinctes détectées au total depuis le lot
  6B.1, sans rejeu intégral ; actionlint, pyflakes, contrôle de confidentialité. Quinze contrôles réussis, gardes,
  nettoyage, workflow, chemins Linux et application inchangés.
- Effet réel à prouver par le prochain passage du banc : `privileges` réussi (Administrateurs actifs True, intégrité
  S-1-16-12288) ; `windows-installer` réussi (positif : ProductState 5 et code présent dans `RelatedProducts` ;
  négatif : -1 et `[]`). Un banc réussi ne valide pas la recette native.

## Lot 6B.2b : recette GitHub nº 10 (`6f8d195`), niveau 2 validé et clos

Recette nº 10, 1er décembre 2026, sur `6f8d195`, banc à vide (run 46620953634, conclusion « success ») : plan Ubuntu
523 sur 523 ; prévalidation Windows 16 sur 16 ; banc 17 sur 17, verdict réussi (chaque contrôle attendu présent une
seule fois avec un statut admis), rapport présent dans le dossier validé avant le dépôt.
- `privileges` réussi : élevé True, Administrateurs actifs True, intégrité S-1-16-12288 (`System32\whoami.exe`),
  `EnableLUA` 1, `ConsentPromptBehaviorAdmin` 0, `FilterAdministratorToken` absent, session 2.
- `windows-installer` réussi : positif sur un produit réellement installé, retrouvé par son paquet en cache
  (ProductState 5, son code présent dans `RelatedProducts`) ; négatif sur un GUID aléatoire (ProductState -1,
  `RelatedProducts` `[]`). Hypothèses de la recette nº 9 confirmées : StringList vide (et non absente) pour un GUID
  inconnu ; énumération For Each effective.
- Les quinze autres contrôles réussis de nouveau, dont l'échec provoqué et le nettoyage final.
- Le niveau 2 (banc Windows à vide) est validé et clos : le banc et ses témoins ne sont plus modifiés sans incident
  réel. Un banc réussi ne valide pas la recette native.

## Lot 6B.2b : recette native NSIS nº 11 (`6f8d195`), session WebDriver non créée, correctif

Recette nº 11, 1er décembre 2026, sur `6f8d195`, NSIS (run 46624156480, job 142567632614) : plan 523 sur 523 ;
prévalidation 16 sur 16 ; compilation de A et B, garde et dépôt conformes ; 8 contrôles natifs réussis (contexte,
empreintes, TLS sans puis avec l'autorité, pilote msedgedriver 157.0.4341.60 de la version exacte du moteur relu après
l'installation, manifeste, A installée, autorité retirée). Arrêt à la première session WebDriver, environ 60 secondes
après la demande : `SessionNotCreatedException`, « DevToolsActivePort file doesn't exist ».
- Artefact original (empreinte identique à celle publiée par le job) : `windows-nsis-driver-1.log` vide par
  construction (tauri-driver envoie la sortie standard de msedgedriver vers `null`) ; `serveur.log` : deux requêtes
  `GET /updates/latest.json`. La première est celle du contrôle « manifeste » (lecture unique, sans nouvelle tentative) ;
  le banc n'interroge pas autrement le serveur avant la session (attente `/_log`, deux poignées de main TLS sans
  requête). La seconde vient donc de Fontshift A lancée par msedgedriver : seule la commande `updater_check`,
  appelée par le frontend 4 secondes après le montage de la fenêtre principale, interroge le manifeste, et NSIS `/P`
  sans `/R` ne lance pas l'application. Établi : WebView2 a été créé, le frontend chargé et exécuté, l'application a
  vécu au moins 4 secondes ; msedgedriver n'a pourtant trouvé aucun point de débogage dans le dossier qu'il surveille.
  L'hypothèse d'un WebView2 jamais initialisé est réfutée.
- Variantes encore ouvertes (aucune n'est établie ni réfutée avant une exécution réelle) : surcharge du dossier de
  données par `WEBVIEW2_USER_DATA_FOLDER` non appliquée (`DevToolsActivePort` écrit dans le dossier de Tauri) ; port
  de débogage de `WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS` non transmis au navigateur (Microsoft documente un ajout aux
  arguments de l'application, que wry fixe toujours ; des rapports tiers non vérifiés affirment l'inverse pour les
  moteurs récents) ; lancement hors du mode WebView2. Les lignes de commande de `fontshift.exe` et de
  `msedgewebview2.exe`, non relevées par ce run, les départageront.
- Défaut de nettoyage prouvé : `Pilote` ne rendait aucune instance après l'échec de `webdriver.Remote` ; tauri-driver
  et msedgedriver vivaient encore à la fin du job (arrêtés par GitHub).
- Correctif :
  - `commun.Pilote` : session non créée → tauri-driver arrêté (terminate, puis kill au-delà de 5 s, terminaison
    confirmée par le code de retour relu après kill) ; un échec ou une terminaison non confirmée est joint en note à
    l'erreur de session, toujours propagée intacte. Paramètre `options_webview` (Windows) transmis en
    `tauri:options.webviewOptions` ; sans lui, capacités identiques (chemins Linux inchangés en fonctionnement
    normal). `texte_erreur()` restitue les notes : l'arrêt de chaque scénario (Windows, .deb, AppImage) les reporte.
  - Profil réel (B4) : chaque session Windows reçoit `webviewOptions.userDataFolder` égal au dossier que Tauri passe à
    WebView2 (`%LOCALAPPDATA%\app.fontshift.converter`, où WebView2 crée `EBWebView`) ; msedgedriver surveille alors,
    par construction, le dossier de l'application, et les sessions A et B comme la relance native par l'installeur
    partagent un seul profil.
  - Preuves d'une session non créée (`session-N-non-creee`) : erreur et notes ; terminaison effective des pilotes lancés
    depuis la demande, conclue sur relevé frais ; processus de l'application, de WebView2 (désormais observés) et des
    pilotes, rattachés au banc par leur chaîne de parents (exécutable et ligne de commande des seuls processus du
    banc) ; profil ; `DevToolsActivePort` du dossier imposé, relevé après l'arrêt des pilotes (son absence ne prouve
    pas qu'il n'a jamais existé ; présent : contenu et écriture postérieure ou non à la demande) ; requêtes du serveur.
    Aucune erreur du relevé ne masque l'erreur de session.
  - Aucun argument Chromium, aucune modification de l'application, du workflow, des gardes ni des contrôles acquis.
- Conditions de validation : B4 ne sera intégralement validé qu'après la relance native de B par l'installeur et le
  contrôle `preferences-B` (préférences et langue conservées), pas à la seule création de la session A. Point de
  vigilance : un processus WebView2 aux options différentes encore actif sur le profil partagé ferait échouer la
  création suivante (`ERROR_INVALID_STATE`) ; le parcours arrête les pilotes après la fermeture de A et B relancée
  avant la session B, et les processus WebView2 sont désormais observés. Hypothèses à confirmer : `LOCALAPPDATA`
  désigne le dossier connu LocalAppData ; msedgedriver ne supprime pas un dossier qu'il n'a pas créé ; l'objet de
  tâche de tauri-driver arrête msedgedriver (`pilotes_termines`).
- Contrôles : témoins 534 sur 534 sous root et 534 sur 534 sous un compte non-root (11 de plus) ; avec le code de
  `6f8d195`, ces 11 témoins échouent ; 25 mutations ciblées (14 de la proposition, 11 des ajustements), toutes détectées
  sous les deux comptes ; 331 mutations distinctes détectées au total depuis le lot 6B.1, sans rejeu intégral ;
  actionlint, pyflakes, contrôle de confidentialité. Prochaine étape : nouvelle recette native NSIS.

## Lot 6B.2b : recette native NSIS nº 12 (`9f9242c`), port de débogage absent, mode d'attachement

Recette nº 12, 1er décembre 2026, sur `9f9242c`, NSIS (run 46674121845) : plan 534 sur 534 ; prévalidation 16 sur 16 ;
compilation et installation de A réussies ; même arrêt à la première session WebDriver, 60 secondes après la demande :
`SessionNotCreatedException`, « DevToolsActivePort file doesn't exist ».
- Artefact original (SHA-256 `511fc5fd27b63b3c16e309af69d5ecea2ff2a7749becde026c00b7d65b9a39a6`, conforme à celui publié
  par le job), preuve `session-1-non-creee` : 370 relevés, 0 erreur, 0 ligne illisible ; `releve_frais` et
  `pilotes_termines` vrais. Chaîne réelle : tauri-driver → msedgedriver 157.0.4341.60 → `fontshift.exe` (+0,3 s) →
  navigateur `msedgewebview2.exe` (+1,2 s) → crashpad, réseau, GPU, stockage, rendu (+6,1 s) ; tous rattachés au banc,
  pilotes et application terminés à +60,5 s (C1 confirmé : plus d'orphelin ; C2 confirmé sur le chemin d'échec).
- Établi : `fontshift.exe` n'a reçu aucun argument (msedgedriver n'a rien placé sur sa ligne de commande : hypothèse P2
  réfutée) ; la ligne de commande complète du navigateur ne porte ni `--remote-debugging-port`, ni
  `--remote-debugging-pipe`, ni `--enable-automation` : seulement les arguments par défaut de wry 0.57.3
  (`--disable-features=msWebOOUI,msPdfOOUI,msSmartScreenProtection`, `--autoplay-policy=no-user-gesture-required`) et
  ceux de WebView2. Profil effectif `%LOCALAPPDATA%\app.fontshift.converter\EBWebView` (B4 conforme). WebView2
  fonctionnait (rendu à +6,1 s, deux requêtes du manifeste) ; aucun port n'a été ouvert, d'où l'absence de
  `DevToolsActivePort`.
- Non établi : le canal par lequel msedgedriver transmet le port en mode lancement. Microsoft documente
  `WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS` comme ajouté aux arguments de l'application (wry les fixe toujours) ; ni Tauri
  2.12.7, ni tauri-runtime-wry 2.12.5, ni wry ne touchent à cette variable. msedgedriver ne l'a donc pas transmise, ou
  elle n'a pas été appliquée (hypothèse P1, indécidable ici : tauri-driver envoie la sortie de msedgedriver vers `null`,
  et l'environnement des processus n'est pas relevé, par confidentialité).
- Constat de code : tauri-plugin-updater 2.14.1 transmet les arguments du processus courant à l'installeur (`/ARGS`
  pour NSIS, `LAUNCHAPPARGS` pour le MSI) lors d'une relance après installation.
- Correctif (option B, mode d'attachement documenté par Microsoft ; option A, `tauri:options.args` en mode lancement,
  écartée : plus courte, mais dépendante de l'emplacement où msedgedriver attend `DevToolsActivePort`, non documenté
  et inobservable, avec un échec indistinct du précédent) :
  - `commun.Pilote(adresse_debogage=…)` : capacités `browserName` `webview2` et `ms:edgeOptions.debuggerAddress`, que
    tauri-driver 2.1.0 transmet telles quelles sans `tauri:options` ; capacités Linux inchangées ; `options_webview`
    retiré.
  - `ScenarioWindows.lancer` : port 9223 libre (attente bornée à 15 s), application installée lancée par le banc avec
    le seul commutateur d'hôte `--edge-webview-switches=--remote-debugging-port=9223` (prioritaire sur les arguments
    de l'application, traité en dernier) et l'environnement du banc, sans variable `WEBVIEW2_*` ajoutée ni dossier
    imposé (B4 par construction) ; référence du processus conservée ; `/json/version` attendu 60 s ; réponse validée
    (`controle_debogage`) ; session attachée. Tout échec passe par `preuve_session_non_creee`.
  - `controle_debogage` (preuve `session-N-debogage`, consignée dans tous les cas, sans l'identifiant du point
    d'accès) : moteur (« Browser ») de la version exacte du pilote ; `webSocketDebuggerUrl` sur 127.0.0.1 et ce port ;
    écoute du port (Get-NetTCPConnection) limitée à la boucle locale et tenue par un seul processus ; ce processus est
    le navigateur WebView2 dont le parent est l'application lancée, encore active, d'après un relevé frais. Toute
    non-conformité arrête la session avant WebDriver, avec un message explicite.
  - Fin de scénario, succès ou échec, y compris avant toute session WebDriver (`fermer_debogage`, appelé même si
    l'arrêt de l'application échoue) : applications lancées par le banc encore actives arrêtées avec leurs processus,
    puis absence de toute écoute TCP sur le port relue en IPv4 et IPv6 (Get-NetTCPConnection : toutes les écoutes de la
    machine, filtrées sur le port ; 15 s au plus ; écoutes restantes consignées sinon). Un relevé en échec (cmdlet en
    erreur, sortie vide ou de forme invalide) ne vaut jamais absence : fermeture non confirmée, contrôle en échec.
    Nouveau contrôle obligatoire `port-debogage-ferme` des scénarios Windows.
  - Débogage limité au banc : ni `tauri.conf.json` ni `preparer.py` n'ouvrent de port (témoin statique) ; application,
    workflows, gardes, `windows.py`, `parcours_windows.py`, `preuve_relance`, observateur et chemins Linux inchangés.
- Transmission du commutateur à B : le greffon passe les arguments de A à l'installeur, B relancée par l'installeur
  reprend le commutateur de recette et rouvre le port. La preuve de relance native n'en dépend pas : le parent de B reste
  l'installeur (ou le shell de session pour NSIS), aucun lancement par le banc entre le clic et la preuve, et
  l'installeur reste reconnu par `/P /UPDATE /R`. Avant la session sur B, le parcours arrête B relancée et le banc attend
  la libération du port. Effet secondaire favorable : A et B ont les mêmes options WebView2 sur le profil partagé. La
  relance d'une application lancée sans débogage (poste client) reste à confirmer au lot 6C.
- Conditions de validation : `lancement-A` réussi avec un moteur de session égal au pilote ; preuve `session-1-debogage`
  conforme ; `redemarrage` réussi ; `preferences-B` réussi (B4 alors intégralement validé) ; `port-debogage-ferme`
  réussi. En cas d'échec, la preuve montre les lignes de commande de `fontshift.exe` et du navigateur.
- Contrôles : témoins 544 sur 544 sous root et 544 sur 544 sous un compte non-root (10 de plus que `9f9242c` : 4 du mode
  d'attachement, 6 des ajustements) ; 41 mutations ciblées (21 du mode d'attachement, recalées sur le code final, et 20
  des ajustements), toutes détectées sous les deux comptes ; 40 sont nouvelles (la 41e reprend à l'identique une
  mutation de la recette nº 11). Revue de `822f575` : la fermeture du port était conclue sur une sonde IPv4 seule, alors
  que l'écoute `::1` est admise ; corrigée (absence d'écoute relue en IPv4 et IPv6, échec du relevé distingué d'une
  absence) et vérifiée par 12 mutations de la fermeture (5 recalées, 7 nouvelles), toutes détectées sous les deux
  comptes. Soit 378 mutations distinctes détectées au total depuis le lot 6B.1, sans rejeu intégral ; actionlint,
  pyflakes, contrôle de confidentialité. Prochaine étape : nouvelle recette native NSIS.

## Lot 6B.2b : correction de confidentialité de `masquer.py` (recette nº 12)

Défaut préexistant, mis au jour par un témoin du garde tombé une fois en échec lors des mutations sous le compte
non-root (« lecture impossible : diagnostics … masqués : SID et matière de clé ») : `masquer.py` ne masquait une suite
base64 de 40 caractères ou plus que si elle comptait au plus un « / » pour 16 caractères (règle destinée à garder les
chemins lisibles). Une ligne de clé plus chargée en « / » restait donc lisible.
- Établi : le témoin produisait une clé PEM factice aléatoire à chaque exécution ; sa première ligne de 64 caractères
  restait lisible dès 5 « / » (0,32 % des tirages sur 100 000, cause unique de l'échec). Sur 300 000 clés aléatoires
  uniformes, l'ancienne règle laissait lisibles 0,34 % des lignes PEM de 64 caractères et 2,6 % des fragments de 40.
  Limite réelle, pas seulement du témoin : `package-lock.json` contient une empreinte d'intégrité base64 à quatre
  « / » consécutifs que l'ancienne règle laissait lisible.
- Correction (`masquer.py` seul) : le nombre de « / » n'entre plus en compte. Une suite à casse mêlée et à chiffres
  n'est laissée lisible que si elle a la structure d'un chemin : au moins un « / », chaque élément (entre « / »,
  « _ », « - » ou « = ») de la forme d'un mot (minuscules et chiffres ; sigle en majuscules suivi ou non de chiffres ;
  mots accolés, chiffres en fin seulement, comme `AppData`, `WebView2`, `macOS`) et 4 caractères par élément en
  moyenne au moins. Une matière de clé, même chargée en « / », y laisse des éléments de forme aléatoire ou trop courts.
  Les empreintes hexadécimales (une seule casse) restent lisibles comme avant.
- Mesures (règle finale, deux séries de 300 000 clés aléatoires uniformes) : un seul fragment de 40 caractères sur
  600 000 pris pour un chemin, aucune ligne de 64 ; sur des suites artificiellement chargées en « / » (un sur trois à
  un sur douze), au plus 2,3 pour 10 000 fragments de 40 caractères et 1 pour 100 000 lignes de 64. Sur les données réelles : artefact de la recette nº 12 masqué à
  l'identique ; dans les fichiers du dépôt, seule l'empreinte d'intégrité ci-dessus devient masquée ; aucun chemin
  réel ou synthétique éprouvé (Linux, Windows en « / », `AppData`, paquets, `site-packages`, `refs`) n'est masqué.
- Limites inchangées, à arbitrer séparément si nécessaire : un fragment de moins de 40 caractères n'est pas détecté ;
  une suite sans aucun chiffre reste lisible (règle d'origine, qui garde lisibles les identifiants) : cause de presque
  toutes les suites aléatoires encore lisibles, soit environ 0,1 % des fragments de 40 caractères et 2 lignes PEM de 64
  sur 100 000. Les en-têtes
  (PEM, minisign) restent bloqués par le garde, indépendamment du masquage.
- Témoins déterministes : fixtures dérivées d'une graine fixe (sha256 en chaîne, « / » placés à la main), identiques
  d'une exécution à l'autre. `LIGNE_DEFAUT` reproduit exactement le défaut (ligne PEM de 64 caractères à 5 « / ») ;
  `LIGNE_CHARGEE` (16 « / »), `FRAGMENT_40` (3 « / ») et `ELEMENTS_COURTS` (éléments en forme de mots, de 3 caractères)
  complètent. Le témoin du garde concerné utilise désormais `PEM_FIXE` au lieu de la clé aléatoire. Nouveaux témoins :
  préconditions des fixtures (lisibles par l'ancienne règle) ; bloc PEM masqué ligne par ligne ; fragments isolés dans
  un diagnostic (jeton, variable d'environnement, sortie tronquée, clé minisign, éléments courts) masqués, texte,
  chemin et empreintes conservés ; chemins, empreintes et identifiants légitimes conservés.
- Contrôles : témoins 548 sur 548 sous root et 548 sur 548 sous un compte non-root (4 de plus) ; 9 mutations
  directement concernées (règle des chemins, séparateurs, forme des mots, longueur des éléments, longueur minimale des
  jetons, masquage des diagnostics, fixture du défaut), toutes détectées sous les deux comptes ; 387 mutations
  distinctes détectées au total depuis le lot 6B.1, sans rejeu intégral ; pyflakes, contrôle de confidentialité. Ni le
  mode d'attachement, ni le contrôle du port, ni l'application, ni les workflows ne sont modifiés.

## Lot 6B.2b : recette native NSIS nº 13 (`f059754`), preuve de relance en mode d'attachement

Recette nº 13, 1er décembre 2026, sur `f059754`, NSIS (run 46735932243) : 27 réussis, 1 échoué, 0 partiel, 4 non
couverts. Mode d'attachement validé sur A et sur B (deux preuves `session-N-debogage` conformes) ; conversion réelle,
refus de la signature altérée, téléchargement, installation explicite, persistance des préférences et fermeture du port
en IPv4 et IPv6 (`port-debogage-ferme`) réussis.
- Seul échec : `redemarrage`, « pilote WebDriver non terminé avant la relance (tauri-driver.exe pid 6916) ».
  Filiation conforme : A (PID 3412, lancée par le banc) → installeur NSIS (PID 8848, enfant de A, arguments
  `/P /UPDATE /R /ARGS` avec le commutateur de recette) → B (PID 9152, enfant direct de l'installeur, même commutateur) ;
  B vivante après 5 s, sous le compte du banc, manifeste demandé. Observateur : 367 relevés, 0 erreur, 0 ligne
  illisible.
- Dates présentes dans le rapport (preuve `processus`) : créations exactes (date de création Windows) de l'installeur
  à 1796156860,315 et de B à 1796156862,484 ; fins en bornes supérieures (premier relevé sans le processus) : A à
  1796156860,382, tauri-driver (PID 6916) et msedgedriver (PID 4452) à 1796156862,694, soit 0,21 s après la création
  de B. Date reconstituée : le clic, absent du rapport, entre 1796156860,132 et 1796156860,315 (installeur trouvé après
  le clic ; arrêt des pilotes décidé « 0.2 s après le clic », une fois A observée terminée). Non consignée par
  `f059754` : la fraîcheur du relevé précédant la preuve.
- Cause : le critère « pilotes terminés avant la création de B » venait du mode lancement, où msedgedriver lançait
  l'application. En mode d'attachement, le banc lance l'application et les pilotes ne lancent jamais rien ; le parcours
  arrête les pilotes après la fermeture de A sans retenir l'installeur, qui relance B sans attendre : l'ordre entre la
  fin des pilotes et la relance n'est pas maîtrisé, et la borne supérieure de l'observateur ne le tranche pas.
- Correctif (`windows.preuve_relance`, sans tolérance temporelle, sans attente ajoutée ni ralentissement de
  l'installeur) :
  - aucun pilote lancé après le clic (inchangé) ;
  - tous les pilotes terminés au moment de la preuve (observés absents dans le relevé), donc avant toute nouvelle
    session ; le détail donne l'écart observé entre leur fin et la relance ;
  - aucun processus observé lancé par le banc ou par un pilote après le clic, B ou autre (généralise l'ancien contrôle
    du seul parent de B) ;
  - filiation positive de B inchangée (installeur du greffon ; NSIS : shell de session ; MSI : Windows Installer,
    pendant l'installation) ;
  - fraîcheur : le retour de l'`attendre_releve()` déjà présent avant la preuve est transmis à `preuve_relance`
    (`releve_frais`, défaut défavorable) ; sans fraîcheur confirmée, aucun succès (échec explicite).
- Recoupement avec l'historique réel du rapport (preuve `processus` : relevé pris juste après le contrôle, processus
  vivants ou terminés depuis 30 s avant le clic), la date du clic
  balayée au millième sur tout l'intervalle possible (21 941 dates, des lancements du banc à l'installeur) : l'ancien
  critère redonne exactement le message du rapport, pour toutes les dates ; le critère corrigé réussit pour toutes
  (« relancée par l'installeur lancé par le greffon », fin des pilotes « au plus tard +0.2 s par rapport à la
  relance ») ; sans fraîcheur confirmée, il échoue pour toutes. Aucun processus lancé par le banc ou par un pilote
  après le clic (A, tauri-driver et msedgedriver sont antérieurs).
- Contrôles : témoins 554 sur 554 sous root et 554 sur 554 sous un compte non-root (6 de plus que `f059754`) ;
  10 mutations ciblées (6 du critère de terminaison et des lancements après le clic, 4 de la fraîcheur), toutes
  détectées sous les deux comptes ; 397 mutations distinctes détectées au total depuis le lot 6B.1, sans rejeu
  intégral ; pyflakes, contrôle de confidentialité. Prochaine étape : nouvelle recette native NSIS.

## Lot 6B.2b : recette native NSIS nº 14 (`983454b`), relance native validée

Recette nº 14, 2 décembre 2026, sur `983454b`, NSIS (run 46902446635, conclusion « success ») : témoins 554 sur 554 ;
prévalidation Windows 16 sur 16 ; contrôles natifs 28 sur 28 réussis, 0 échoué, 0 partiel, 4 non couverts ; garde des
11 fichiers réussie. Artefact : ID 15617071807, SHA-256
`fb63d735dd0ee3c6b367b7264dc9834189de69bfad23a45a7851feecb9c56b8c`.
- Relance native validée : la preuve de relance corrigée après la recette nº 13 (pilotes terminés au moment de la
  preuve, aucun processus lancé par le banc ou par un pilote après le clic, filiation inchangée, relevé confirmé frais)
  réussit en conditions réelles, sans intervention du banc.
- `983454b` est la tête publiée sur GitHub ; la recette MSI nº 15 a été exécutée sur le même commit.

## Lot 6B.2b : recette native MSI nº 15 (`983454b`), preuve complémentaire de relance par Windows Installer

Recette nº 15, 2 décembre 2026, sur `983454b`, MSI (run 46905675600) : 27 réussis, 0 échoué, 1 partiel, 4 non
couverts. Sessions sur A et sur B ouvertes en mode d'attachement (`session-1-debogage` et `session-2-debogage`
conformes) ; conversion réelle, refus de l'artefact altéré, téléchargement, installation explicite, produit unique,
persistance des préférences et fermeture du port en IPv4 et IPv6 (`port-debogage-ferme`) réussis. Artefact original
recoupé (SHA-256 `7db76634adcc4b9001d703c5cee03bd54ad53ecf7e9963c4589ab20435d43202`).
- Seul partiel : `redemarrage`, « origine non prouvée (Windows Installer hors de l'installation en cours) ».
  Filiation : A (PID 8248, lancée par le banc) → client msiexec `/i` du greffon (PID 4164, enfant de A,
  `AUTOLAUNCHAPP=True`, `LAUNCHAPPARGS` conforme) ; B (PID 4384) enfant du service Windows Installer (`msiexec /V`,
  PID 3276) ; B vivante après 5 s, sous le compte du banc, manifeste demandé. Observateur : 321 relevés, 0 erreur,
  0 ligne illisible.
- Dates présentes dans le rapport : créations exactes du client à 1796223332,851 et de B à 1796223333,694 ; fins en
  bornes supérieures (premier relevé sans le processus) : A à 1796223332,931, client à 1796223333,862 ; événements
  MsiInstaller, exacts à la milliseconde : début de transaction (1040) du client 4164 à 1796223332,963, 1033 et 11707 à
  1796223333,726, fin de transaction (1042) du client à 1796223333,769. Journal détaillé (deux copies identiques :
  `TEMP` et `%LOCALAPPDATA%\Temp` désignent ici le même dossier, en écriture courte et longue) : `CLIENTPROCESSID = 4164`,
  `AUTOLAUNCHAPP = True`, `OriginalDatabase` = paquet du client, « Doing action: LaunchApplication » par le serveur
  `(CC:…)` à 14:55:33:691, heure du journal, seulement recopiée dans le détail. Dates reconstituées : le clic, absent,
  balayé sur [1796223332,681 ; 1796223332,851], qui contient la date déduite du détail (installeur « lancé 0.1 s après
  le clic ») ; le dernier relevé où figurait le client, non consigné par `983454b`, seulement borné : antérieur à la
  création de B, d'après le verdict.
- Cause : aucun défaut de l'observateur. `_vivant_certain()` refuse à bon droit : la fin observée du client n'est
  qu'une borne supérieure et son dernier relevé précède la création de B ; l'observateur seul ne peut pas certifier
  que l'installation lancée par le greffon était encore en cours.
- Correctif : preuve complémentaire `windows.transaction_msi`, examinée en MSI seulement, relevé confirmé frais, parent
  de B appartenant à Windows Installer et certainement actif à la création de B. Aucune borne supérieure de fin n'est
  prise pour une preuve de vie.
  - Événements : début (1040) puis première fin (1042) de la transaction du client (PID du msiexec `/i` du greffon)
    pour son paquet (celui de sa ligne de commande), encadrant la création de B ; début postérieur ou égal à la
    création du client, un début antérieur appartenant à un autre processus de même PID ; aucune autre transaction
    commencée ou terminée entre les deux.
  - Journal détaillé : `CLIENTPROCESSID` = ce client, `OriginalDatabase` = ce paquet, `AUTOLAUNCHAPP = True`,
    LaunchApplication exécutée (« Doing action », jamais « Skipping action ») par un serveur dont le PID a pour octet
    faible celui du parent de B. Le journal ne donne que cet octet et n'identifie jamais le PID complet : la preuve
    est refusée si un autre msiexec observé pendant la transaction le partage, et le détail ne prête jamais au journal
    l'identification du parent.
  - Parcours : événements et journaux détaillés lus après la confirmation de fraîcheur, en MSI seulement, journaux lus
    sur place (UTF-16 ou UTF-8 stricts, sans remplacement) ; lecture impossible consignée, sans preuve. Preuve
    `processus` : dernier relevé de chaque processus (`dernier`) désormais consigné.
  - Inchangés : NSIS (transaction jamais examinée), fraîcheur, filiation, pilotes et lancements après le clic.
  - Ajustements après arbitrage : A1, ambiguïté de l'octet faible (3276 = 0xCCC et 3532 = 0xDCC donnaient le même
    journal `CC`) ; A2, début de transaction antérieur à la création du client, auparavant accepté.
  - Limite : seuls les msiexec observés peuvent révéler une ambiguïté d'octet (relevés séparés par une pause de
    150 ms, à laquelle s'ajoute la durée de chaque relevé).
- Recoupement avec l'artefact réel (historique, événements et journal du rapport ; dates reconstituées balayées) :
  l'ancien critère redonne exactement le motif du rapport. Le correctif réussit (transaction du client 4164 de
  1796223332,963 à 1796223333,769, création de B à 1796223333,694, serveur d'octet faible `CC`, celui du parent 3276,
  seul msiexec observé pendant la transaction avec cet octet). Il donne partiel sans journal ou sans événements, échoué
  sans fraîcheur. msiexec du rapport : 3276 (`CC`) et 4164 (`44`) ; 1040 112 ms après la création du client.
  Variantes des données réelles : msiexec 3532 (`CC`) actif pendant la transaction, ou B enfant de 3532 avec le
  service actif, partiel (journal ambigu) ; 3532 terminé avant la transaction, réussi ; 1040 1 ms avant la création du
  client, ou client créé après le 1040 réel, partiel ; 1040 à la création même du client, réussi.
- Contrôles : témoins 562 sur 562 sous root et sous un compte non-root (8 de plus que `983454b`) ; 25 mutations
  ciblées (18 de la preuve complémentaire, de sa lecture et de sa transmission, 7 de A1 et A2), toutes détectées sous
  les deux comptes ; 422 mutations distinctes détectées au total depuis le lot 6B.1, sans rejeu intégral ; pyflakes,
  contrôle de confidentialité strict. Prochaine étape : nouvelle recette native MSI.

## Lot 6B.2b : recette native MSI nº 16 (`527d437`), relance prouvée par le critère historique

Recette nº 16, 2 décembre 2026, sur `527d437`, MSI (run 46933030377, conclusion « success ») : témoins 562 sur 562 ;
prévalidation Windows 16 sur 16 ; contrôles natifs 28 sur 28 réussis, 0 échoué, 0 partiel, 4 non couverts. Artefact :
ID 15634946676, 493 568 octets, SHA-256 `86be1750a5ef4de2c207ea7754e6511bb8faab22311146903b56ee1502b3af70`.
- Relance native prouvée par le critère historique : client msiexec du greffon certainement actif à la création de B
  (`_vivant_certain()`). La preuve complémentaire par la transaction Windows Installer n'a pas été sollicitée.

## Lot 6B.2b : campagne combinée NSIS et MSI nº 17 (`527d437`)

Recette nº 17, 2 décembre 2026, sur `527d437`, NSIS et MSI dans une même campagne (run 46967071841, conclusion
« success ») : témoins 562 sur 562 ; prévalidation Windows 16 sur 16 ; NSIS 28 sur 28, MSI 28 sur 28, soit
56 contrôles natifs réussis sur 56, 0 échoué, 0 partiel ; 8 non couverts, les quatre limites déclarées de chaque
scénario.
- MSI, preuve complémentaire effectivement exercée et réussie : client msiexec du greffon PID 3476 ; B (PID 9532)
  enfant du service Windows Installer (PID 5028, octet faible `A4`). Transaction du client : début (1040) à
  1796245044,483, création de B à 1796245045,137, fin (1042) à 1796245045,211 : B créée 74 ms avant la fin de la
  transaction. Journal détaillé : LaunchApplication exécutée à 20:57:25:135 (heure du journal) par un serveur d'octet
  faible `A4`, celui du parent de B ; aucun autre msiexec observé pendant la transaction avec cet octet. Pilotes
  terminés avant la preuve ; B active après 5 s, manifeste demandé.
- Limites conservées : l'observateur relève les processus par échantillonnage (pause de 150 ms entre deux relevés ;
  177 à 263 ms entre deux relevés consécutifs dans les rapports de cette recette) et seuls les msiexec observés
  peuvent révéler une ambiguïté d'octet ; le journal MSI ne donne que l'octet faible du PID serveur, jamais le PID
  complet : il complète l'observation des processus et n'en tient jamais lieu.
- NSIS, non-régression : installeur PID 3680, B PID 1336, filiation directe.
- Artefacts : NSIS ID 15652728066, 431 359 octets, garde de 11 fichiers, SHA-256
  `47a2a2c4a660e8bca9e254de53c43d7e57b294dff46dae125f17860f0a1a28a6` ; MSI ID 15653442654, 493 398 octets, garde de
  14 fichiers, SHA-256 `1230ec80ea9ce14dbf0ee2683803326db52982da94f802aa13ee460d38c4b788` ; empreintes concordantes
  avec les métadonnées GitHub et les journaux de dépôt.

## Lot 6B.2 : clôture du lot Windows

État de référence : `main`, tête publiée `527d4371fe4c3cad1c3b6be821e01badf8d25c1a` ; Vérifications nº 34
(run 46930555418) réussies, 17 étapes sur 17 ; gel fonctionnel de la version 1.6.0 maintenu.

Périmètre automatisé Windows (runner `windows-2025`) validé définitivement et clos :
- niveau 1, prévalidation Windows (témoins des gardes sur un vrai runner) : validé à la recette nº 8, de nouveau
  16 sur 16 aux recettes nº 14, nº 16 et nº 17 ;
- niveau 2, banc Windows à vide : validé à la recette nº 10 ;
- NSIS natif : recettes nº 14 et nº 17, 28 sur 28 ;
- MSI natif, preuve historique de relance (client msiexec certainement actif) : recette nº 16, 28 sur 28 ;
- MSI natif, preuve complémentaire par la transaction Windows Installer, effectivement exercée : recette nº 17 ;
- campagne combinée NSIS et MSI : recette nº 17, 56 sur 56, 0 échec, 0 partiel ;
- gardes et nettoyage : étapes « Nettoyage » (autorité de recette, journalisation de Windows Installer) et « Garde des
  résultats » réussies dans chaque job Windows (11 fichiers NSIS, 14 MSI), contrôles obligatoires `autorite-retiree`
  et `port-debogage-ferme` réussis dans chaque scénario.

Le banc Windows, ses gardes, les preuves de relance et leurs témoins ne sont plus modifiés sans incident réel.

Limites reportées au lot 6C :
- dialogue UAC réel ;
- compte standard ;
- SmartScreen et signature Authenticode ;
- Windows 10 et 11 client sur un poste réel ;
- relance d'une application lancée sans débogage.

Reste ouverte : la campagne finale de non-régression Linux, unique, prévue en fin de lot 6B.

## Lot 6B : campagne finale de non-régression Linux nº 18 (`cd71155`)

Recette nº 18, 3 décembre 2026, sur `cd71155`, Linux (run 47072992504, conclusion « success ») : témoins 562 sur 562 ;
`.deb` voie pkexec 19 sur 19, `.deb` voie sudo 19 sur 19, AppImage 18 sur 18, soit 56 contrôles natifs réussis sur
56 ; 0 échoué, 0 partiel ; 2 non couverts attendus (dialogue de mot de passe réel de l'agent polkit ; zenity ou
kdialog). Scénarios Windows non sélectionnés, jobs sautés conformément au plan. Compilation sur Ubuntu 22.04.5 (comme
« Publication »), clé de test `3ECB5F65724E573C`, distincte de celle de production, supprimée dans le job ; scénarios
sur Ubuntu 24.04.5 LTS, x86_64. Vérifications nº 35 (run 47069430518) sur `cd71155` : réussies, 17 étapes sur 17.
- Voies : pkexec, règle polkit seule préparée, pkexec journalisé, sudo non utilisé ; sudo, règle sudoers seule
  préparée, sudo utilisé, pkexec non journalisé ; AppImage, fichier remplacé sur place par le greffon, sans privilège.
- Paquets `1.6.0-recette.1` puis `.2` ; redémarrage réel dans chaque scénario (ancien processus terminé, nouveau
  lancé). Empreintes des exécutables installés relevées et comparées par le banc ; non recalculées hors du runner, les
  binaires ne faisant pas partie des archives de résultats.
- Gardes réussies avant chaque dépôt : résultats 15, 15 et 11 fichiers ; installeurs 13 ; journaux de compilation 2 ;
  aucune suite masquée dans les résultats.
- Artefacts : `.deb` pkexec ID 15703187192, 563 124 octets, SHA-256
  `7d79fb490eaae6a166302cc5d8191e8989fa592948e0760c4b80545c5e42e72b` ; `.deb` sudo ID 15703292536, 563 256 octets,
  SHA-256 `a15b237d20253733aec0ece139f4da53a93e5381933bfd02dfc9a89f374d7a2e` ; AppImage ID 15703788374,
  570 969 octets, SHA-256 `6455ec80d708ee986e87dfacc4aee3531485f64ba65b7c6148c6707499db3297` ; empreintes
  concordantes avec les métadonnées GitHub, les journaux de dépôt et le nouveau téléchargement du résumé.

## Lot 6B : clôture

État de référence : `main`, tête publiée `cd711557a0a4857efa4104a3ece9651a37458ea0` ; Vérifications nº 35 réussies ;
gel fonctionnel de la version 1.6.0 maintenu.

Lot 6B clos sur son périmètre validé, l'infrastructure de recette automatisée sur les runners GitHub :
- 6B.1 : workflow `recette.yml`, banc partagé `e2e/recette/`, Linux `.deb` (voies pkexec et sudo) et AppImage :
  campagne CI nº 1, puis non-régression finale nº 18, 56 sur 56 ;
- 6B.2 : Windows NSIS et MSI, niveaux 1 et 2, preuves de relance historique et complémentaire, campagne combinée
  nº 17, 56 sur 56 (clos le 2 décembre 2026).

Campagnes finales : Windows nº 17, 56 sur 56 ; Linux nº 18, 56 sur 56 ; soit 112 contrôles natifs réussis sur 112,
aucun échec, aucun partiel, aucune régression constatée dans le périmètre automatisé.

Hors de ce périmètre, reporté au lot 6C :
- dialogues graphiques d'authentification Linux : dialogue de mot de passe réel de l'agent polkit (GNOME, KDE),
  zenity et kdialog, sur un bureau Linux réel ;
- Windows : dialogue UAC réel, compte standard, SmartScreen et signature Authenticode, Windows 10 et 11 client sur
  un poste réel ;
- relance d'une application lancée sans débogage ;
- migration depuis la 1.5.5, version interne jamais publiée (contrôle ciblé de non-régression depuis le lot 6C.0) :
  les versions A et B de recette (`1.6.0-recette.1` → `.2` sous Linux, `1.6.0-1` → `1.6.1-1` sous Windows) sont deux
  compilations de recette de la 1.6.0 et n'en tiennent pas lieu.

Encore ouvertes : mise à jour réelle sur macOS Intel et sur Linux `.rpm`.

Prochain chantier : lot 6C.

## Lot 6C.0 : préparation du lot 6C (clôture)

3 décembre 2026. Préparation documentaire : aucune modification du code applicatif ni des workflows, aucune
compilation, aucune recette. État de référence : `main`, tête publiée `f845b0c9e14f4e589f67211f08983222d4aed680` ;
Vérifications nº 36 réussies, 17 étapes sur 17 ; gel fonctionnel de la version 1.6.0 maintenu. Acquis du lot 6B
inchangés : banc, gardes et preuves de relance non modifiés, 112 contrôles natifs sur les runners (recettes nº 17
et nº 18).

### Requalification de la 1.5.5

La 1.5.5 est une version interne, jamais publiée ; la 1.6.0 sera la première version publique. Aucun utilisateur
public ne migre depuis la 1.5.5. Conséquences :
- parcours critiques : première installation de la 1.6.0 sur chaque cible ; mises à jour futures 1.6.0 → 1.6.x,
  validées par mise à jour réelle avec une clé de test ;
- migration 1.5.5 → 1.6.0 : contrôle ciblé de non-régression, obligatoire une fois sur macOS Apple Silicon,
  complémentaire ailleurs ; aucun nouveau banc automatisé ;
- les versions A et B de recette restent deux compilations de recette de la 1.6.0 et ne valent pas migration ;
- les originaux 1.5.5 restent la base historique : identités d'installation, signatures, pipeline de signature et de
  notarisation macOS.

### Arbitrages

| Sujet | Arbitrage |
|---|---|
| Matériel | Mac Apple Silicon seulement : ni PC Windows x64, ni Mac Intel |
| Budget | aucun achat ; aucun certificat Authenticode payant ; logiciels gratuits seulement |
| Migration | contrôles manuels ciblés ; aucun nouveau banc automatisé |
| Windows | Windows 11 client en machine virtuelle ARM sur le Mac, binaires x64 émulés ; acquis NSIS et MSI du lot 6B (Windows Server 2025, x64 natif) conservés ; Windows client x64 natif et Windows 10 : limites documentées |
| Linux | Ubuntu Desktop 24.04 LTS (GNOME) et Fedora Workstation en émulation x86_64 sous UTM, à éprouver ; `.deb`, AppImage et `.rpm` maintenus |
| macOS Intel | cible maintenue ; runner `macos-15-intel` pour ce qui est réalisable, périmètre minimal défini avant toute modification de workflow |
| Signatures | Developer ID, notarisation et signature Ed25519 de l'updater maintenues ; distribution Windows non signée à arbitrer avant 6F (R3) |
| Kits de recette | production reportée juste avant chaque session : les installeurs de recette ne sont conservés qu'un jour |

### Originaux 1.5.5

Exécution nº 17 du workflow Publication (`.github/workflows/release.yml`, run 45609451738, 25 novembre 2026), commit
`448daacd12392a2a196dab77441b9f4cffc0cabb` : cinq archives, `fontshift-macos-apple-silicon`, `fontshift-macos-intel`,
`fontshift-windows`, `fontshift-linux` et `fontshift-telechargements`, conservées par GitHub jusqu'au 23 février
2027.

Récupérées par l'utilisateur et conservées hors du dépôt, en lecture seule. Contrôles bloquants avant extraction :
tailles, SHA-256, CRC, listes des fichiers et chemins conformes ; empreintes des preuves et des fichiers extraits
conformes. Scripts de préparation, hors du dépôt :
- `recuperer-1.5.5.sh`, SHA-256 `2ed0d8671f94f0263de6cfb9ad8935464da613111a9b96dda4bc8b9a3576dea6` ;
- `inventorier-1.5.5.sh`, SHA-256 `78c48cd9078a5e2dbe64651191a1cee2ea5d6a2d0ae6e4ecb459af3891f51e69`.

### Inventaire des identités et des signatures

Exécuté par l'utilisateur sur macOS, en lecture seule (aucune installation ; images disque montées en lecture seule
puis démontées) ; résultats relus en revue indépendante. Inventaire, SHA-256
`1752b35e1471c369089a4a6a35b8d97d3143786208193849e76399263010cee7` : 44 réussis, 0 échoué, 5 non couverts,
4 relevés ; code de sortie 0.
- Lot de téléchargements : copies identiques aux installeurs des archives par plateforme, 9 sur 9 ; `version.json` en
  version 1.5.5.
- Signatures Ed25519 de l'updater : 7 sur 7 valides, clé `A8FB709CA44EBE03`, identique à la clé publique configurée
  dans le dépôt.
- Applications macOS Apple Silicon et Intel : identifiant `app.fontshift.converter`, version 1.5.5, système minimum
  13.0 ; architectures `arm64` et `x86_64` ; `codesign --verify --deep --strict` valide, signature Developer ID
  Application, notarisation et ticket agrafé à chaque application ; Gatekeeper (`spctl -a -t exec`) : « accepted »,
  source « Notarized Developer ID », selon la sortie consignée par l'inventaire.
- Images disque des deux cibles : signature Developer ID ; contrôle complémentaire
  `codesign --verify --strict --verbose=2` : « valid on disk » et « satisfies its Designated Requirement ».
- AppImage : exécutable ELF 64 bits x86-64.

Réserves :
- les images disque `.dmg` ne portent pas de ticket de notarisation agrafé (seules les applications en ont un) : à
  examiner en 6E ;
- le code de retour de `spctl` n'a pas été consigné séparément ;
- non couverts faute d'outils sur le Mac : propriétés du MSI, Authenticode du NSIS et du MSI (absence attendue :
  aucune étape Authenticode dans le workflow), en-têtes `.deb` et `.rpm` ; à compléter en 6C.2 et 6C.3 ;
- cet inventaire n'établit ni lancement natif sur Intel ni validation des futurs artefacts 1.6.0.

### Contrôles attendus des sous-lots 6C.1 à 6C.5

O : obligatoire ; C : complémentaire ; L : limite documentée. Chaque kit de recette est produit juste avant sa
session, avec une clé de test, jamais la clé de production. 6C.1 peut commencer dès la fin de 6C.0 ; 6C.2, 6C.3 et
6C.4 sont indépendants entre eux.

6C.1, macOS Apple Silicon (Mac de l'utilisateur ; deux comptes de recette neufs, standard, sans identifiant Apple) :
- isolement : rien n'est installé dans `/Applications`, partagé entre les comptes ; chaque compte installe dans son
  propre `~/Applications` et lance l'application par son chemin complet, chemin du processus vérifié ; l'éventuelle
  application du compte principal est relevée (version, empreinte) avant et après la session et doit être inchangée ;
  comptes supprimés en fin de session ;
- O-M1 : première installation propre du candidat de recette, dans un compte qui n'a jamais lancé Fontshift :
  préférences par défaut (Lemon), conversion réelle ;
- O-M2 : dans un autre compte neuf, original 1.5.5 notarisé, préférences réglées dans son interface, puis candidat
  installé par-dessus : Emerald & Mint devient Lemon ; apparence, langue, options et dossier conservés ;
- O-M3 : points d'interface restants de ce document, dont la confirmation de sortie (lot 6A).

6C.2, Windows 11 client en machine virtuelle ARM, binaires x64 émulés (un instantané vierge par installeur) :
- O-W1 : première installation NSIS : constat SmartScreen et état de Smart App Control, UAC réel, mode
  d'installation relevé, lancement, conversion ;
- O-W2 : idem pour le MSI ;
- O-W3 : compte standard : installation et lancement, NSIS et MSI ;
- O-W4 : mise à jour réelle A → B (kit de recette, serveur dans la machine virtuelle), relance sans débogage, NSIS et
  MSI ;
- O-W5 : interface WebView2, points restants, confirmation de sortie ;
- O : inventaire 1.5.5 complété : propriétés du MSI, `Get-AuthenticodeSignature` sur le NSIS et le MSI ;
- C : migration 1.5.5 (NSIS, courte) ; contraste élevé ;
- L : Windows client x64 natif (aucune machine x64 ; le x64 natif reste couvert côté serveur par le lot 6B) ;
  Windows 10 (sur ARM, il n'émule que le x86) ; origine Internet simulée par la marque `ZoneId=3`, l'expérience réelle
  du téléchargement étant reconfirmée après publication.

6C.3, Linux x86_64 émulé sous UTM :
- Ubuntu Desktop 24.04 LTS (GNOME) : O-L1, première installation du `.deb`, lancement, conversion, et AppImage
  (exécutable, lancement) ; O-L2, mise à jour réelle du `.deb` A → B avec le dialogue polkit réel de GNOME ; O-L3,
  interface WebKitGTK sur bureau, lanceurs ; C : voie sudo avec zenity, migration 1.5.5 ;
- Fedora Workstation : O-L4, installation du `.rpm` par `dnf`, avec la résolution des dépendances jamais vérifiée
  jusqu'ici, lancement, conversion ; O-L5, mise à jour réelle du `.rpm` (`rpm -U` sous pkexec, même chemin que le
  `.deb` dans le greffon), qui dépend du kit `.rpm` (R1) ; C : migration 1.5.5 ;
- O : inventaire 1.5.5 complété : en-têtes `.deb` et `.rpm` ;
- L : KDE et kdialog (aucun environnement prévu) ; si l'émulation se révèle inutilisable, contrôles partiels en
  conteneur `linux/amd64` (installation des paquets) et limite documentée.

6C.4, macOS Intel, runner `macos-15-intel` (disponibilité annoncée par GitHub jusqu'en août 2027) ; workflow dédié
`recette-intel.yml`, lancé à la main, en lecture seule sur les artefacts, sans secret, sans écriture dans le dépôt
(R2 : autorisé puis exécuté, voir « Lot 6C.4 ») :
- sur les originaux 1.5.5 : I-1, intégrité (taille, SHA-256, CRC) ; I-2, `lipo` (x86_64 seul), montage de l'image,
  copie, lancement, processus vivant pendant 30 s, aucun rapport de plantage ; I-4, `codesign --verify --deep
  --strict`, `spctl -a -t exec`, `stapler validate`. Ces contrôles qualifient le pipeline Intel tel qu'il a produit la
  1.5.5 : ils ne valident pas la 1.6.0 ;
- en 6E, sur les artefacts officiels 1.6.0 Intel, seule validation Intel de la 1.6.0 : I-1, I-2 et I-4 ; I-3, la
  1.5.5 Intel remplacée par la 1.6.0 (identifiant conservé, version relue), sans les préférences ; I-5, version 1.6.0
  relue dans `Info.plist` ;
- L : interface (clic, saisie, menus, rendu visuel), préférences créées par l'interface, mise à jour complète,
  expérience Gatekeeper d'un premier lancement.

6C.5 : bilan consolidé de 6C.1 à 6C.4 ; limites arbitrées seulement après la meilleure couverture réalisable ;
décision d'entrée en 6D.

| Cible | Première installation | Mise à jour réelle (clé de test) | Élévation | Interface | Migration 1.5.5 | Signatures |
|---|---|---|---|---|---|---|
| macOS Apple Silicon | O-M1 | faite (lot 5) | — | O-M3 | O-M2 | 6E |
| macOS Intel | 1.6.0 : 6E (I-2 sur la 1.5.5 : pipeline seulement) | L | — | L | 6E : I-3, remplacement seul ; préférences L | 1.6.0 : 6E (I-4 sur la 1.5.5 : pipeline seulement) |
| Windows NSIS | faite (6B, Server) ; O-W1 (client émulé) | faite (6B) ; O-W4 | O-W1, O-W3 | O-W5 | C | constat O-W1 ; Authenticode selon R3 |
| Windows MSI | faite (6B) ; O-W2 | faite (6B) ; O-W4 | O-W2, O-W3 | O-W5 | C | idem |
| Linux `.deb` | faite (6B) ; O-L1 | faite (6B, règles de recette) ; O-L2 | O-L2 | O-L3 | C | — |
| Linux AppImage | faite (lot 5, 6B) ; O-L1 | faite | — | O-L3 | C | — |
| Linux `.rpm` | O-L4 | O-L5 | O-L5 | C | C | — |

Preuves attendues :
- partout : empreintes des installeurs avant usage, heures de début et de fin, captures, version affichée, fiche
  datée (commit, kit) ;
- macOS Apple Silicon : `codesign -dv`, `spctl`, préférences relues après migration, conversion réelle (fichiers et
  SHA-256) ;
- Windows 11 : état de Smart App Control, captures SmartScreen et UAC, `Get-AuthenticodeSignature`, clé de
  désinstallation, journal `msiexec /l*v`, journal du serveur de recette, PID de B et de son parent ;
- Ubuntu et Fedora : capture du dialogue polkit, `journalctl` (polkit, pkexec), `dpkg -s` et `rpm -qi`, journal du
  serveur ;
- macOS Intel : rapport du workflow (tailles, SHA-256, CRC, `lipo`, `codesign`, `spctl`, processus, rapports de
  plantage).

### Décisions ouvertes

- R1, kit `.rpm` : le banc sait préparer un `.rpm` (`preparer.py`), mais le workflow de recette ne compile que
  `deb,appimage`. Ajouter `rpm` à la compilation Linux de recette, le compiler dans la machine virtuelle Fedora, ou
  ramener O-L5 au rang de complément (chemin de code commun avec le `.deb`) en documentant la limite. Résolue en R1-a
  (6C.3).
- R2 : workflow `macos-15-intel` de 6C.4 ; résolue (workflow `recette-intel.yml`, recette Intel nº 1 réussie, voir
  « Lot 6C.4 »).
- R3, distribution Windows non signée, à arbitrer avant 6F : selon l'étude de 6C.0, à sa date, aucune solution
  Authenticode gratuite admissible à périmètre constant (Azure Artifact Signing réservé, pour un développeur
  individuel, aux États-Unis et au Canada ; SignPath Foundation exige une licence OSI, le dépôt est `UNLICENSED`) ;
  6C.2 fournit les faits : avertissement SmartScreen, franchi dans les conditions de la recette ; Smart App Control
  observé seulement en évaluation, blocage possible lorsqu'il est pleinement actif (non démontré) ; aide à prévoir sur
  la page de téléchargement. Arbitrée en 6C.5 : option A (voir « Lot 6C.5 »).

Lot 6C.0 clos. Prochaine étape : mise en place des environnements, puis 6C.1.

## Lot 6C.1 : recette native macOS Apple Silicon (clôture)

3 au 6 décembre 2026, sur le Mac de l'utilisateur (Apple Silicon, macOS 26.6.2), protocole 6C.1 v2.1.3 (privé, hors
du dépôt) : trois comptes de recette standard et neufs, sans identifiant Apple (compilation, installation neuve,
migration) ; rien d'installé dans `/Applications` ; aucune clé ni aucun secret de production ; validation
proportionnée (un acquis n'est pas rejoué sans raison objective ; erreur de manipulation : reprise minimale, premier
essai et ses preuves conservés intacts ; imperfection mineure consignée sans blocage ; vigilance bloquante maintenue
sur la sécurité, la confidentialité, l'intégrité des fichiers, la signature et les mises à jour).

### Compte principal et candidat nº 1

- P-01 à P-03 réussis : inventaire de référence du compte principal (639 lignes), comptes de recette standard,
  original 1.5.5 notarisé copié à l'empreinte de 6C.0. Premier P-01 arrêté par un ancien compte de recette détecté
  à tort (défaut du contrôle, corrigé) ; reprise ciblée R-P01 réussie.
- Candidat nº 1, `1.6.0-recette.6c1`, compilé sur `85d03d2` dans le compte de compilation : B-01 à B-07 et B-06-C
  réussis (8 sur 8), compilation de 2 min 11 s ; Node v22.23.5 du seul compte de compilation, archive conforme à
  SHASUMS256 et signée Developer ID « Node.js Foundation » (HX7739G8FX), Node 24 du système inchangé ; signature ad
  hoc, Gatekeeper « rejected » comme attendu, aucune quarantaine ; clé de test (≠ `A8FB709CA44EBE03`) détruite après
  la compilation ; clé et adresse de production absentes du binaire ; CDHash
  `8b5c662f0c90cd31ae2e667bb3e520ad3ed22e85`. Option `codesign -R` de B-01 corrigée pendant l'exécution
  (`-R '=anchor …'`, et non `-R='=anchor …'`).

### O-M1, O-M2 et O-M3 (candidat nº 1)

- O-M1, installation propre : M1-01 à M1-03 réussis ; M1-04 interrompu par une fermeture involontaire de
  l'opérateur ; reprise ciblée R-M104, puis M1-04 à M1-08 réussis (préférences par défaut, Lemon, conversion réelle),
  aucun rapport de plantage.
- O-M2, migration 1.5.5 → candidat : M2-01 à M2-05 réussis ; arrêt en M2-06 (dossier de destination non
  sélectionné, erreur de manipulation ; fichiers produits par la 1.5.5 conservés) ; reprise ciblée R-M206, 15 sur 15
  (M2-05d, M2-06 à M2-14, M3-10). Préférences relues : 1.5.5 en Emerald & Mint, sombre, espagnol ; après migration :
  Lemon, `prefsVersion` 2, apparence, langue, options et dossier identiques octet pour octet ; options 1.6.0 après
  conversion. Icônes (M3-10) conformes ; aucun rapport de plantage.
- O-M3, interface : 14 réussis, 6 échoués, 13 non exécutés, 1 non couvert (M3-18, défilement à la molette, sans
  souris). Échecs examinés sur les preuves : M3-07-en (adresse comparée sans barre finale ; menu Aide conforme),
  M3-09 (ombre de la fenêtre mesurée ; zones utiles de 900 × 640 et 520 × 560 points conformes) et M3-21 (`?#iefix`
  du CSS EOT pris pour un fichier) : conformes, défauts du script ; M3-00 : défaut du protocole, Fontshift écrivant
  le dossier de sortie d'un seul bloc en fin de conversion (le suivi progressif est inapplicable) ; M3-06 (Retour
  tapé avant l'effet de Cmd+Q) et M3-22a (aucune conversion lancée) : non concluants. Non exécutés : M3-01a à
  M3-05 et M3-14 (dépendants de M3-00), M3-06b, M3-11, M3-12, M3-22.
- Compléments manuels, hors scripts (rapportés par l'utilisateur ; dialogues vérifiés sur captures) : confirmations
  de sortie (Cmd+Q) et de fermeture (bouton rouge) pendant une conversion, thèmes clair et sombre, « Continuer la
  conversion » par défaut, Retour et Échap conformes ; aucun dossier partiel, inventaire de sortie identique avant et
  après fermeture ; déplacement de la fenêtre ; reconversion vers la même destination : nouveau dossier
  « Playfair Display (4) », fichiers identiques octet pour octet à « Playfair Display (3) ». Deux anomalies :
  - M3-11 : après une erreur réseau (Wi-Fi coupé), « Télécharger et convertir » restait sans effet jusqu'au
    redémarrage, le service répondant de nouveau ;
  - fermer la fenêtre principale (bouton rouge, Cmd+W) quittait Fontshift et retirait son icône du Dock, contraire
    aux conventions de macOS.

### Corrections (C6-16, C6-17)

- C6-17, Google Fonts : la garde de `downloadSelected()` refusait toute relance tant que l'état du dernier
  téléchargement, conservé pour afficher l'erreur, n'était pas vide. Elle ne bloque plus qu'un téléchargement en
  cours ; la protection contre les téléchargements simultanés est conservée (`src/lib/state/catalog.svelte.ts`).
- C6-16, macOS : la fenêtre principale fermée (bouton rouge, Cmd+W) est masquée, jamais détruite (sa destruction,
  dernière fenêtre, quittait l'application) ; Fontshift reste dans le Dock et dans Cmd+Tab, la session (file de polices,
  résultats, écran) est conservée ; un clic sur l'icône du Dock réaffiche la même fenêtre, Réglages ouverts ou non ; les
  actions des menus Fichier et Présentation réaffichent la fenêtre (elles étaient désactivées quand la fenêtre était
  détruite, Réglages ouverts) ; Cmd+Q et le redémarrage après une mise à jour sont inchangés. Pendant une conversion, le
  dialogue est inchangé ; la fermeture confirmée annule la conversion comme le bouton Annuler, puis masque la fenêtre ;
  la réservation est rendue par la fin de conversion existante. Dialogue sans fenêtre parente quand la fenêtre
  principale est invisible. Windows et Linux : fermeture inchangée (`src-tauri/src/menu.rs`, `src-tauri/src/lib.rs`,
  `src/lib/actions.svelte.ts`).
- Annulation, sur les trois systèmes : vérifiée avant chaque écriture de fichier. Une écriture engagée se termine ;
  aucune autre ne commence (auparavant, les fichiers restants de la police en cours étaient encore écrits, puis la
  conversion annoncée annulée) (`src/lib/state/session.svelte.ts`).
- Vérifications : svelte-check sans erreur ni avertissement, compilation de l'interface, clippy sans avertissement
  et 13 tests Rust sous Linux ; banc temporaire sur les modules réels (relance après erreur, téléchargements
  simultanés, téléchargement normal, annulation pendant l'écriture et pendant le moteur, conversion complète) :
  6 sur 6, la version précédente échouant sur la relance et sur l'annulation.

### Candidat nº 2 et recette ciblée

- Candidat nº 2, `1.6.0-recette.6c1.2` : `85d03d2` et le correctif (5 fichiers), empreinte du correctif vérifiée,
  arbre corrigé `5be7a71604eab25051bbf577e961191d3885bfb7` vérifié après application, après `npm ci` et après la
  compilation ; B-01 à B-07 et B-06-C réussis, compilation de 1 min 27 s ; clé de test `177D356BD6F1853D` détruite ;
  CDHash `5fac4add828fd08a726709b9bce4df8457ba6ed4`, différent du candidat nº 1 ; candidat nº 1 et ses preuves
  vérifiés intacts avant et après ; aucun rapport de plantage.
- Recette ciblée, rapportée par l'utilisateur : fermeture et réouverture de la fenêtre (bouton rouge, Cmd+W, Dock,
  plein écran) et Cmd+Q conformes ; annulation pendant une conversion, file conservée ; nouvel essai d'un
  téléchargement Google Fonts après coupure puis rétablissement du Wi-Fi, sans redémarrage. O-M1 et O-M2 ne sont pas
  rejoués sur le candidat nº 2 : installation, migration et mises à jour ne sont pas modifiées.

### Non couverts, non établis, limites

- Non couvert : M3-18 (molette, sans souris).
- Non établis : pastilles de fichier de l'écran Résultats (M3-12) ; changement de langue pendant une conversion
  (M3-14) ; Réglages ouverts pendant une conversion (M3-05) ; Cmd+Q répété (M3-01c) ; sur le candidat nº 2, cas
  « Réglages ouverts » de la réouverture par le Dock, libération de la réservation après une fermeture confirmée et
  « Continuer la conversion » ou Échap, non rapportés séparément (le banc établit l'arrêt entre deux écritures).
- Le suivi progressif du dossier de sortie (M3-00) ne s'applique pas : à corriger dans le protocole avant toute
  réutilisation.
- Limite acceptée, inchangée : sous macOS, « Quitter » du menu du Dock, la fermeture de session, l'arrêt et le
  redémarrage ne sont pas retenus pendant une conversion.
- macOS Intel : 6C.4. Collecte des preuves, contrôle final du compte principal (P-04, P-05), suppression des comptes
  de recette et état final (A7, P-06) : hors du dépôt, sur autorisation distincte.

Lot 6C.1 clos. Prochaine étape : 6C.2, Windows 11 client en machine virtuelle ARM, sur un commit intégrant C6-16 et
C6-17.

## Lot 6C.2 : recette native Windows 11 (clôture)

7 au 9 décembre 2026, protocole court 6C.2 v1 (privé, hors du dépôt) : Windows 11 Professionnel 26H2 (build
26300.10075, ARM64) en machine virtuelle UTM sur le Mac de l'utilisateur, binaires x64 émulés ; un compte
administrateur local et un compte standard, sans compte Microsoft ; chaque session en mode jetable à partir d'une base
vierge contrôlée ; kit produit par le workflow « Recette », case `windows_nsis` seule (versions 1.6.0-1 et 1.6.1-1,
NSIS et MSI, clé de test) ; serveur HTTPS et autorité de recette créés dans la machine virtuelle, retirés en fin de
session ; aucune clé ni aucun secret de production ; validation proportionnée (acquis du lot 6B non rejoués). Statuts :
réussi, partiel, échoué, non couvert ; SmartScreen et Smart App Control font l'objet de constats, non d'échecs.

### Machine de base

- Windows à jour ; UAC active (`EnableLUA` 1, après correction d'un 0 relevé au premier contrôle) ; Smart App Control
  en mode évaluation (`VerifiedAndReputablePolicyState` 2), inchangé pendant toute la recette ; WebView2
  158.0.4370.61 ; Git, Python 3.13 et Node 22 ARM64 (installeurs signés, `Valid`) ; dépôt à `9221530` vérifié.

### W1, installeur NSIS (recette nº 20, `9221530`)

- Kit : recette nº 20 (run 47910276250), artefact `recette-windows-installeurs` d'empreinte égale au condensat calculé
  par GitHub (`4015eec8…82cf2`) ; installeurs égaux aux `SHA256SUMS` du kit. Deux téléchargements par le navigateur
  d'empreintes divergentes (cause non établie) : kit récupéré par l'API de GitHub.
- W1-1 : SmartScreen (« éditeur inconnu »), exécution autorisée ; Smart App Control (évaluation) sans blocage.
- W1-2 : installation par utilisateur sans invite UAC (une entrée `HKCU` 1.6.0-1 sous `AppData\Local\Fontshift`, un
  processus) ; thème Lemon.
- W1-3 : conversion réelle (WOFF, TTF, CSS). Réserve : le WOFF n'a pas été rouvert.
- W1-4 : fermeture de la fenêtre et Fichier › Quitter pendant une conversion : dialogue, « Continuer la conversion »
  par défaut, Entrée et Échap sans effet, fermeture confirmée. Réserve : l'absence d'écriture après la fermeture n'a
  pas été mesurée.
- W1-5 : fermeture sans conversion : Fontshift se ferme (comportement Windows inchangé par C6-16).
- W1-6 : nouvel essai d'un téléchargement Google Fonts après une erreur réseau, sans redémarrage (C6-17). Méthode
  adaptée : règle sortante temporaire du pare-feu sur `fontshift.exe` (les téléchargements passent par le greffon
  HTTP natif), après un redémarrage de Windows survenu pendant la session (lien avec la coupure de la carte réseau non
  établi).
- W1-7 : partiel : menus actifs à la souris, raccourcis affichés mais inopérants ; Ctrl+A, C et V fonctionnent
  (traités par la vue web). Défaut D-W1-7, corrigé (voir plus bas).
- W1-8 : mise à jour réelle A → B, sans invite UAC : signature vérifiée, installation passive, fermeture de A, B
  relancée sans débogage (une entrée `HKCU` 1.6.1-1, un processus, sans commutateur de recette) ; comportement
  cohérent avec une relance par l'installeur, parent non identifiable (terminé au moment du relevé) ; filiation
  détaillée acquise au lot 6B. Délai d'apparition de l'installeur perçu comme long, non chronométré.
- W1-9 : compte standard : installation par utilisateur et lancement sans invite UAC, 1.6.0-1.
- W1-10 : nettoyage : aucune autorité de recette, aucun processus.
- Écarts : premiers journaux du serveur perdus au redémarrage de Windows, serveur relancé avec enregistrement de son
  journal ; session étalée sur deux jours, autorité du jour encore valable.

### W2, installeur MSI (même kit)

- Compte standard non administrateur, non élevé, intégrité moyenne. MSI A et B égaux au kit, non signés,
  `ALLUSERS=1`.
- W2-1 : SmartScreen ; invite UAC demandant les identifiants d'un administrateur ; installation par machine (entrée
  `HKLM` 1.6.0.1 de Windows Installer, `C:\Program Files\Fontshift\`).
- W2-2 : lancement, conversion WOFF, 1.6.0-1. Constat non bloquant : deux processus au premier lancement, créés à
  131 ms d'écart et tous deux lancés par l'Explorateur (double activation depuis le shell ; double-clic involontaire
  seulement supposé) ; Fontshift n'a pas de verrou d'instance unique ; un seul processus après fermeture et
  relance. Aucun chantier.
- W2-3 : mise à jour réelle A → B : cible MSI choisie (`Fontshift-Windows.msi` servi), signature vérifiée, fermeture
  de A, invite UAC à identifiants (attestée par l'opérateur, cohérente avec le résultat), une seule entrée `HKLM`
  1.6.1.1 (nouveau code produit, celle de A retirée), B relancée par `msiexec.exe`, un processus, sans commutateur
  de recette.
- W2-4 : inventaire 1.5.5 : installeurs sans signature Authenticode ; MSI 1.5.5 de même UpgradeCode que 1.6.0 et
  1.6.1 (`{929A6581-F200-51CC-A81A-67E53543DC8E}`), `ALLUSERS=1` ; empreintes conformes aux originaux de 6C.0. Le
  chemin de mise à niveau MSI 1.5.5 → 1.6.0 est cohérent ; il n'a pas été exercé.
- W2-5 : nettoyage : aucune autorité de recette, aucun processus. Écart : Ctrl+C sans effet sur le serveur dans Git
  Bash ; journal enregistré et vérifié avant l'arrêt de Windows.

### Correction D-W1-7 et validation ciblée

- Cause : sous Windows, les raccourcis des menus passent par la boucle de messages de l'application ; la vue WebView2,
  qui a le focus, garde les frappes, et le gestionnaire clavier de l'interface n'était actif que dans le navigateur.
  Pas une régression : la 1.5.5 n'avait aucun raccourci.
- Correction (`b14f19b` : `src/lib/platform.ts`, `src/MainWindow.svelte`, `src/lib/actions.svelte.ts`) : le
  gestionnaire existant est aussi actif dans l'application sous Windows, où il prend en charge les raccourcis quand la
  vue WebView2 a le focus ; macOS, Linux et navigateur inchangés ; aucun changement natif. Contrôles rapportés par
  Claude, non rejoués par la revue indépendante : svelte-check sans erreur ni avertissement ; contrôle simulé de
  l'interface (Chromium sans affichage, agents utilisateurs des trois systèmes, côté natif imité) : 19 sur 19, la
  version précédente échouant sur les 4 contrôles de l'application sous Windows.
- CI nº 39 réussie. Recette nº 21 (run 48281906568, `b14f19b`, `windows_nsis` seul) réussie : témoins 562 sur 562,
  prévalidation Windows 16 sur 16, NSIS 28 sur 28 (0 échec, 0 partiel, 4 non couverts attendus : limites des
  runners), clé de test supprimée et autorité retirée ; artefact `recette-windows-installeurs` de 43 656 116 octets
  (`c0389e65…5da53`), égal au condensat de GitHub ; empreintes internes de A et B conformes (8 sur 8). Premier
  téléchargement par le navigateur divergent, cause non établie.
- Validation native ciblée (9 décembre, session jetable, NSIS A de la recette nº 21, clavier AZERTY), rapportée par
  l'utilisateur : Ctrl+Entrée sans police, rien ne démarre ; avec une police TTF, conversion réussie ; Ctrl+O, fenêtre
  de choix ; Ctrl+1 à 4, navigation ; Ctrl+virgule, Réglages, fenêtre existante réutilisée ; menus natifs conformes.
  Aucun effet de double déclenchement signalé par l'opérateur, sans preuve instrumentée ni relevé individuel des
  derniers contrôles ; touche Alt non vérifiée séparément. D-W1-7 résolu sur le périmètre éprouvé.

### Non couverts, limites, décisions ouvertes

- Non rejoués (acquis du lot 6B) : unicité de l'installation, filiation détaillée et preuve de relance par
  l'observateur, journaux détaillés de Windows Installer, refus TLS sans autorité, artefact altéré refusé, préférences
  relues après A → B.
- Non couverts : compléments facultatifs (migration 1.5.5 NSIS, contraste élevé) ; invite UAC d'un administrateur
  (consentement simple) ; Alt+F4 et la touche Alt ; points d'interface des lots 4B à 4E sous WebView2 au-delà des
  contrôles ci-dessus.
- Limites : x64 émulé, sans client x64 natif ; pas de Windows 10 (sur ARM, il n'émule que le x86) ; origine Internet
  simulée par la marque `ZoneId=3`, l'expérience réelle du téléchargement étant à reconfirmer après publication.
- R3 reste ouverte avant publication : installeurs sans signature Authenticode ; avertissement SmartScreen
  (« éditeur inconnu ») constaté et contournable ; Smart App Control observé seulement en mode évaluation, sans
  blocage : aucun comportement sous Smart App Control pleinement actif n'est démontré ; aide à prévoir sur la page de
  téléchargement.

Lot 6C.2 clos. Prochaine étape : 6C.3, Linux x86_64 émulé (Ubuntu Desktop et Fedora Workstation).

## Lot 6C.3 : recette Linux sur bureaux émulés et arbitrage O5 (clôture)

Linux x86_64 émulé sous UTM, sessions jetables, kit de la recette nº 22 sur `9d65382` ; autorité HTTPS de recette
transmise par `SSL_CERT_FILE`, sans import dans le système. Lot clos le 11 décembre 2026 après l'intégration O5
(`7955ecb`, CI nº 42).

### R1-a et recette nº 22

- R1 résolue en R1-a : le workflow de recette compile aussi le `.rpm` (`--formats deb,appimage,rpm`, `9d65382`) ;
  CI nº 41 réussie.
- Recette nº 22 (scénario `.deb` pkexec seul) : six installeurs de recette et leurs signatures compilés, RPM
  compris ; confidentialité conforme. Verdict partiel conservé tel quel : 18 réussis, 0 échoué, 1 partiel, 1 non
  couvert (journal de la voie pkexec absent malgré l'installation effective de B).

### U1, Ubuntu Desktop 24.04.5 LTS (10 décembre 2026)

- O-L1 : `.deb` A installé et lancé depuis GNOME ; conversion en WOFF2 et WOFF avec CSS ; AppImage A lancée.
- O-L2 : mise à jour HTTPS réelle A → B, dialogue polkit avec authentification, `dpkg` exécuté en root par pkexec ;
  version B, « Fontshift est à jour ».
- O-L3 : interface WebKitGTK et icône ; raccourcis confirmés par l'opérateur.
- Inventaire du `.deb` 1.5.5 fait. Réserves : lenteur de l'émulation, avertissements Mesa/libEGL/ZINK, raccourcis
  numériques en AZERTY avec Maj, avertissement APT de permissions sans incidence.

### F1, Fedora Workstation 45 (11 décembre 2026)

- O-L4 réussi : installation de A par `dnf` (vérification OpenPGP ignorée par DNF pour un paquet local, configuration
  par défaut), lancement, conversion en WOFF et WOFF2 avec CSS.
- O-L5 **en échec** : rpm 6.1.0, `%_pkgverify_level` = `all` ; `pkexec rpm -U` (greffon de mise à jour), puis ses
  replis, refusent B faute de signature OpenPGP ; signature Tauri Ed25519 de B valide ; A reste installée. Hypothèse
  H-F1 confirmée, sans aucun affaiblissement de la politique RPM.
- Inventaire du `.rpm` 1.5.5 fait.

### F2, AppImage sous Fedora Workstation 45 (11 décembre 2026)

- A lancée sans root ni paquet FUSE ajouté ; conversion en WOFF2 ; mise à jour HTTPS réelle A → B, fichier remplacé
  sur place (SHA-256 et `cmp`), sans invite et avec redémarrage automatique (rapportés par l'opérateur) ; version B,
  « Fontshift est à jour ». Réussie.

### Arbitrage O5 et adaptation de la publication

- Formats Linux officiels de la 1.6.0 : `.deb` et AppImage. Distribution officielle du `.rpm` reportée après la 1.6.0,
  si la demande le justifie ; R1-a et la recette RPM interne sont conservés. O5 est un choix de distribution : il ne
  corrige pas la mise à jour du `.rpm`, et O-L5 reste en échec.
- `scripts/updater-manifest.mjs` : cibles officielles (`OFFICIAL_TARGETS`, neuf clés, six fichiers de mise à jour)
  distinctes de la table complète (`TARGETS`, `.rpm` compris, admis en recette par `--config --targets`) ;
  validation exhaustive, alias, signatures et absence de cible Linux générique inchangés.
- `.github/workflows/release.yml` : compilation Linux `--bundles deb,appimage` ; collecte et téléchargements sans
  `.rpm` ; deux gardes O5 (après la compilation Linux, puis sur les artefacts de toutes les plateformes), qui échouent
  aussi sur une erreur d'inspection ; manifeste secondaire de `tauri-action` désactivé (`includeUpdaterJson: false`).
  Dossier de téléchargement : huit fichiers binaires (six installeurs ou exécutables, deux archives de mise à jour
  macOS) et `version.json`.
- Tests ciblés hors dépôt, clés jetables : manifeste 25 sur 25 (lot officiel complet, lot incomplet, `.rpm` et cible
  générique refusés, recette `.rpm` admise, gardes cryptographiques) ; gardes O5 18 sur 18 (absence acceptée ;
  `.rpm`, signature de `.rpm` et erreur d'inspection refusés) ; actionlint, shellcheck.
- À confirmer au build officiel (6E) : aucun `.rpm` dans le brouillon de release, les artefacts ni les
  téléchargements ; manifeste de neuf clés validé dans l'exécution.

### Non couverts, limites

- Migration réelle 1.5.5 → 1.6.0 non exécutée (1.5.5 jamais publiée) ; compte non administrateur reporté après la
  1.6.0.
- Voie sudo DEB couverte par la recette nº18 sur runner (19/19) ; contrôles sudo et zenity natifs sous Ubuntu non
  exécutés et reportés conformément à C6-40.
- Résultats établis sur Ubuntu 24.04.5 et Fedora 45 émulés, sans extrapolation aux autres distributions.
- Clôture : O5 intégrée (`7955ecb`, CI nº 42) ; verdicts historiques conservés : O-L5 en échec, recette nº 22
  partielle.

## Lot 6C.4 : recette macOS Intel sur runner x86_64 (clôture)

Workflow « Recette Intel » (`.github/workflows/recette-intel.yml`, commit `d129bdd`, CI nº 43 réussie) : lancement
manuel, permission `actions: read` seule, aucun secret ni checkout, runner `macos-15-intel` ; I-1, I-2 et I-4 sur les
originaux 1.5.5 de la Publication nº 17 ; lancement interdit si l'intégrité, l'installation, l'architecture,
`codesign` ou `stapler` échouent, ou si Gatekeeper refuse ; preuves publiques filtrées, identité Developer ID masquée.
R2 résolue. Lot clos le 12 décembre 2026.

### Recette Intel nº 1 (12 décembre 2026)

Exécution `48957953517`, job `150580283656`, sur `d129bdd`, première tentative : 12 étapes sur 12, réussie.

| Contrôle | Verdict | Constats |
|---|---|---|
| E0 | réussi | macOS 15.8.3 (24H241), Intel Core i7-8700B, x86_64 natif, aucune traduction Rosetta, Gatekeeper actif |
| I-1 | réussi | artefact `15018434994` de l'exécution `45609451738` : 23 016 834 octets, SHA-256 `3f0cbc97…d9c9`, métadonnées, CRC, liste exacte des trois fichiers et chemins conformes |
| I-2 | réussi | image montée puis démontée, copie dans `/Applications` du runner, exécutable x86_64 seul ; `app.fontshift.converter` 1.5.5 ; même PID, même heure de création et même exécutable aux sept relevés, sur 31 s ; aucun nouveau rapport de plantage (inventaires avant et après identiques) |
| I-4 | réussi | `codesign --verify --deep --strict` conforme ; `spctl` : accepté, source « Notarized Developer ID », Gatekeeper actif, sans dérogation ; `stapler validate` conforme |

Preuves : artefact `preuves-r2-intel-48957953517` (ID `16610430638`, 6 051 octets, SHA-256
`f027497b0c7fcf28aae6f767adfb2665af36301f70056bedf9bf7a2a8e47d978`), 16 fichiers, empreintes internes et contrôle de
confidentialité conformes ; expiration sur GitHub le 12 mars 2027.

### Non couverts, limites

- R2 qualifie seulement le pipeline Intel qui a produit la 1.5.5, version interne jamais publiée ; aucun artefact
  officiel 1.6.0 n'est validé.
- Non couverts sur Intel : interface et conversions, préférences créées par l'interface et leur migration, mise à
  jour complète, expérience Gatekeeper d'un téléchargement réel (fichiers obtenus par l'API, sans attribut de
  quarantaine).
- Distribution Intel maintenue (C6-05).
- 6E, sur les artefacts officiels 1.6.0 Intel, selon le cadrage validé : I-1 à I-5 (I-1, I-2 et I-4 par le même
  workflow, paramétré ; I-3 et I-5 à y ajouter) ; I-3 limité au remplacement de la 1.5.5 (identifiant conservé,
  version relue). L'artefact historique 1.5.5 expire le 23 février 2027, échéance à prendre en compte pour I-3.
- R3 (distribution Windows non signée) et consolidation des limites : 6C.5.

## Lot 6C.5 : bilan consolidé et arbitrage R3 (clôture)

Lot sans recette ni build : arbitrage R3 et acceptation des limites, décisions de l'utilisateur du 13 décembre 2026.
Aucune nouvelle campagne ; O5 et R2 maintenues ; verdicts historiques conservés (O-L5 en échec, recette nº 22
partielle). Lot clos avec l'intégration de ce bilan.

### Arbitrage R3 (définitif) : option A

- Installeurs Windows NSIS et MSI distribués officiellement sans Authenticode pour la 1.6.0. C6-04 maintenue : aucun
  certificat payant, aucun changement de licence ni de visibilité du dépôt ; Developer ID, notarisation macOS et
  signatures Ed25519 de l'updater conservés.
- Mécanismes distincts : Authenticode authentifie l'éditeur auprès de Windows (absent) ; SmartScreen contrôle la
  réputation des fichiers téléchargés ; Smart App Control applique une politique système ; Ed25519 protège les mises
  à jour intégrées, pas la première installation. HTTPS et SHA-256 publiés aident à vérifier l'intégrité de la
  première installation, sans remplacer Authenticode.
- Conséquences acceptées : avertissement SmartScreen probable, dont l'issue dépend de la configuration et de la
  politique de sécurité du poste (franchi dans les conditions de la recette, sans garantie ailleurs) ; UAC « éditeur
  inconnu » pour le MSI ; blocage possible par Smart App Control pleinement actif (non démontré, observé seulement en
  évaluation). Aucune désactivation ni réduction des protections de Windows, recommandée ou documentée.
- Chantier Website, sans intervention maintenant : information transparente sur la page de téléchargement Windows
  (installeur non signé Authenticode, avertissement SmartScreen probable, Smart App Control actif pouvant bloquer,
  SHA-256 et `Get-FileHash` pour l'intégrité, NSIS conseillé par défaut et MSI pour une installation par machine,
  seules les mises à jour intégrées signées).
- Après publication : constater une fois un téléchargement réel depuis le site officiel ; recueillir les retours sous
  Smart App Control actif. Après la 1.6.0, si l'audience Windows le justifie : réexaminer les signatures gratuites (les
  conclusions de 6C.0 valaient à leur date).

### Limites acceptées

Aucun non-couvert n'est compté comme réussite ; les contrôles des artefacts officiels 1.6.0 (6E) ne font pas partie
des limites acceptées.

| Cible | Acquis | Limites acceptées | Reportable après 1.6.0 |
|---|---|---|---|
| macOS Apple Silicon | updater 14/14 ; O-M1, O-M2, O-M3 ; C6-16 et C6-17 corrigés ; migration depuis la 1.5.5 exercée vers un candidat de recette 1.6.0, non vers les artefacts officiels de production | M3-12 et M3-14 non établis ; M3-05, M3-01c non établis ; M3-18 non couvert ; trois cas du candidat nº 2 non rapportés séparément ; Quitter du Dock, fin de session, arrêt et redémarrage non retenus pendant une conversion | M3-12 et M3-14 ; protocole M3-00 |
| macOS Intel | R2 : E0, I-1, I-2, I-4 réussis sur les originaux 1.5.5 (pipeline seulement) | interface, conversions, préférences et migration, mise à jour complète, Gatekeeper d'un téléchargement réel avec quarantaine (C6-03) ; arrêt par TERM non certain ; course PID résiduelle | retours d'utilisateurs Intel |
| Windows NSIS | 6B nº 17 28/28 ; W1 (9 réussis dont 2 avec réserve) ; D-W1-7 corrigé, nº 21 28/28, validation native ciblée favorable | W1-3, W1-4 ; Alt, Alt+F4, interface 4B à 4E, contraste élevé, migration 1.5.5 ; validation D-W1-7 sans preuve instrumentée ; aucune nouvelle campagne automatique ni rejeu des contrôles acquis (la relance de l'application après une mise à jour n'est pas en cause) | téléchargement réel ; retours sous Smart App Control actif |
| Windows MSI | 6B 28/28 ; W2 5/5 ; UpgradeCode commun avec la 1.5.5 | W2-2 (deux processus au premier lancement, sans chantier) ; migration MSI 1.5.5 non exercée | instance unique, sur retours |
| Windows client (commun) | UAC, SmartScreen et Smart App Control (évaluation) observés en machine virtuelle | x64 émulé, sans client x64 natif ; pas de Windows 10 ; `ZoneId=3` simulé ; Smart App Control pleinement actif et UAC à consentement simple non exercés ; pas d'Authenticode (R3) | — |
| Linux DEB | nº 1 et nº 18 19/19 ; U1 (Ubuntu 24.04.5 émulé) | sudo et zenity natifs (C6-40) ; KDE et kdialog ; émulation ; autres distributions | KDE ; compte non administrateur |
| Linux AppImage | lot 5 23/23, nº 18 18/18, U1, F2 (Fedora 45) | autres distributions | — |
| Linux RPM (recette interne) | R1-a, O-L4 | O-L5 en échec, recette nº 22 partielle ; pas de distribution officielle (O5) | étude OpenPGP si la demande le justifie |

Transversal : migration réelle 1.5.5 → 1.6.0 exercée seulement sur Mac Apple Silicon ; DNS, hébergement et TLS de
`fontshift.app` à vérifier en 6E et 6F ; brouillon de release contrôlé en 6E et 6F (limite O5).

### Obligations de 6E (non satisfaites, non anticipées)

- Compilation des artefacts officiels 1.6.0 ; vérification des signatures Ed25519 de production ; Developer ID et
  notarisation macOS.
- Intel : I-1 à I-5 sur les artefacts officiels 1.6.0, ajout minimal de I-3 et I-5 au workflow sur GO distinct.
  L'original 1.5.5 expire le 23 février 2027 : au-delà, source originale intègre et contrôlée à arbitrer avant I-3,
  sans téléchargement public de repli ni report après la publication.
- Sorties O5 : huit fichiers binaires, manifeste de neuf clés et six fichiers, aucun `.rpm` ni manifeste secondaire,
  brouillon de release et `version.json` vérifiés.

Suite : 6D (passage en 1.6.0 et notes de version FR, EN, ES), sur GO distinct.
