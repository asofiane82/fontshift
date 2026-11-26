# Recette finale de la refonte Lemon (application de bureau)

Points à vérifier avant la publication de la version 1.6.0. Ils sont consignés pendant les lots et ne sont pas
corrigés tant qu'une décision n'est pas prise.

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

Hors de portée de cet environnement (aucune compilation possible pour macOS ni Windows ; le code propre à ces
plateformes a seulement été vérifié à la compilation sous Linux, hors quatre appels réservés à macOS) :

- macOS : menus Fontshift, Fichier, Édition, Présentation, Fenêtre et Aide dans les trois langues, et changement de
  langue ; Cmd+O, Cmd+Entrée, Cmd+virgule, Cmd+1 à 4, une seule action par appui (WKWebView transmet d'abord la touche
  à la page, qui ne la traite pas) ; clavier AZERTY, où la touche 1 donne « & » ; Cmd+C, V, X, A, Z et Maj+Cmd+Z dans
  les champs ; Cmd+W, Cmd+H, Option+Cmd+H, Cmd+M, plein écran, liste des fenêtres du menu Fenêtre, recherche du menu
  Aide ; fenêtre principale fermée avec les Réglages ouverts : Fichier et Présentation désactivés ; libellés que
  macOS remplace lui-même (plein écran, éléments ajoutés au menu Édition) ;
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
