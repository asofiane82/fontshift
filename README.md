# Fontshift

Application de bureau légère (macOS, Windows, Linux) pour convertir des polices :
TTF, OTF, WOFF, WOFF2 et EOT, polices variables comprises, avec import depuis Google Fonts
et génération du CSS `@font-face`. Identité visuelle : logo n° 05 « Futuriste & Fluide » (monogramme F
Lemon et Carbon ou Ice White, logotype Instrument Sans, interface et titres en Inter). Anciennement « Fontaine » (renommée en 1.5.0). 6 thèmes en aplats (Lemon par défaut, puis Champagne & Encre, Navy, Burgundy, Raspberry & Rose et Plum) en clair et en sombre,
en français, anglais et espagnol.

## Ce que fait l'application

- **Conversion** : glisser-déposer sur toute la fenêtre ou bouton « Parcourir », file d'attente,
  aperçu de la police (lignes de référence réelles, détails, caractères), styles à générer pour les
  polices variables (fichier variable et/ou Regular, Italic, Bold… en fichiers séparés), formats de sortie,
  options, progression, annulation immédiate.
  - Entrées : TTF, OTF (CFF et CFF2), WOFF, WOFF2, TTC/OTC (chaque police de la collection
    devient une entrée), EOT non compressé. Type 1 et EOT compressé sont refusés avec un message clair.
  - Sorties : WOFF2, WOFF, TTF (CFF → TrueType par cu2qu), OTF (TrueType → CFF, conversion exacte),
    EOT 2.1 (Internet Explorer).
  - Polices variables : « Styles à générer » — le fichier variable et/ou chaque style choisi
    (Regular, Italic, Bold…), droit ou italique, en fichiers séparés.
    Une police variable ne peut pas sortir en OTF (CFF2 non généré) ; l'EOT est produit depuis
    l'instance par défaut. Ces deux cas sont signalés dans les Résultats.
  - Fusion en police variable : quand la liste contient plusieurs graisses statiques d'une même
    famille (droites ou italiques), l'app propose de les réunir en une police variable TrueType
    (axe `wght`, et `wdth` si les chasses diffèrent ; nommée `Famille-VariableFont_wght`).
    Graisse et chasse sont lues dans chaque fichier ; la compatibilité est vérifiée avant toute
    création (mêmes glyphes, mêmes points dans le même ordre, critère de `fontTools.varLib`).
    Au moindre glyphe incompatible, la fusion est refusée avec les caractères en cause et les
    fichiers sont convertis séparément. Les OTF sont passés ensemble en TrueType (cu2qu compatible).
    Si le crénage ne peut pas varier, celui du style de base est conservé et c'est signalé.
  - Jeux de caractères : complet, latin, latin étendu (plages de Google Fonts) ou liste personnalisée.
  - Fichier `fontshift-fonts.css` prêt à intégrer, dossier de destination au choix
    (par défaut `Bureau/Fontshift`). Chaque conversion range ses fichiers dans un sous-dossier
    au nom des polices (`Fontshift/Montserrat`, puis `Montserrat (2)`…) ; rien n'est écrasé.
- **Google Fonts** : catalogue officiel (mis en cache 7 jours), recherche, catégories,
  filtre « Variables uniquement », sélection multiple, téléchargement des fichiers officiels
  (variables quand ils existent) puis ajout à la conversion.
- **Aperçu avancé** (polices variables) : curseurs par axe, instances nommées, texte et taille d'aperçu,
  ligne CSS à copier, export de la police complète, d'une position précise ou de toutes les instances.
- **Résultats** : fichiers générés, code CSS et thème Tailwind v4, ouverture du dossier.
  Le gain de poids n'est affiché que pour un fichier qui contient toute la police d'origine ;
  un style extrait d'une police variable affiche son nom à la place. Le total compte tous les
  fichiers réellement écrits.
