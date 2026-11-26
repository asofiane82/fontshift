# Fontshift Desktop — Audit des capacités face aux options de Transfonter

Audit en lecture seule, réalisé sur l'état du lot 4D (parent `56cc6e9`). Aucune fonctionnalité de cet audit n'a été
développée et le moteur n'a pas été modifié. But : préparer les derniers arbitrages de la 1.6.0 et la feuille de
route 1.7.0. Rapport validé par l'utilisateur et conservé comme référence de la feuille de route (`ROADMAP.md`).

Suite donnée (décision de l'utilisateur, 26 novembre 2026) : un lot technique 4E, distinct du lot 4D et à autoriser
après la recette native macOS, retient le préfixe personnalisable des URL du CSS, la réinitialisation des options de
conversion (hors destination), l'instantané de toutes les options au lancement d'une conversion, la désactivation des
contrôles concernés pendant la conversion, et la vérification (avec correction si les métadonnées existantes
suffisent) du CSS des polices variables à axe `ital`. Les autres fonctions sont reportées à la 1.7.0.

Fichiers de référence :

- moteur Python (Pyodide) : `engine/fontaine_engine.py` (`convert`, `subset_unicodes`, `apply_subset`, `instantiate`,
  `_css_meta`, `to_truetype`, `merge`, `describe`) ;
- CSS généré : `src/lib/css.ts` (`faceRules`, `cssForRule`, `buildCss`, `tailwindSnippet`) ;
- options et conversion : `src/lib/state/session.svelte.ts` (`Session`, `loadOptions`, `saveOptions`, `jobsFor`,
  `start`) ; écran `src/screens/Conversion.svelte` ; écriture `src/lib/platform.ts` (`writeOutput`) et
  `src-tauri/src/lib.rs` (`write_file`, `unique_path`, `prepare_output_dir`).

Légende : **Disponible**, **Partiel**, **Absent**. « Moteur » = ce que `fontaine_engine.py` fait réellement ;
« FontTools » = ce que la bibliothèque embarquée (4.62.1) permettrait, sans que Fontshift l'utilise.

## Synthèse

| Fonction | État | Moteur à modifier ? | Complexité | Risque | Intérêt web |
|---|---|---|---|---|---|
| Regroupement des familles dans le CSS | Disponible | non | — | — | élevé |
| Graisses | Disponible | non | — | — | élevé |
| Italiques et obliques | Partiel (axe `ital`) | non (CSS) | faible | faible | moyen |
| Largeurs, polices condensées | Disponible | non | — | — | moyen |
| Plages de graisses des variables | Disponible | non | — | — | élevé |
| Jeu de caractères personnalisé | Disponible | non | — | — | élevé |
| Subsets Latin et Latin étendu | Disponible | non | — | — | élevé |
| Plages Unicode personnalisées | Disponible (dans « Personnalisé ») | non | — | — | moyen |
| `unicode-range` dans le CSS | Absent | non pour Latin, oui pour un subset personnalisé exact | moyenne | moyen | moyen (élevé avec plusieurs subsets par famille) |
| Hinting conservé ou supprimé | Partiel (toujours conservé) | oui | faible | moyen | faible à moyen |
| `local()` dans `@font-face` | Absent | non pour les fichiers entiers, oui pour les instances | faible à moyenne | moyen | faible |
| Préfixe des URL du CSS | Absent | **non** | faible | faible | **élevé** |
| Page HTML de démonstration | Absent | non | moyenne | faible | moyen |
| Encodage Base64 | Absent | non | moyenne | moyen | faible |
| Correction des métriques verticales | Absent | oui | élevée | élevé | moyen |
| Enregistrement des options | Disponible | non | — | — | élevé |
| Réinitialisation des options | Absent | non | faible | faible | moyen |

## Détail par fonction

### Regroupement des familles dans le CSS — Disponible

- Interface : automatique, une règle `@font-face` par fichier produit, tous formats d'un même fichier réunis dans
  un seul `src` (woff2, puis woff, ttf, otf ; eot avec `?#iefix`). Les styles d'une famille partagent le même
  `font-family` et se distinguent par `font-weight`, `font-style`, `font-stretch` : liaison de styles correcte.
- Moteur : `_css_meta` lit le nom de famille typographique (ID 16, sinon 1) et le style (ID 17, sinon 2).
- Code : `faceRules` (regroupement par nom de fichier + famille), `cssForRule`, `buildCss` (`src/lib/css.ts`).
- En plus de Transfonter : fusion de statiques en une variable (`merge`, cartes de fusion de la Conversion).
- Limite : règles dans l'ordre de conversion, sans tri par famille et graisse ni commentaire par famille.
- Intégration d'un tri : faible, frontal seulement ; risque faible.

### Graisses — Disponible

- Statique : `font-weight` = `usWeightClass` (OS/2). Instance d'une variable : `instantiate` réécrit
  `usWeightClass` à la valeur de `wght`.
- Interface : « Styles à générer » (neuf graisses, droites et italiques selon la police), « Cette position » et
  « Toutes les instances » dans l'Aperçu avancé.
- Code : `_css_meta`, `instantiate`, `jobsFor`, `WEIGHTS`, `capability` (`session.svelte.ts`).

### Italiques et styles obliques — Partiel

- Statique : `italic` si `fsSelection` bit 0 ou `macStyle` bit 1 (`_is_italic`).
- Variable à axe `slnt` : `font-style: oblique Xdeg Ydeg` (angles inversés, conformes à CSS).
- Variable à axe `ital` (0–1) : `font-style: normal` seulement. Sans seconde règle `font-style: italic` (même
  fichier, `font-variation-settings: "ital" 1` ou description de plage), un `<em>` peut être simulé par le
  navigateur au lieu d'utiliser l'axe. À traiter dans `cssForRule` (frontal) : deux règles pour ces fichiers.
- Complexité faible, risque faible (CSS seulement), intérêt moyen (peu de polices web ont un axe `ital`).

### Largeurs et polices condensées — Disponible

- Statique : `usWidthClass` converti en pourcentage (`WIDTH_CLASS_TO_PCT`), `font-stretch` omis à 100 %.
- Variable : plage `wdth` (« 75% 100% »). Instances : `usWidthClass` recalculé.
- Code : `_css_meta`, `instantiate`.

### Plages de graisses des polices variables — Disponible

- `font-weight: <min> <max>` depuis l'axe `wght` ; `font-stretch` de même pour `wdth` (`_css_meta`).

### Jeu de caractères personnalisé (`customText`) — Disponible

- Interface : « Jeu de caractères » → « Personnalisé… », champ libre (« Ex. ABCabc0123 € ou U+0000-00FF »), mémorisé.
- Moteur : `subset_unicodes(mode="custom")` accepte des caractères tapés et des plages `U+XXXX-YYYY`, ajoute
  toujours l'espace et l'espace insécable ; `apply_subset` (Subsetter FontTools : toutes les fonctions OpenType,
  noms et hinting conservés, `.notdef` gardé).
- Code : `subset_unicodes`, `apply_subset`, `jobsFor` (`subset`, `customText`).

### Subsets Latin et Latin étendu — Disponible

- Plages identiques à celles de Google Fonts (`LATIN`, `LATIN_EXT`). « Latin étendu » = Latin + Latin Ext.
- Interface : liste « Jeu de caractères » (Complet, Latin, Latin étendu, Personnalisé…).

### Plages Unicode personnalisées — Disponible, dans le champ « Personnalisé »

- Pas de champ séparé : les plages se saisissent dans le même champ que les caractères (voir ci-dessus).
- Amélioration possible (frontal) : aide ou validation des plages saisies. Complexité faible.

### Propriété CSS `unicode-range` — Absente

- Le CSS n'écrit pas `unicode-range`. Les plages Latin et Latin étendu existent côté moteur mais ne sont pas
  renvoyées à l'interface.
- Faisable sans moteur pour Latin et Latin étendu (recopier les plages dans `css.ts`, au risque d'une double
  source) ; pour un subset personnalisé, la plage exacte doit venir de la `cmap` réelle du fichier produit : le
  moteur devrait la renvoyer dans `outputs`.
- Risque : une plage plus étroite que le contenu réel fait basculer des caractères sur la police de secours.
  Intérêt réel surtout si Fontshift produit plusieurs subsets d'une même famille (fichier Latin + fichier Latin
  étendu, comme Google Fonts) : fonctionnalité plus large à arbitrer pour la 1.7.0.

