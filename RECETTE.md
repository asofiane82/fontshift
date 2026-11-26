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

Restent à vérifier sur macOS : Mac Intel, migration depuis une installation 1.5.5, icônes du Dock et du Finder,
barre de titre intégrée et tailles minimales des fenêtres, échec d'un téléchargement Google Fonts et nouvel essai,
pastilles de fichier de l'écran Résultats, vérification et installation d'une mise à jour, « Rétablir les réglages par
défaut » et changement de langue pendant une conversion, fenêtre principale fermée avec les Réglages ouverts
(Fichier et Présentation désactivés) si ce cas n'a pas été couvert, Cmd+Q pendant une conversion. Windows et
Linux de bureau restent entièrement à vérifier.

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

- migration depuis une installation 1.5.5 réelle : Emerald & Mint devient Lemon, les autres thèmes, l'apparence,
  la langue, les options et le dossier de destination sont conservés ;
- rendu de Lemon en clair et en sombre : filet olive des boutons, interrupteurs, boutons radio, focus clavier,
  et apparence « Système » qui suit le réglage du système ;
- barre de titre intégrée de macOS, polices de l'interface, fenêtre à sa taille minimale (900 × 640) ;
- icônes de l'application (lot 2) : Dock et Finder, barre des tâches et menu Démarrer, lanceurs Linux ; vider le
  cache des icônes si l'ancienne icône persiste ;
- planche des thèmes `design/brand/preview/fontshift-themes.png` à refaire avec `e2e/themes_board.py` : elle montre
  encore Emerald & Mint.

## Écrans harmonisés au lot 3B

Vérifiés dans un navigateur de test, sans réseau ni Tauri. À refaire dans l'application compilée :

- Google Fonts : chargement réel du catalogue, aperçus servis par fonts.googleapis.com (la politique de sécurité
  autorise ce domaine), téléchargement puis ajout à la conversion, échec de téléchargement et nouvel essai. Dans le
  navigateur, le catalogue a été simulé en mémoire avec des familles installées localement ;
- Résultats : « Ouvrir le dossier » et les pastilles de fichier, qui ouvrent l'emplacement du fichier dans le Finder,
  l'Explorateur ou le gestionnaire de fichiers ;
- À propos : vérification et installation d'une mise à jour, dont les états n'ont été vus qu'en simulation ;
- fenêtre Réglages à sa taille minimale (520 × 560) avec la barre de titre native.

## Faiblesses préexistantes relevées au lot 3B (non corrigées)

- Liste de la conversion : la pastille de fin affiche « ✓ 0 % » sur fond de succès, la coche indiquant que la police
  est convertie et non un gain. Le bilan de la barre d'action et l'écran Résultats restent neutres pour un écart nul.
- Coloration du code (`src/lib/css.ts`) : une ligne vide est rendue par une espace. Sans effet sur la copie, qui
  reprend le code d'origine.
- Clé de traduction `res.cssFile` inutilisée dans les trois langues.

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

Hors de portée de cet environnement et non encore vérifié par l'utilisateur :

- macOS : fenêtre principale fermée avec les Réglages ouverts (Fichier et Présentation désactivés), si ce cas
  n'était pas compris dans la gestion des fenêtres ; Cmd+Q pendant une conversion ; Mac Intel ;
- Windows : barre Fichier, Affichage, Aide de la fenêtre principale ; raccourcis Ctrl+O, Ctrl+Entrée, Ctrl+virgule et
  Ctrl+1 à 4 quand le focus est dans la vue web (WebView2) : leur transmission au menu n'a pas pu être vérifiée ;
  touche Alt, Quitter ; édition de texte dans les champs (pas de menu Édition, gérée par WebView2) ;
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

À vérifier sur macOS : export « Cette position » depuis A puis B et conversion réelle, fichiers produits.