- **Réglages** (fenêtre séparée) : thème, apparence (clair, sombre, système) et langue
  (système, français, anglais, espagnol), indépendants, enregistrés automatiquement,
  appliqués aussitôt à toutes les fenêtres. Changer de langue n'interrompt pas une conversion.
- **Mises à jour** : vérification automatique au démarrage et recherche manuelle dans Réglages ›
  À propos ; rien n'est installé ni redémarré sans l'accord de l'utilisateur (voir plus bas).

Toute la conversion est locale : seuls le catalogue Google Fonts et la vérification des mises à jour
utilisent le réseau.

## Architecture

```
src/                     Interface Svelte 5 + Tailwind CSS 4
  lib/theme/palette.js   Source unique des couleurs (6 thèmes × 2 apparences, aplats, tokens sémantiques)
  lib/brand/             Logo et icône dans l'interface, lus depuis design/brand (aucune copie des tracés)
  styles/tokens.css      Généré : propriétés --ftn-* sur :root[data-theme][data-mode]
  app.css                @theme inline : les classes Tailwind lisent les tokens (bg-surface, text-fg-muted…)
  lib/i18n/locales/      fr.json, en.json, es.json (messages ICU : pluriels et variables)
  lib/prefs.svelte.ts    Préférences thème / apparence / langue, détection du système, synchronisation
  lib/engine/            Worker Pyodide + client (file d'appels, annulation)
  lib/state/             Session de conversion, catalogue Google Fonts, navigation
  components/, screens/  Composants réutilisables et écrans (aucune couleur ni chaîne en dur)
engine/                  Moteur Python (fontTools) et ses tests
src-tauri/               Côté natif Rust minimal : lecture/écriture des fichiers, dossier par défaut, langue du système,
                         mises à jour (tauri-plugin-updater)
e2e/                     Test de bout en bout de l'application compilée (tauri-driver)
design/brand/            Assets de marque : SVG vectoriels, PNG, icône macOS (.icns), icône Windows/Linux,
                         favicons, planches ; source/ contient les scripts qui les génèrent
```

Le moteur est **fontTools exécuté par Pyodide** (CPython en WebAssembly) dans un Web Worker :
une seule implémentation, identique sur les trois systèmes, sans binaire Python à compiler
pour chaque plateforme. Tout est embarqué ; l'application ne télécharge rien pour convertir.

## Développer