### Conservation ou suppression du hinting — Partiel

- Toujours conservé : sans subset, le fichier est réencodé tel quel ; avec subset, `opts.hinting = True`.
  Exception : la conversion CFF → TTF (`to_truetype`, cu2qu) produit des contours TrueType sans instructions.
- Suppression : absente. FontTools la permet (Subsetter `hinting=False`, suppression de `fpgm`, `prep`, `cvt `,
  `hdmx`, `VDMX`, `LTSH` et des instructions des glyphes) : modification du moteur, complexité faible, risque moyen
  (rendu Windows à petite taille). Gain de poids réel mais modeste après WOFF2.

### `local()` dans les déclarations `@font-face` — Absent

- Le CSS ne propose que `url()`. `describe` renvoie déjà le nom complet (ID 4) et le nom PostScript (ID 6) du
  fichier source : `local("…")` est possible sans moteur pour les fichiers convertis entiers ; pour les instances
  et les fusions, les noms changent (`instantiate`, `merge`) et le moteur devrait les renvoyer dans `outputs`.
- Risque : une version locale différente (ancienne, autre fonderie) remplace silencieusement la police du site ;
  pratique aujourd'hui déconseillée (empreinte numérique, incohérences). Intérêt faible.

### Préfixe personnalisable des URL du CSS — Absent (étude ci-dessous)

