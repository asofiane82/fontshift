# Refonte Lemon de l'application de bureau : suivi des lots

Chaque lot est validé avant son commit. Les points de la recette finale sont dans `RECETTE.md`.

| Lot | Contenu | État |
|---|---|---|
| 1 | Lemon thème par défaut, migration des préférences | validé, commit `d042f1f` |
| 2 | Logo et identité native Lemon | validé, commit `60d51d5` |
| 3A | Polices de l'interface, échelle typographique, composants partagés (`Button`), écran Conversion | validé, commit `da967e5` |
| 3B | Google Fonts, Résultats, Réglages, Aperçu avancé, finitions du convertisseur ; composants `Tabs` et `EmptyState`, champ `.field` | validé, commit `97120f7` |
| 4A | Menus natifs, raccourcis clavier, actions centralisées (`src/lib/actions.svelte.ts`, `src-tauri/src/menu.rs`), Réglages ouverts par le côté natif | validé sous Linux, commit du lot 4A ; validation native macOS à faire avant le lot 4B |

## Traité au lot 3B

- Barre d'action en fin de conversion à 900 × 640 : une seule rangée (71 px au lieu de 121, en français, anglais et espagnol). Sous 880 px de
  large, Reconvertir et Nouvelle conversion gardent leur icône seule, avec leur libellé pour les lecteurs d'écran et
  en info-bulle ; le bilan peut passer sur deux lignes au lieu d'être tronqué.

## Réservé au lot 4

- Nouvelles fonctions typographiques de l'Aperçu avancé (le lot 3B n'a touché qu'à sa présentation).

## Avant publication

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
