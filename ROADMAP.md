# Refonte Lemon de l'application de bureau : suivi des lots

Chaque lot est validé avant son commit. Les points de la recette finale sont dans `RECETTE.md`.

| Lot | Contenu | État |
|---|---|---|
| 1 | Lemon thème par défaut, migration des préférences | validé, commit `d042f1f` |
| 2 | Logo et identité native Lemon | validé, commit `60d51d5` |
| 3A | Polices de l'interface, échelle typographique, composants partagés (`Button`), écran Conversion | validé, commit du lot 3A |

## Reporté au lot 3B

- Barre d'action en fin de conversion à 900 × 640 : elle passe sur deux lignes (environ 120 px) pour afficher le bilan et les trois actions (Reconvertir, Nouvelle conversion, Voir les résultats). La rendre plus compacte sans retirer ni masquer d'action.

## Reporté au lot 6

- Retirer la dépendance `@fontsource-variable/jetbrains-mono` (`package.json` et `package-lock.json`) : la police n'est plus chargée depuis le lot 3A, le code et les données techniques utilisent IBM Plex Mono embarquée dans `src/assets/fonts/`. Changement de dépendance à valider au moment du lot 6.

## Règles conservées pour les lots suivants

- Ordre de tabulation : il suit l'ordre du document, dans l'ordre d'usage (sources, réglages, aperçu, puis barre d'action), et reste intuitif dans les deux dispositions. Aucun `tabindex` positif ; seuls 0 et -1 sont utilisés (onglets à tabulation itinérante, éléments internes).
- Transitions de 150 ms, coupées par `prefers-reduced-motion`.
- Menu latéral : libellés à 14 px (`text-body`).