### Page HTML de démonstration — Absente

- Faisable dans l'interface seule : après `buildCss`, écrire `fontshift-demo.html` (lien vers
  `fontshift-fonts.css`, un spécimen par règle : famille, graisse, style, largeur) avec `writeOutput`.
- Complexité moyenne (gabarit, localisation, échappement des noms, option à mémoriser), risque faible.
- Intérêt moyen : vérification rapide dans un navigateur, transmission à un client.

### Encodage Base64 — Absent

- Faisable dans l'interface : les octets (`out.data`) sont disponibles dans `start` avant l'écriture ;
  `url(data:font/woff2;base64,…)` dans le CSS. À prévoir : un seul format (WOFF2) en Base64, affichage tronqué
  dans Résultats (CSS de plusieurs centaines de ko), copie volumineuse, cohérence affiché/copié/enregistré.
- Complexité moyenne, risque moyen (mémoire, interface). Intérêt faible pour le web actuel (pas de mise en cache
  séparée, +33 % de poids) ; utile pour des e-mails ou des widgets autonomes.

### Correction des métriques verticales — Absente

- Le moteur lit les métriques (`_metrics`, pour l'aperçu) mais ne modifie ni `hhea`, ni `OS/2` (`sTypo*`,
  `usWin*`, bit `USE_TYPO_METRICS`).
- Faisable avec FontTools (modification du moteur). Complexité élevée : choix de la règle (Google Fonts, Webfont
  Strategy), polices variables, collections, fusion. Risque élevé : hauteurs de ligne modifiées sur les sites
  existants. Intérêt moyen ; à réserver à une option explicite, désactivée par défaut.

### Enregistrement des options de conversion — Disponible

- `saveOptions` écrit `fontaine.options` (stockage local) : formats, styles, jeu de caractères, texte personnalisé,
  CSS, font-display, dossier de destination ; `loadOptions` les relit au démarrage, valeurs inconnues ignorées.
- Constat : l'option CSS et font-display sont figées au lancement (lot 4D). Formats, styles et jeu de caractères
  sont lus police par police pendant la conversion (`jobsFor`) et restent modifiables à l'écran : un changement
  en cours s'applique aux polices suivantes (préexistant). Le CSS reste exact (il décrit les fichiers réellement
  produits). Correctif simple si l'on veut des options toutes figées : instantané des options au début de `start`.

