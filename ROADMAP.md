# Refonte Lemon de l'application de bureau : suivi des lots

Chaque lot est validé avant son commit. Les points de la recette finale sont dans `RECETTE.md`.

| Lot | Contenu | État |
|---|---|---|
| 1 | Lemon thème par défaut, migration des préférences | validé, commit `d042f1f` |
| 2 | Logo et identité native Lemon | validé, commit `60d51d5` |
| 3A | Polices de l'interface, échelle typographique, composants partagés (`Button`), écran Conversion | validé, commit `da967e5` |
| 3B | Google Fonts, Résultats, Réglages, Aperçu avancé, finitions du convertisseur ; composants `Tabs` et `EmptyState`, champ `.field` | validé, commit `97120f7` |
| 4A | Menus natifs, raccourcis clavier, actions centralisées (`src/lib/actions.svelte.ts`, `src-tauri/src/menu.rs`), Réglages ouverts par le côté natif | validé, commit `5c9de6c` ; testé sous Linux et validé par l'utilisateur sur macOS (Apple Silicon) ; Windows à vérifier |
| 4B | Aperçu avancé en espace de travail typographique : polices statiques et variables, trois modes d'aperçu, réglages d'aperçu repliables à 900 × 640, CSS détaillé (`src/lib/state/workspace.svelte.ts`) | validé, commit du lot 4B ; testé sous Linux (Chrome, WebKitGTK) ; recette macOS à faire avant le lot 4C |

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

## Proposé pour un lot 4C (retenu sur le principe, non commencé)

- Comparaison A/B dans l'Aperçu avancé : un quatrième mode « Comparer » dans les mêmes onglets, avec deux colonnes
  (deux polices, ou deux positions d'une même police variable) qui partagent le texte, la taille, l'interlettrage,
  l'interligne et le fond. L'inspecteur garde un seul jeu de réglages ; seul le bloc Axes passe sur la colonne
  active (A ou B). Le CSS et l'export portent sur la colonne active. Sous 860 px de large, les colonnes s'empilent.
  À lancer seulement après la synchronisation du lot 4B sur le Mac et sa recette macOS.

## Avant publication

- Fermeture ou sortie pendant une conversion (fenêtre, Cmd+Q, Ctrl+Q, Quitter) : demander une confirmation avant
  d'interrompre la conversion, sur macOS, Windows et Linux.
- Menu Aide : ajouter un lien localisé vers le site officiel, https://fontshift.app (anglais à la racine, `/fr/` et
  `/es/`), sur macOS, Windows et Linux. Il demandera d'autoriser l'ouverture de cette seule adresse
  (`opener:allow-open-url`, limitée à `https://fontshift.app/*`).

## Reporté au lot 6

- Retirer la dépendance `@fontsource-variable/jetbrains-mono` (`package.json` et `package-lock.json`) : la police n'est plus chargée depuis le lot 3A, le code et les données techniques utilisent IBM Plex Mono embarquée dans `src/assets/fonts/`. Changement de dépendance à valider au moment du lot 6.

## Règles conservées pour les lots suivants

- Ordre de tabulation : il suit l'ordre du document, dans l'ordre d'usage (sources, réglages, aperçu, puis barre d'action), et reste intuitif dans les deux dispositions. Aucun `tabindex` positif ; seuls 0 et -1 sont utilisés (onglets à tabulation itinérante, éléments internes).
- Onglets : composant `Tabs` (soulignés) ou fonction `tabKeys` (`src/lib/tabs.ts`) pour tous les onglets ; flèches gauche et droite, Début et Fin, panneau relié par `aria-controls` et `aria-labelledby`.
- Transitions de 150 ms, coupées par `prefers-reduced-motion`.
- Menu latéral : libellés à 14 px (`text-body`).
- Actions de l'application (écrans, ajout de polices, conversion, Réglages) : un seul point d'entrée, `actions` ; dans
  l'application, les raccourcis sont ceux des menus natifs, jamais globaux au système ; le gestionnaire clavier de
  repli ne sert qu'au navigateur.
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
