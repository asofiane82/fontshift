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