### Réinitialisation des options de conversion — Absente

- « Rétablir les réglages par défaut » (Réglages) ne remet à zéro que le thème, l'apparence et la langue
  (`prefs.reset`) ; `fontaine.options` n'est pas touché. L'Aperçu avancé a sa propre réinitialisation (mise en
  forme de l'aperçu).
- Faisable dans l'interface : méthode `resetOptions` dans `Session` + bouton (Conversion ou Réglages) ; destination
  à exclure ou non (à arbitrer). Complexité faible, risque faible.

## Étude particulière : préfixe des URL dans le CSS

Exemples visés : `./` (comportement actuel), `../fonts/`, `/assets/fonts/`. Le réglage ne concerne que les
`url()` des `@font-face`, pas le dossier physique.

**Peut-on l'ajouter sans modifier le moteur ? Oui.** Le moteur ne produit ni CSS ni chemin ; les URL sont écrites
par `cssForRule` (`'./' + r.files[f]`).

Points examinés :

- **Où intervenir** : `cssForRule(r, display, prefix)` et `buildCss(outputs, display, prefix)`, même mécanisme que
  `font-display` ; option `urlPrefix` dans `Session` (défaut `./`), enregistrée par `saveOptions`, figée au lancement
  dans `start` et rangée dans `RunResults` pour l'afficher dans Résultats.
- **Normalisation** : barres obliques inverses → `/` ; barre finale ajoutée si absente ; `.` → `./` ; vide → `./`
  (comportement actuel). Accepter les chemins relatifs, absolus (`/assets/fonts/`) et, au choix, les URL complètes
  (`https://cdn…/fonts/`). Refuser retours à la ligne, guillemets, `url(`, `;`, `{`, `}` et `\`.
- **Échappement** : l'URL est déjà entre guillemets doubles (`q()`, qui n'échappe aujourd'hui que `"`) ; le préfixe
  validé n'en contiendra pas. Les noms de fichiers peuvent contenir espaces et parenthèses (« Inter (2).woff2 ») :
  valides entre guillemets ; un encodage `%20` serait plus robuste pour certains outils (à trancher, même règle que
  pour `./` aujourd'hui).
- **Formats** : tous concernés de la même façon, y compris EOT (`src: url("<préfixe>x.eot")` et `?#iefix`).
- **Fichiers renommés** : le CSS utilise déjà le nom réellement écrit (`writeOutput` renvoie le chemin, `start`
  en garde le nom ; `unique_path` ajoute « (2) ») : le préfixe se place devant ce nom, sans autre changement.
- **Cohérence affiché / copié / enregistré** : assurée par le même `results.css` (comme pour font-display). Le
  thème Tailwind importe `./fontshift-fonts.css` : chemin de la feuille, pas des polices, inchangé (ou option à part).
- **Rétrocompatibilité** : défaut `./`, anciens réglages sans `urlPrefix` → `./` ; CSS identique octet pour octet
  tant que l'option n'est pas changée.
- **Interface** : champ texte sous « Affichage au chargement », visible seulement si le CSS est généré, avec un
  aperçu de la première URL et une aide localisée FR/EN/ES.
- **Complexité** : faible (une demi-journée avec contrôles : normalisation, cinq formats, renommage, mémorisation,
  conversion réelle). **Risque de régression** : faible (défaut identique). **Intérêt** : élevé pour un intégrateur
  (dossier `fonts/` à côté du CSS, ressources de thème WordPress, Twig, Vite).

## Recommandations pour la 1.7.0 (à arbitrer)

1. Préfixe des URL du CSS (frontal seul, intérêt élevé, risque faible).
2. Réinitialisation des options de conversion et options toutes figées au lancement (frontal, faible).
3. Deux règles pour les variables à axe `ital` (frontal, faible).
4. Page HTML de démonstration (frontal, moyenne).
5. À étudier avant décision (moteur) : suppression du hinting, `unicode-range` exact avec subsets multiples,
   métriques verticales (option explicite). Base64 et `local()` : non recommandés par défaut.
