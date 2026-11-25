# Fontshift — identité visuelle (logo n° 05, aplats) · version 5, Lemon

Assets de marque intégrés dans l'application (icônes, logo de l'interface, favicons).

Version 5 (Fontshift 1.6) : l'or est remplacé par Lemon #D5F855, identité officielle partagée avec le site fontshift.app.
Forme haute Lemon ; forme basse et logotype en Carbon #0C0F14 sur fond clair et en Ice White #F4F6FB sur fond sombre ;
sur fond clair, la forme Lemon est cernée d'un filet intérieur olive #526718. Icônes : pavé Carbon, F Lemon et Ice White.
Tracés, proportions et logotype inchangés. La planche des variantes de couleur en or (version 2) est retirée ;
elle reste dans l'historique du dépôt.

Version 4 : logotype en Instrument Sans 600, espacement affiné (approche −1 %, « Fo » resserré, « ft » séparé) ;
Syne est abandonnée, les titres de l'application passent en Inter comme le reste du texte.

Version 3 : l'application s'appelle Fontshift et le coin haut-droit
de la forme basse du F est affiné (environ 69° au lieu de 82°) : son bord droit penche dans le même sens
que l'extrémité de la barre or.

Changements de la version 2 par rapport à la version 1 :
- les deux formes du F sont nettement séparées, avec un écart constant de 4,5 % de la hauteur ;
- le vert est retiré : la forme haute est en or, la forme basse en encre sur fond clair et en ivoire sur fond sombre ;
- le logotype passe d'Urbanist à Syne 600.

## Fichiers

| Dossier | Contenu |
|---|---|
| `svg/` | Logos vectoriels (vrais tracés, aucune image incorporée) |
| `png/` | Logos 2400 px et monogrammes 1024 px, fond transparent |
| `macos/` | Icône 1024 px (SVG + PNG), `Fontshift.iconset` (16 à 1024 px), `Fontshift.icns` |
| `web/` | `favicon.svg`, `favicon.ico` (16/32/48), PNG 16/32/48, `apple-touch-icon.png`, `icon-192/512.png`, `site.webmanifest`, balises `head.html` |
| `preview/` | Planche d'identité, planche des 6 thèmes (captures réelles, `e2e/themes_board.py`) et fichier JSON des thèmes |

Logos SVG : `fontshift-logo-{dark,light,black,white}.svg` (horizontal) et
`fontshift-monogram-{dark,light,black,white}.svg`. `fontshift-wordmark.svg` est le logotype seul
en `currentColor`, pour l'interface.

- `dark` : pour fonds sombres (Lemon #D5F855, Ice White #F4F6FB)
- `light` : pour fonds clairs (Lemon #D5F855 cerné d'un filet olive #526718, Carbon #0C0F14)
- `black` / `white` : monochromes, avec le même écart entre les deux formes

## Règles

- Zone de protection : x = hauteur de la barre Lemon, tout autour du logo.
- Tailles minimales : logo horizontal 24 px de haut, monogramme seul 16 px.
- Proportions : capitales du logotype = 0,365 × hauteur du monogramme ; écart monogramme / logotype = 0,168 × ;
  séparation des deux formes = 0,045 ×.
- Aplats uniquement : pas de dégradé, d'ombre ni de halo.
- Couleurs : uniquement celles de `source/brand-colors.json`, seule source partagée avec l'application (`src/lib/theme/palette.js`).
- Filet olive : intérieur à la forme Lemon, 2,5 % de la hauteur du monogramme (1 px pour un logo de 40 px de haut) ;
  dans l'interface, au moins 1 px à l'écran. Jamais sur fond sombre ni sur les icônes.
- Les icônes (pavé Carbon, F Lemon et Ice White) restent identiques quel que soit le thème de l'application.
- Dans l'interface, le logo est le même dans les six thèmes : forme haute Lemon, forme basse et logotype en Carbon
  en clair et en Ice White en sombre.

## Construction

La forme haute du monogramme est reprise sans modification du tracé validé (courbes de Bézier).
Le bord supérieur de la forme basse suit une courbe parallèle au bord inférieur de la forme haute,
à distance constante, jusqu'au contour gauche du F. Les autres bords conservent leurs courbes d'origine.
Le logotype est composé en Instrument Sans (SIL Open Font License 1.1, graisse 600, chevauchements supprimés,
espacement affiné),
puis converti en contours : aucune police n'est nécessaire pour afficher le logo.

## Régénération

`python3 design/brand/source/build_brand.py` reconstruit, depuis `monogram.json`, `wordmark.json` et `brand-colors.json`,
les dossiers `svg/`, `png/`, `macos/`, `desktop/` et `web/`, les icônes de `src-tauri/icons/` (CLI Tauri du projet,
sans téléchargement ; `icon.icns` repris du gabarit macOS) et `brand-geometry.json`. Deux exécutions produisent les
mêmes fichiers, octet pour octet. `python3 design/brand/source/board.py` refait la planche d'identité.
`gen_wordmark.py` et `separate.py` ne servent qu'à redessiner les tracés : ils ne sont pas à relancer pour un
changement de couleur.