Prérequis : Node 22, Rust stable, et sous Linux les bibliothèques WebKitGTK
([liste Tauri](https://tauri.app/start/prerequisites/)).

```bash
npm install
npm run tauri dev        # application de bureau avec rechargement à chaud
npm run dev              # interface seule dans le navigateur (sans Google Fonts ni accès disque)
```

Modifier les couleurs : `src/lib/theme/palette.js`, puis `npm run prepare:assets`
(régénère `tokens.css`). Les nuances dérivées et les contrastes des thèmes sont calculés par
`design/brand/source/themes_build.py` à partir des trios de couleurs (ajustements validés compris) ;
la planche des thèmes (`design/brand/preview/fontshift-themes.png`) est faite de captures réelles :
`python3 e2e/themes_board.py` après une compilation (mêmes prérequis que le test de bout en bout).

Régénérer la marque (Python 3, numpy, Pillow, rsvg-convert) : `python3 design/brand/source/build_brand.py`.
Il refait tous les assets de `design/brand/` et les icônes de `src-tauri/icons/` (icône Windows et Linux par la CLI Tauri
du projet, `icon.icns` repris du gabarit Apple), avec les couleurs de `design/brand/source/brand-colors.json`, seule source
des couleurs de marque, aussi lue par `palette.js`. Redessiner les tracés (rare) demande en plus fontTools, uharfbuzz et
shapely : `gen_wordmark.py` puis `separate.py` avant `build_brand.py`. Ajouter une chaîne : la même clé dans les trois fichiers de `locales/`.

## Tester

```bash
npm run check            # types et composants Svelte
npm run test:engine      # moteur sous CPython (pip install fonttools brotli) puis sous Pyodide
cargo test --manifest-path src-tauri/Cargo.toml
python3 e2e/run.py       # Linux : Xvfb, webkit2gtk-driver, cargo install tauri-driver, pip install selenium
```

Le test de bout en bout ouvre l'application compilée, ajoute deux polices, lance la conversion,
vérifie les fichiers écrits sur le disque, parcourt les écrans, change le thème, l'apparence et la
langue dans la fenêtre Réglages et contrôle que la fenêtre principale suit. Les captures sont dans `e2e/shots/`.

## Construire les installeurs

```bash
npm run tauri build      # sur la machine cible : .dmg/.app (macOS), .msi/.exe (Windows), .deb/.rpm/.AppImage (Linux ; .rpm pour la recette interne, non distribué en 1.6.0)
```

Avec GitHub : pousser une étiquette `v1.2.0` déclenche `.github/workflows/release.yml`, qui produit
les installeurs macOS (Apple Silicon et Intel), Windows et Linux dans un brouillon de publication.
Sans certificat Apple, macOS demandera d'ouvrir l'application via clic droit › Ouvrir la première fois ;
les secrets `APPLE_*` du workflow permettent la signature et la notarisation.

macOS 13 minimum (moteur WebAssembly dans WKWebView), Windows 10/11 (WebView2), Linux avec WebKitGTK 4.1.

## Publier et mettre à jour

La compilation (GitHub Actions › Publication) produit les installeurs des quatre plateformes, puis
le lot `fontshift-telechargements` (installeurs sous des noms fixes et `version.json`) et, avec la
clé de mise à jour, le lot `fontshift-mises-a-jour` (`updates/<version>/` et `updates/latest.json`).

**Mises à jour automatiques.** Fontshift lit `https://fontshift.app/updates/latest.json` peu après
le démarrage (et à la demande dans Réglages › À propos) ; si une version plus récente existe, une
carte discrète s'affiche dans la barre latérale. L'application télécharge la mise à jour, vérifie
sa signature et l'installe ; le redémarrage reste au choix de l'utilisateur (sous Windows,
l'installeur ferme puis relance Fontshift). macOS, Windows (NSIS ou MSI) et Linux (AppImage et
.deb) sont pris en charge. Le .rpm n'est pas distribué en 1.6.0 : sous Fedora 45, rpm refuse la mise
à jour d'un paquet sans signature OpenPGP. Architecture, fabrication du manifeste, ordre de publication,
clé de signature et protocole de recette : `MISES-A-JOUR.md`.

1. Clé de signature : secrets du dépôt `TAURI_SIGNING_PRIVATE_KEY` et
   `TAURI_SIGNING_PRIVATE_KEY_PASSWORD` ; la clé publique correspondante est dans `tauri.conf.json`.
   Une étiquette `v*` sans ces secrets fait échouer la compilation.
   **Si la clé privée est perdue, les applications installées ne pourront plus être mises à jour.**
2. À chaque version : augmenter le numéro (package.json, tauri.conf.json, Cargo.toml), rédiger
   `notes-de-version/<version>.txt` (français, anglais, espagnol), compiler, puis déposer
   `updates/<version>/` sur le site et `updates/latest.json` en dernier.

**Signature macOS.** Avec les secrets `APPLE_CERTIFICATE` (certificat Developer ID Application en
base64), `APPLE_CERTIFICATE_PASSWORD`, `APPLE_SIGNING_IDENTITY` (« Developer ID Application: Nom (TEAMID) »),
`APPLE_ID`, `APPLE_PASSWORD` (mot de passe pour app) et `APPLE_TEAM_ID`, l'application est signée et
notarisée par Apple. Sans eux, elle reçoit une signature ad hoc (alerte au premier lancement).
