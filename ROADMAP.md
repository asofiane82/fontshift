# Refonte Lemon de l'application de bureau : suivi des lots

Chaque lot est validé avant son commit. Les points de la recette finale sont dans `RECETTE.md`.

| Lot | Contenu | État |
|---|---|---|
| 1 | Lemon thème par défaut, migration des préférences | validé, commit `d042f1f` |
| 2 | Logo et identité native Lemon | validé, commit `60d51d5` |
| 3A | Polices de l'interface, échelle typographique, composants partagés (`Button`), écran Conversion | validé, commit `da967e5` |
| 3B | Google Fonts, Résultats, Réglages, Aperçu avancé, finitions du convertisseur ; composants `Tabs` et `EmptyState`, champ `.field` | validé, commit `97120f7` |
| 4A | Menus natifs, raccourcis clavier, actions centralisées (`src/lib/actions.svelte.ts`, `src-tauri/src/menu.rs`), Réglages ouverts par le côté natif | validé, commit `5c9de6c` ; testé sous Linux et validé par l'utilisateur sur macOS (Apple Silicon) ; Windows : raccourcis inopérants dans WebView2 relevés au lot 6C.2 (D-W1-7), corrigés par `b14f19b` et validés en recette native ciblée |
| 4B | Aperçu avancé en espace de travail typographique : polices statiques et variables, trois modes d'aperçu, réglages d'aperçu repliables à 900 × 640, CSS détaillé (`src/lib/state/workspace.svelte.ts`) | validé, commit `a3b6218` ; testé sous Linux (Chrome, WebKitGTK) et validé par l'utilisateur sur macOS (Apple Silicon) ; Windows à vérifier |
| 4C | Aperçu avancé : mode Comparer (A/B), dernière évolution fonctionnelle de la version 1.6.0 ; correctif de l'export « Cette position » | validé, commit `56cc6e9` ; testé sous Linux (Chrome, WebKitGTK) et validé en partie par l'utilisateur sur macOS (permutation, conversion de deux positions, correctif) ; Windows à vérifier |
| 4D | Dernières finitions UX/UI avant gel fonctionnel : design à plat (boutons, choix, champs, curseurs), focus clavier signature du système, cartes du mode Comparer (clic et clavier, fond identique), option `font-display` du CSS ; audit des options de Transfonter (lecture seule) | validé (captures, journaux et diff), commit `80841e6` ; testé sous Linux (Chrome, WebKitGTK) ; recette native macOS (Apple Silicon) globalement concluante, cinq remarques chromatiques traitées au lot 4E ; Windows à vérifier |
| 4E | Dernière intervention fonctionnelle avant le gel de la 1.6.0 : retouches chromatiques (Lemon clair, Burgundy clair, Burgundy et Plum sombres), chemin CSS des polices, réinitialisation des options, paramètres figés au lancement et contrôles désactivés pendant la conversion, CSS des variables à axe `ital` | validé, commit `d52e455` ; testé sous Linux (Chrome, WebKitGTK) ; recette native macOS validée par l'utilisateur ; axe ital vérifié dans Safari, Chrome et Firefox sur macOS ; Windows à vérifier |
| — | Gel fonctionnel de la version 1.6.0 (après le lot 4E) | prononcé par l'utilisateur |
| 5 | Mises à jour (Tauri 2 Updater, manifeste statique `https://fontshift.app/updates/latest.json`, installeurs sous `updates/<version>/`) : état central, vérification automatique et manuelle, progression, réservation atomique conversion / installation / redémarrage, manifeste complet fabriqué et validé ; curseurs Lemon clair | validé, commit `7c79166` ; recettes natives réelles réussies : Linux AppImage (26 novembre 2026, 23 sur 23) et macOS Apple Silicon (28 novembre 2026, 14 sur 14) ; restent macOS Intel, Windows NSIS et MSI, Linux `.deb` et `.rpm` |
| 6A | Dernières corrections sous gel fonctionnel : confirmation avant de quitter ou de fermer pendant une conversion, lien Aide vers le site officiel, libération des polices d'aperçu, noms des positions exportées, WCAG 2.5.3, retrait de JetBrains Mono, pastille « ✓ 0 % », ligne vide du code, clé `res.cssFile`, planche des thèmes, refus d'une adresse HTTP, message espagnol tutoyé | réalisé et testé sous Linux (natif, Chrome) ; macOS et Windows en 6C |
| 6B.1 | Infrastructure de recette : workflow `recette.yml` (lancement manuel, jeton en lecture, aucun secret, actions épinglées), banc partagé `e2e/recette/` ; Linux `.deb` (voies pkexec et sudo), AppImage (réutilisation du banc) | validé, commit `5c299e5` ; campagne CI nº 1 sur `4605674` : témoins 60 sur 60, `.deb` pkexec 19 sur 19, `.deb` sudo 19 sur 19 ; campagne finale de non-régression nº 18 sur `cd71155` (run 47072992504) : témoins 562 sur 562, `.deb` pkexec 19 sur 19, `.deb` sudo 19 sur 19, AppImage 18 sur 18 (56 sur 56), 0 échec, 0 partiel, 2 non couverts attendus ; lot 6B clos |
| 6B.2a | Recette Windows NSIS (par utilisateur) et MSI (par machine), runner `windows-2025` : versions de recette 1.6.0-1 → 1.6.1-1, relance par l'installeur prouvée avant tout WebDriver, unicité de l'installation sans `Win32_Product`, autorité HTTPS à contraintes de noms retirée quoi qu'il arrive, Selenium épinglé par empreintes, gardes Windows ; cases du workflow décochées par défaut | validé après revue (trois corrections ciblées, chemin système de msiexec.exe exigé), commit `ea7341d` ; recette GitHub nº 2 sur `ea7341d` arrêtée avant la compilation Windows (lancement direct de `updater-manifest.mjs` jamais reconnu sous Windows), corrigée (`8895af7`) ; recette nº 3 sur `8895af7` : compilation Windows réussie, arrêt aux témoins des gardes sous Windows (sorties de Python en cp1252), corrigée (`05d4836`) avec la revue de l'encodage du banc Windows, la validation des relevés de l'observateur et l'ordre du nettoyage : témoins 262 sur 262, mutations 116 sur 116 (dont les 16 du lot 6B.1), tests du manifeste 49 sur 49 (code inchangé) ; recette nº 4 sur `05d4836` : arrêt aux témoins « accès refusé » des gardes Windows (Git Bash élevé lit à travers les ACL ; garde non en cause), corrigée (`f636c71`) : lectures impossibles éprouvées par ACL sans privilèges de sauvegarde et par verrou exclusif, sondes et refus seulement conclusifs, récursion bornée, et prévalidation Windows de niveau 1 (témoins des gardes sur un vrai runner, sans compilation, obligatoire avant toute compilation Windows ; ne valide pas la recette native) : témoins 379 sur 379, mutations distinctes 196 sur 196 ; recette nº 5 sur `f636c71` (prévalidation seule) : arrêt du job « plan » sous le compte non-root du runner (permissions d'un témoin des sondes rétablies dans le mauvais ordre, défaut masqué sous root), corrigée (`3df26f2`) : témoins 383 sur 383 sous root et sous un compte non-root, double exécution désormais exigée pour toute validation locale, 198 mutations distinctes détectées (13 rejouées pour ce correctif) ; recette nº 6 sur `3df26f2` (prévalidation seule, 11 sur 14) : levée des ACL par icacls en échec, fichier verrouillé en lecture lu par Git Bash (intention de sauvegarde), chemins temporaires non masqués ; corrigée (`0fe385f`) : restauration exacte des descripteurs, verrou en écriture, garde inspectant sa propre copie, masquage complet : témoins 411 sur 411 sous root et non-root, 220 mutations distinctes détectées ; recette nº 7 sur `0fe385f` (prévalidation seule, 14 sur 16) : refus et verrous réussis, chemins de nouveau lisibles, mais DACL restaurées portant le drapeau AI posé par SetSecurityInfo, et chemin `/tmp` de Git Bash non masqué ; corrigée (`2710045`) : normalisation des fixtures avant sauvegarde (seul AI admis, comparaison stricte conservée), masquage de la forme `/tmp` : témoins 430 sur 430 sous root et non-root, 16 témoins Windows, 230 mutations distinctes détectées ; recette nº 8 sur `2710045` (prévalidation seule) : 430 sur 430, 16 sur 16 sur un vrai runner, DACL normalisées et restaurées à l'identique 3 sur 3, aucun chemin temporaire en clair ; niveau 1 validé et clos ; aucune exécution Windows réelle du scénario (lot 6B.2b) |
| 6B.2b | Banc Windows à vide (niveau 2), puis recettes natives NSIS et MSI : case `windows_a_vide` (décochée par défaut, prévalidation imposée), job `banc-windows-a-vide` indépendant des scénarios, `banc_windows.py` (17 contrôles réels par les fonctions de la recette native, sans compiler, installer ni lancer Fontshift), rapport et artefact distincts, verdict sans succès par omission | niveau 2 commité (`f5525d7`, finition après revue : arrêt garanti et revérifié avant chaque arrêt des processus de l'enfant, identification partielle refaite, relevé frais exigé, rapport exigé dans le dossier validé) : témoins 516 sur 516 sous root et non-root, 295 mutations distinctes détectées ; recette nº 9 sur `f5525d7` (banc seul) : plan 516 sur 516, prévalidation 16 sur 16, banc 15 sur 17 ; `privileges` (whoami de Git trouvé par `PATH`) et `windows-installer` (StringList de `RelatedProducts` déroulée par PowerShell) en échec, défauts de `windows.py` partagés avec la recette native ; corrigée : whoami du système par son chemin absolu et jeton effectif, StringList affectée directement, existence vérifiée et parcourue par For Each (recommandation Microsoft), contrôle `windows-installer` du banc plus lisible, formulations « UAC désactivé » rectifiées (UAC actif, élévation sans invite) : témoins 523 sur 523 sous root et non-root, 306 mutations distinctes détectées (`6f8d195`) ; recette nº 10 sur `6f8d195` (banc seul) : 523 sur 523, 16 sur 16, banc 17 sur 17, `privileges` et `windows-installer` réussis (positif réel, négatif `[]`) : niveau 2 validé et clos ; recette native NSIS nº 11 sur `6f8d195` : 8 contrôles natifs réussis, première session WebDriver non créée (DevToolsActivePort absent après 60 s) alors que Fontshift A, lancée par msedgedriver, avait chargé son interface (seconde requête du manifeste) ; tauri-driver et msedgedriver restés actifs ; corrigée : arrêt de tauri-driver confirmé et notes reportées, profil réel de l'application imposé à chaque session (B4), preuves d'une session non créée (processus rattachés, WebView2, DevToolsActivePort qualifié) : témoins 534 sur 534 sous root et non-root, 331 mutations distinctes détectées ; nouvelle recette NSIS à lancer ; B4 validé seulement après la relance native et `preferences-B` ; shell de session absent : arbitrage obligatoire avant toute campagne NSIS ; un banc réussi ne valide pas la recette native ; recette native NSIS nº 12 sur `9f9242c` : même session non créée ; preuves complètes (pilotes terminés, plus d'orphelin), aucun argument sur la ligne de commande de Fontshift ni commutateur de pilotage sur celle du navigateur WebView2 : le port de débogage du mode lancement n'atteint jamais WebView2 ; corrigée : mode d'attachement documenté par Microsoft (application lancée par le banc avec le seul commutateur `--edge-webview-switches`, réponse `/json/version` validée et attribuée au navigateur de l'instance lancée, écoute limitée à la boucle locale, session sur `debuggerAddress`, aucun dossier imposé), absence d'écoute sur le port relue en IPv4 et IPv6 en fin de scénario, échec du relevé jamais pris pour une absence (contrôle obligatoire `port-debogage-ferme`), commutateur transmis à B par l'installeur (`/ARGS`) documenté, relance sans débogage à confirmer au lot 6C : témoins 544 sur 544 sous root et non-root, 41 mutations ciblées puis 12 de la fermeture du port détectées sous les deux comptes, 378 mutations distinctes au total ; correction de confidentialité de `masquer.py` (défaut préexistant : une ligne de clé base64 à plus d'un « / » pour 16 caractères restait lisible, 0,3 % des lignes PEM aléatoires) : chemins reconnus à leur structure, fixtures déterministes, témoins 548 sur 548, 9 mutations détectées sous les deux comptes, 387 mutations distinctes au total ; recette native NSIS nº 13 sur `f059754` : 27 réussis, 1 échoué (`redemarrage`), mode d'attachement validé sur A et B, filiation A → installeur → B conforme, fin des pilotes observée 0,21 s après la relance ; corrigée : critère de terminaison adapté au mode d'attachement (pilotes terminés au moment de la preuve, aucun processus lancé par le banc ou un pilote après le clic, filiation inchangée, relevé confirmé frais exigé, aucune tolérance temporelle) : témoins 554 sur 554 sous root et non-root, 10 mutations ciblées détectées sous les deux comptes, 397 mutations distinctes au total, commité en `983454b` (tête GitHub) ; recette native NSIS nº 14 sur `983454b` (run 46902446635) : succès, témoins 554 sur 554, prévalidation 16 sur 16, contrôles natifs 28 sur 28, 0 échec, 0 partiel, 4 non couverts, relance native validée, garde des 11 fichiers réussie ; recette native MSI nº 15 sur `983454b` : 27 réussis, 0 échoué, 1 partiel (`redemarrage`) : B enfant du service Windows Installer, client msiexec du greffon absent des relevés avant la relance (fin en borne supérieure), `_vivant_certain()` à bon droit ; corrigée : preuve complémentaire par la transaction Windows Installer du client (1040 et 1042 du même client et du même paquet encadrant la création de B, commencée après la création du client, aucune transaction intercalée) et son journal détaillé (LaunchApplication exécutée, octet faible du serveur partagé par aucun autre msiexec observé, PID complet jamais attribué au journal), MSI seulement, relevé frais exigé, NSIS et filiation inchangés : témoins 562 sur 562 sous root et non-root, 25 mutations ciblées détectées sous les deux comptes, 422 mutations distinctes au total, commité en `527d437` ; recette native MSI nº 16 sur `527d437` (run 46933030377) : témoins 562 sur 562, prévalidation 16 sur 16, contrôles natifs 28 sur 28, 0 échec, 0 partiel, 4 non couverts, relance prouvée par le critère historique (`_vivant_certain()`), preuve complémentaire non sollicitée ; campagne combinée nº 17 sur `527d437` (run 46967071841) : succès, témoins 562 sur 562, prévalidation 16 sur 16, NSIS 28 sur 28 et MSI 28 sur 28 (56 sur 56), 0 échec, 0 partiel, 8 non couverts (quatre limites par scénario), preuve complémentaire MSI effectivement exercée et réussie (B créée 74 ms avant la fin de la transaction, octet faible du serveur sans ambiguïté parmi les msiexec observés), non-régression NSIS (filiation directe), gardes de 11 et 14 fichiers réussies ; lot 6B.2 Windows validé et clos : niveaux 1 et 2, NSIS et MSI natifs, preuves de relance historique et complémentaire, campagne combinée, gardes et nettoyage ; limites reportées au lot 6C : dialogue UAC réel, compte standard, SmartScreen et Authenticode, Windows 10 et 11 client sur poste réel, relance sans débogage ; campagne finale de non-régression Linux de fin de lot 6B réussie (recette nº 18, voir 6B.1) |
| 6C.0 | Préparation du lot 6C, documentaire : 1.5.5 requalifiée en version interne jamais publiée, 1.6.0 première version publique ; arbitrages matériels, budgétaires et techniques ; originaux 1.5.5 de l'exécution nº 17 du workflow Publication récupérés et contrôlés ; inventaire des identités et des signatures ; contrôles attendus de 6C.1 à 6C.5 | clos le 3 décembre 2026 sur `f845b0c`, sans modification du code ni des workflows ; inventaire macOS : 44 réussis, 0 échec, 5 non couverts, 4 relevés ; signatures Ed25519 7 sur 7 valides (`A8FB709CA44EBE03`) ; réserves et décisions ouvertes R1 à R3 dans `RECETTE.md` |
| 6C.1 | Recette native macOS Apple Silicon (Mac de l'utilisateur, comptes de recette neufs) : O-M1 installation propre, O-M2 migration 1.5.5, O-M3 interface ; corrections C6-16 (macOS : fermer la fenêtre principale la masque sans quitter, réouverture par le Dock, Cmd+Q inchangé ; fermeture confirmée pendant une conversion = annulation) et C6-17 (nouvel essai d'un téléchargement Google Fonts après une erreur) ; annulation arrêtée entre deux écritures de fichier sur les trois systèmes | clos le 6 décembre 2026 sur `85d03d2` et le correctif C6-16/C6-17 : candidat nº 1 (CDHash `8b5c662f…`) B-01 à B-07 8 sur 8, O-M1 et O-M2 réussis après reprises ciblées (R-M104, R-M206), O-M3 14 réussis, 6 échecs examinés (3 conformes, défauts du script ; 1 défaut du protocole ; 2 non concluants), 13 non exécutés, 1 non couvert, deux anomalies corrigées ; candidat nº 2 `1.6.0-recette.6c1.2` (CDHash `5fac4add…`) B-01 à B-07 8 sur 8, recette ciblée conforme (rapport de l'utilisateur) ; non établis : pastilles de l'écran Résultats, changement de langue pendant une conversion ; détail dans `RECETTE.md`, « Lot 6C.1 » |
| 6C.2 | Recette native Windows 11 client (machine virtuelle ARM, binaires x64 émulés, sessions jetables) : W1 NSIS (O-W1, O-W3, O-W4, O-W5), W2 MSI (O-W2, O-W3, O-W4), inventaire 1.5.5 ; correction D-W1-7 (raccourcis clavier sous Windows pris en charge par le gestionnaire de l'interface quand la vue WebView2 a le focus) | clos le 9 décembre 2026 : recette nº 20 sur `9221530`, W1 réussie sauf W1-7 partiel (réserves W1-3, W1-4), W2 réussie (constat non bloquant : deux instances au premier lancement) ; UAC à identifiants pour le MSI depuis le compte standard, aucune invite pour le NSIS par utilisateur (installation et mise à jour), SmartScreen constaté, Smart App Control en évaluation ; B relancée sans débogage après la mise à jour NSIS (comportement cohérent avec une relance par l'installeur, parent non identifiable) et MSI (parent `msiexec.exe`) ; D-W1-7 corrigé par `b14f19b`, CI nº 39, recette nº 21 (NSIS 28 sur 28), validation native ciblée conforme (rapport de l'utilisateur, aucun effet de double déclenchement signalé) ; R3 ouverte ; détail dans `RECETTE.md`, « Lot 6C.2 » |
| 6C.3 | Recette Linux x86_64 émulé (UTM, sessions jetables, kit nº 22) : U1 Ubuntu 24.04.5 GNOME (`.deb`, AppImage), F1 Fedora 45 (`.rpm`), F2 Fedora 45 (AppImage) ; R1-a (kit `.rpm` de recette, `9d65382`) ; arbitrage O5 et adaptation de la publication | clos le 11 décembre 2026 sur `7955ecb` (CI nº 42 réussie) : U1 et F2 réussies ; F1 : O-L4 réussi, O-L5 en échec (H-F1) ; recette nº 22 partielle ; O5 : `.deb` et AppImage officiels, `.rpm` en recette interne seulement |
| 6C.4 | Recette macOS Intel sur le runner x86_64 `macos-15-intel` : workflow manuel `recette-intel.yml` (R2), I-1 intégrité, I-2 architecture, installation et lancement de 30 s, I-4 `codesign`, `spctl` et `stapler`, sur les originaux 1.5.5 de la Publication nº 17 | clos le 12 décembre 2026 sur `d129bdd` (CI nº 43 réussie) : recette Intel nº 1 réussie à la première tentative (E0, I-1, I-2, I-4) ; pipeline Intel de la 1.5.5 seulement : interface, conversions, préférences, mise à jour complète, Gatekeeper d'un téléchargement réel et artefacts 1.6.0 non couverts (6E : I-1 à I-5) |
| 6C.5 | Bilan consolidé : arbitrage R3, limites par cible, entrée en 6D (sans recette ni build) | clos par les décisions de l'utilisateur du 13 décembre 2026 : R3 option A (NSIS et MSI sans Authenticode, information transparente au téléchargement, aucune réduction des protections de Windows) ; limites consolidées acceptées, hors obligations de 6E |

## Traité au lot 3B

- Barre d'action en fin de conversion à 900 × 640 : une seule rangée (71 px au lieu de 121, en français, anglais et espagnol). Sous 880 px de
  large, Reconvertir et Nouvelle conversion gardent leur icône seule, avec leur libellé pour les lecteurs d'écran et
  en info-bulle ; le bilan peut passer sur deux lignes au lieu d'être tronqué.

## Traité au lot 4B

- Nouvelles fonctions typographiques de l'Aperçu avancé, réservées au lot 4 par le lot 3B : polices statiques et
  variables, modes Spécimen, Cascade et Paragraphe, taille, interlettrage, interligne, fond clair, sombre ou du thème,
  réinitialisation, CSS séparant la police (exportable) de la mise en forme de l'aperçu (non exportée).
- À 900 × 640, réglages repliables pour élargir l'aperçu ; cascade aux tailles réelles avec défilement horizontal
  limité à l'aperçu ; Google Fonts ouvert depuis l'Aperçu avancé n'impose plus « Variables uniquement ».

## Traité au lot 4C

- Aperçu avancé, mode Comparer : colonnes A et B, chacune avec sa police (statique ou variable) et sa position ;
  deux positions d'une même police variable restent indépendantes ; permutation de A et B avec leurs réglages.
  Texte, taille, interlettrage, interligne et fond communs aux deux colonnes et propres au mode Comparer. La
  colonne active (en-tête de colonne, clavier ou clic) porte les axes, le CSS et l'export, et elle est nommée dans
  le titre du CSS et la barre d'export. Colonnes côte à côte dès 520 px de large, empilées en dessous.
- À 900 × 640, les onglets des modes occupent toute la largeur (quatre modes) ; le panneau des réglages commence
  sous les onglets. Disposition inchangée en grande fenêtre.
- Polices d'aperçu de l'espace typographique libérées quand leur police quitte la session.
- Sélecteurs de police : famille puis style réel (« Playfair Display », « Bold · 700 ») sur la hauteur d'une ligne ;
  listes explicites (« Playfair Display — Bold », fichier, axes ou graisse) ; une entrée par fichier.
- Correctif d'un défaut préexistant (code de la version 1.2) : la conversion d'un export « Cette position » échouait
  sous Chromium (WebView2 sous Windows) et WebKitGTK (Linux) avec un `DataCloneError`, la position rangée dans la
  session réactive étant un objet observé par Svelte (proxy). `jobsFor` (`src/lib/state/session.svelte.ts`) transmet
  désormais une copie simple (`$state.snapshot`), aux valeurs exactes ; moteur Python et `engine.convert` inchangés.

## Traité au lot 4D

- Design à plat sur les six thèmes clairs et sombres : bouton principal sur l'aplat d'accent sans contour lourd,
  secondaire sur fond neutre, discret sans contour ; choix retenus par un fond, un texte d'accent, un liseré d'un
  pixel et une coche ; filets fins des sélecteurs ; épaisseurs régulières (1 ou 2 px) ; curseurs dessinés par
  l'application ; suppression de `color-mix()`. Tokens dérivés ajoutés à
  `src/lib/theme/palette.js` (`fill`, `fillHover`, `fillActive`, `track`, `controlLine`, `accentEdgeSoft`, `thumb`).
- Focus clavier, signature du système : écart de 2 px, bande à l'accent vif du thème, filet extérieur contrasté
  (≥ 3:1) et halo doux, dessinés en ombres (rayon suivi, aucun déplacement, aucune transition) ; mêmes règles pour
  tous les composants, six thèmes clairs et sombres. Tokens `focusRing`, `focusEdge`, `focusHalo`.
- Champs de saisie : filet `fieldLine` ≥ 3:1 ; curseurs : pastille détachée (`thumbRing`) ≥ 3:1.
- Mode Comparer : clic n'importe où dans une carte pour la choisir et naviguer ensuite aux flèches (défaut relevé sur
  macOS) ; cartes A et B au fond identique ; sélection (filet de 2 px à l'accent, lisible sur les trois fonds)
  distincte du focus clavier (anneau, montré seulement à l'arrivée au clavier).
- Option `font-display` (swap par défaut, auto, block, fallback, optional) sous « Générer le CSS @font-face », écrite
  dans toutes les règles de la conversion ; moteur et polices inchangés.

## Traité au lot 4E

- Retouches chromatiques issues de la recette macOS du lot 4D, dans les tokens centralisés : Lemon clair, carte
  active du Comparer à l'aplat Lemon (filet olive d'appoint) et barres de progression en Lemon pur (filet de tête
  olive, token `progressEdge`) ; Burgundy clair, sélection en blush (#F3D5D8) pour une navigation active lisible ;
  Burgundy sombre (#FF9EB0) et Plum sombre (#C49AFF), accents plus vifs, nuances dérivées recalculées. Focus
  inchangé dans ses règles.
- Champ « Chemin CSS des polices » (`./` par défaut, rétrocompatible), validé, normalisé et échappé, appliqué au nom
  réellement écrit, mémorisé et figé au lancement (`src/lib/css.ts`, `normalizeUrlPrefix`, `fontUrl`).
- « Réinitialiser les options » : options de conversion par défaut (`DEFAULT_OPTIONS`), hors polices, positions,
  destination, préférences et résultats.
- Instantané sérialisable de tous les paramètres et plan des travaux calculés au lancement (`RunSettings`) ;
  contrôles concernés désactivés pendant la conversion, réactivés après réussite, erreur ou annulation.
- Polices variables à axe `ital` : règles droite et italique sur les mêmes fichiers, l'italique avec
  `font-variation-settings: "ital" 1` (vraie variation mesurée au pixel dans Chrome et WebKitGTK).
- Correctif d'un défaut préexistant : l'EOT statique d'une police variable n'a plus de règle à part (qui masquait la
  police variable à la graisse 400 dans Chrome) ; il est rangé en tête de la règle de la police variable. Polices
  statiques, conversion en EOT seul, chemins CSS et noms réels inchangés.

### Points ouverts après le lot 4E

- Axe ital et Safari : le descripteur `font-variation-settings` de `@font-face` n'est pas pris en charge par Safari
  d'après les données de compatibilité ; la recette faite par l'utilisateur sur macOS (Safari, Chrome, Firefox,
  graisses 400, 550 et 700) montre la vraie variation dans les trois navigateurs. Clos.
- EOT d'une police variable : rangé dans la règle de la police variable, parmi des sources dont les plages ne le
  décrivent pas ; sans effet (Internet Explorer, seul lecteur d'EOT, ignore les plages). Documenté dans `RECETTE.md`.

## Lot 5 : mises à jour

Validé, commit `7c79166` : voir `MISES-A-JOUR.md` et `RECETTE.md`. Recettes natives réelles de la mise à jour
réussies sur Linux (AppImage, 23 sur 23) et sur macOS Apple Silicon (14 sur 14, compte dédié, aucune modification du
code nécessaire).

- État des mises à jour tenu par le côté natif (`src-tauri/src/updates.rs`) ; interface : carte de la barre latérale
  et Réglages › À propos ; FR, EN, ES.
- Conversion, installation et redémarrage : réservation atomique côté natif (`conversion_begin`, `conversion_end`),
  sous le même verrou ; réservations libérées à la fermeture ou au rechargement d'une fenêtre.
- `requireSignedVersion`, adresse HTTPS de production, aucune rétrogradation, aucune permission `updater:*`.
- `scripts/updater-manifest.mjs` : adresses versionnées (`updates/<version>/<nom fixe>`), lot complet et notes
  trilingues obligatoires en publication, mode recette (`--config`, `--targets`), `verify` ; artefact CI
  `fontshift-mises-a-jour` ; étiquette sans clé de mise à jour refusée ; nettoyage des installeurs restaurés par le
  cache avant chaque compilation.
- Curseurs : partie parcourue en Lemon #D5F855 en Lemon clair (token `rangeFill`), pastille blanche, validés.
- Réglages › À propos : version réelle du côté natif (repli sur `package.json` dans le navigateur).
- `scripts/latest-json.mjs` conservé comme garde explicite contre l'ancienne commande.

### Avant publication

- Clé de production : `keyid` et `verify` sur un artefact signé par une exécution « Publication » (commandes dans
  `MISES-A-JOUR.md`). Faits au lot 6C.0 sur les sept signatures des originaux 1.5.5 : toutes valides pour
  `A8FB709CA44EBE03` ; à renouveler sur les livrables 1.6.0 (lot 6E).
- Mise à jour réelle à vérifier sur macOS Intel, avec le protocole de `MISES-A-JOUR.md` (Linux AppImage et macOS
  Apple Silicon : faits ; Windows NSIS et MSI : validés sur les runners au lot 6B et sur Windows 11 client au lot
  6C.2 ; Linux `.deb` validé sur les runners au lot 6B puis sous Ubuntu émulé au lot 6C.3 (U1) ; AppImage sous
  Fedora émulé au lot 6C.3 (F2) ; macOS Intel : mise à jour complète non couverte, non réalisable sur le runner Intel,
  limite acceptée en 6C.5 ; contrôles I-1 à I-5 des artefacts officiels Intel en 6E).
- Linux `.rpm` : mise à jour intégrée refusée sous Fedora 45 faute de signature OpenPGP (6C.3, F1, O-L5 en échec) ;
  arbitrage O5 : non distribué en 1.6.0, distribution officielle reportée après la 1.6.0 si la demande le justifie ;
  compilation et recette RPM conservées (R1-a). Publication adaptée (`OFFICIAL_TARGETS`, `--bundles deb,appimage`,
  gardes O5) ; absence de RPM dans le brouillon de release et les téléchargements à vérifier au build officiel (6E).
- `notes-de-version/1.6.0.txt` (FR, EN, ES) : rédaction des notes définitives reportée au lot 6 ; `latest.json` de la
  1.6.0 à publier avec elle.

## Audit des options de Transfonter

Rapport validé par l'utilisateur, conservé comme référence : `audit-transfonter.md` (lecture seule ; capacités
actuelles de l'interface et du moteur, références au code, complexité, risques, intérêt pour un développeur web).

### Lot 4E (autorisé après la recette native macOS du lot 4D ; réalisé, voir « Traité au lot 4E »)

Interface seule, sans modification du moteur :

- préfixe personnalisable des URL du CSS (`./`, `../fonts/`, `/assets/fonts/`), défaut `./` rétrocompatible, appliqué
  au nom réellement écrit (fichiers renommés compris), mémorisé et figé au lancement ;
- réinitialisation des options de conversion, hors destination ;
- instantané de toutes les options au lancement d'une conversion (formats, styles, jeu de caractères, texte
  personnalisé, en plus du CSS et de font-display déjà figés) ;
- désactivation des contrôles concernés pendant la conversion ;
- vérification du CSS des polices variables à axe `ital` (aujourd'hui `font-style: normal` seul), et correction si les
  métadonnées existantes suffisent.

### Version 1.7.0 (reporté, à ne pas développer avant)

- Kit webfont et page HTML de démonstration des fichiers convertis.
- Préréglages personnalisés des options de conversion.
- Plusieurs subsets par famille et `unicode-range` exact.
- Suppression facultative du hinting (moteur, à étudier avant décision).
- Étude des métriques verticales (moteur, option explicite).
- Autres options de l'audit (`audit-transfonter.md`) ; Base64 et `local()` : non recommandés par défaut.

## Avant publication

- Fermeture ou sortie pendant une conversion (fenêtre, Cmd+Q, Ctrl+Q, Quitter) : confirmation native, « Continuer la
  conversion » par défaut (Entrée et Échap ne quittent jamais). Traité au lot 6A (Linux vérifié ; macOS vérifié au lot
  6C.1 ; Windows vérifié au lot 6C.2). Sous macOS, depuis C6-16, fermer la fenêtre principale la masque sans
  quitter (Dock, Cmd+Tab) ; la fermeture confirmée pendant une conversion l'annule. Limite acceptée, sans refonte :
  sous macOS, « Quitter » du Dock, la fermeture de session, l'arrêt et le redémarrage ne sont pas retenus (conversion
  interrompue, fichiers déjà écrits gardés).
- Menu Aide : lien localisé vers le site officiel, https://fontshift.app (anglais à la racine, `/fr/` et `/es/`).
  Traité au lot 6A, ouvert par le côté natif : aucune permission d'ouverture d'adresse accordée aux fenêtres.

## Lot 6 : organisation

- 6A : dernières corrections sous gel fonctionnel (ci-dessous, et `RECETTE.md`).
- 6B : infrastructure de recette multiplateforme (GitHub Actions, indépendante du workflow Publication) ; clos le
  3 décembre 2026 sur son périmètre automatisé : campagnes finales Windows nº 17 et Linux nº 18, 112 contrôles natifs
  réussis sur 112, aucune régression constatée.
- 6C : recettes natives par environnement. La 1.5.5 est une version interne, jamais publiée ; la 1.6.0 sera la
  première version publique. Parcours critiques : première installation de la 1.6.0 et mises à jour futures
  1.6.0 → 1.6.x ; la migration depuis la 1.5.5 n'est plus qu'un contrôle ciblé de non-régression (les versions A et
  B de recette n'en tiennent pas lieu). Limites reportées du lot 6B : dialogues graphiques d'authentification Linux
  (agent polkit, zenity, kdialog) sur un bureau réel, dialogue UAC réel, compte standard, SmartScreen et Authenticode,
  Windows 10 et 11 client sur poste réel, relance d'une application lancée sans débogage. Arbitrages, résultats,
  réserves et contrôles attendus : `RECETTE.md`, « Lot 6C.0 ».
  - 6C.0 : préparation documentaire, close le 3 décembre 2026.
  - 6C.1 : macOS Apple Silicon (Mac de l'utilisateur, comptes de recette neufs) ; clos le 6 décembre 2026,
    corrections C6-16 et C6-17.
  - 6C.2 : Windows 11 client en machine virtuelle ARM, binaires x64 émulés ; clos le 9 décembre 2026, correction
    D-W1-7.
  - 6C.3 : Linux x86_64 émulé : Ubuntu Desktop (`.deb`, AppImage) et Fedora Workstation (`.rpm`, puis AppImage) ;
    clos le 11 décembre 2026 : recettes U1, F1 (O-L5 en échec) et F2, arbitrage O5 intégré (Linux 1.6.0 : `.deb` et
    AppImage).
  - 6C.4 : macOS Intel sur le runner `macos-15-intel` ; clos le 12 décembre 2026 : workflow `recette-intel.yml` (R2),
    recette Intel nº 1 réussie (I-1, I-2, I-4 sur les originaux 1.5.5 : pipeline Intel seulement).
  - 6C.5 : bilan consolidé ; clos par les décisions du 13 décembre 2026 : R3 tranchée, limites acceptées (hors
    obligations de 6E).
  - Décisions : R1 (kit `.rpm`) résolue en R1-a ; R2 (workflow `macos-15-intel`) résolue en 6C.4 ; R3 : option A,
    NSIS et MSI distribués sans Authenticode, information transparente au téléchargement, aucune réduction des
    protections de Windows (C6-04 maintenue).
- 6D : passage en 1.6.0, première version publique : versions de `package.json`, `src-tauri/Cargo.toml`,
  `src-tauri/tauri.conf.json` et de leurs verrous ; notes de version trilingues `notes-de-version/1.6.0.txt`. Ni
  compilation, ni étiquette, ni publication.
- 6E, prochaine étape : compilation officielle, signatures et notarisation.
- 6F : publication.

### Reporté au lot 6 (6A)

- Libération des polices d'aperçu de l'écran Conversion : fuite confirmée, corrigée au lot 6A.
- Noms des positions libres exportées : corrigé au lot 6A (coordonnées au centième ; point décimal et signe moins
  gardés dans le nom de fichier d'une position).
- Nom accessible et texte visible (WCAG 2.5.3) : corrigé au lot 6A (Google Fonts, sélecteur de l'Aperçu avancé).
- Dépendance `@fontsource-variable/jetbrains-mono` : absence d'utilisation confirmée, retirée au lot 6A.
- Notes de version définitives de la 1.6.0 (`notes-de-version/1.6.0.txt`, français, anglais, espagnol, format décrit
  dans `MISES-A-JOUR.md`) : lot 6D.

## Règles conservées pour les lots suivants

- Ordre de tabulation : il suit l'ordre du document, dans l'ordre d'usage (sources, réglages, aperçu, puis barre d'action), et reste intuitif dans les deux dispositions. Aucun `tabindex` positif ; seuls 0 et -1 sont utilisés (onglets à tabulation itinérante, éléments internes).
- Onglets : composant `Tabs` (soulignés) ou fonction `tabKeys` (`src/lib/tabs.ts`) pour tous les onglets ; flèches gauche et droite, Début et Fin, panneau relié par `aria-controls` et `aria-labelledby`.
- Transitions de 150 ms, coupées par `prefers-reduced-motion`.
- Design à plat : ni ombre intérieure ni relief ; filets de 1 px (2 px pour une sélection forte), jamais fractionnaires ; contrôles secondaires et choix sur les fonds neutres (`fill`, `fillHover`, `fillActive`) ; aucune `color-mix()` dans les couleurs de l'interface (WebKit de macOS 13.0) : nuances calculées dans `palette.js`.
- Focus clavier : jamais de `outline` visible ni d'ombre propre écrasée ; un composant qui a sa propre ombre la déclare dans `--sh-own` et applique `box-shadow: var(--sh-own), var(--sh-focus)` (classe `sh` ou classe de composant) ; anneau intérieur (`focus-inset`) pour une zone qui défile dans un conteneur rogné ; fond d'un nouveau conteneur : fixer `--focus-gap` s'il n'utilise pas une classe de fond connue.
- Conversion : toute option nouvelle est lue dans l'instantané `RunSettings` pris au lancement (jamais dans la session pendant la conversion), ajoutée à `DEFAULT_OPTIONS` si elle est réinitialisable, et désactivée à l'écran pendant la conversion.
- Menu latéral : libellés à 14 px (`text-body`).
- Actions de l'application (écrans, ajout de polices, conversion, Réglages) : un seul point d'entrée, `actions` ; dans
  l'application, les raccourcis sont affichés par les menus natifs, jamais globaux au système ; sous macOS et Linux,
  les menus les déclenchent ; sous Windows, deux voies subsistent : le gestionnaire clavier de l'interface prend en
  charge les raccourcis quand la vue WebView2 a le focus (D-W1-7), les menus natifs dans les autres cas ; aucun effet
  de double déclenchement signalé en recette native. Ce gestionnaire sert aussi au navigateur.
- Aperçu avancé : les réglages d'aperçu (texte, taille, interlettrage, interligne, longueur de ligne et marges des
  paragraphes, fond) ne sont jamais transmis à l'export, qui ne reçoit que les coordonnées des axes. L'aperçu utilise
  une police déclarée avec ses vraies plages (graisse, chasse, style) pour qu'aucune graisse ni italique ne soit
  simulé par le navigateur.
- CSS copié de l'Aperçu avancé : des déclarations à placer dans une règle CSS englobante (par exemple
  `.texte { … }`). En mode Paragraphe, `p { margin: 0; }` et `p + p { margin-top: 0.9em; }` sont des règles
  imbriquées (imbrication CSS standard) qui s'appliquent aux paragraphes de cette règle. En mode Cascade, aucune
  déclaration `font-size` unique : une taille par ligne.
- Panneau des réglages de l'Aperçu avancé : déplié par défaut ; son état repliable (disposition étroite) dure le
  temps de la session. Filtre « Variables uniquement » de Google Fonts : toujours facultatif.
- Mode Comparer : la colonne active est la seule cible des axes, du CSS et de l'export ; la permutation garde à
  chaque police sa position, et la colonne active suit sa police. Ses réglages (texte, mise en forme, fond) sont
  séparés de ceux des trois autres modes ; « Réinitialiser » ne touche qu'au mode affiché.
