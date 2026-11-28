// Code d'intégration : règles @font-face et thème Tailwind v4 à partir des fichiers produits.
import type { FontDisplay, SavedOutput } from './state/session.svelte';

const FORMAT_CSS: Record<string, string> = {
  woff2: 'woff2',
  woff: 'woff',
  ttf: 'truetype',
  otf: 'opentype',
};
const ORDER = ['woff2', 'woff', 'ttf', 'otf'];

export interface FaceRule {
  family: string;
  weight: string;
  stretch: string;
  fontStyle: string;
  /** Style écrit même quand il vaut normal (règle droite d'une variable à axe ital, suivie de sa règle italique). */
  explicitStyle?: boolean;
  /** Réglage d'axe propre à la règle (italique d'une variable à axe ital : "ital" 1). */
  variation?: string;
  files: Record<string, string>; // format → nom de fichier
}

/** Regroupe les formats d'une même police (même origine, même nom de base).
 *  - EOT d'une police variable : le moteur l'écrit à part, en instance statique par défaut (« Famille-Regular.eot »).
 *    Seul dans sa règle, il masquait la police variable à sa graisse dans Chrome (règle choisie, chargement impossible,
 *    police de secours). Il est rangé dans la règle de la police variable de même origine : lignes EOT en tête, comme
 *    pour une police statique, ignorées des navigateurs actuels qui chargent les formats modernes ; Internet Explorer,
 *    seul lecteur d'EOT, ignore les plages de graisse et de largeur et le traite en graisse normale. Sans police
 *    variable de même origine (conversion en EOT seul), l'EOT garde sa règle.
 *  - Fichier variable à axe ital : deux règles sur les mêmes fichiers, droite puis italique, la seconde avec
 *    font-variation-settings: "ital" 1 (l'EOT, instance droite, reste dans la règle droite). Avec une seule règle,
 *    Chromium incline le dessin droit par simulation et WebKit ajoute cette inclinaison à l'axe ital ; avec deux règles
 *    sans le réglage, Chromium affiche le droit. Mesuré au pixel (lot 4E). Plages de graisse et de largeur conservées. */
export function faceRules(outputs: SavedOutput[]): FaceRule[] {
  type Group = FaceRule & { ital: boolean; source: string; variable: boolean };
  const byStem = new Map<string, Group>();
  for (const o of outputs) {
    // Par police d'origine : deux fichiers homonymes renommés « (2) » à l'écriture gardent chacun leur règle.
    const key = o.sourceId + '\u0000' + o.stem + '\u0000' + o.family;
    let rule = byStem.get(key);
    if (!rule) {
      rule = { family: o.family, weight: o.weight, stretch: o.stretch, fontStyle: o.fontStyle, files: {}, ital: !!o.italAxis, source: o.sourceId, variable: !!o.variable };
      byStem.set(key, rule);
    }
    rule.files[o.format] = o.name;
  }
  const groups = [...byStem.values()];
  for (const g of groups) {
    if (g.variable || Object.keys(g.files).join() !== 'eot') continue;
    const host = groups.find((v) => v.variable && v.source === g.source && v.family === g.family && !v.files.eot);
    if (!host) continue;
    host.files.eot = g.files.eot;
    g.files = {};
  }
  return groups
    .filter((g) => Object.keys(g.files).length)
    .flatMap(({ ital, source: _source, variable: _variable, ...r }) => {
      if (!ital || r.fontStyle !== 'normal') return [r];
      const { eot: _eot, ...modern } = r.files;
      return [{ ...r, explicitStyle: true }, { ...r, fontStyle: 'italic', variation: '"ital" 1', files: modern }];
    });
}

/** Chaîne CSS entre guillemets : barre oblique inverse, guillemet et caractères de contrôle échappés. */
const q = (s: string) =>
  '"' + s.replace(/[\\"]/g, (c) => '\\' + c).replace(/[\u0000-\u001F\u007F]/g, (c) => '\\' + c.charCodeAt(0).toString(16) + ' ') + '"';

/** Chemin par défaut des polices dans le CSS : à côté de la feuille. */
export const DEFAULT_URL_PREFIX = './';
export type UrlPrefixError = 'protocol' | 'chars' | 'format';

/** Normalise le chemin des url() : relatif (./, fonts/, ../fonts/) ou depuis la racine du site (/assets/fonts/).
 *  Vide → ./ ; « \ » → « / » ; barres doublées réduites ; barre finale ajoutée. Refusés : protocoles et adresses
 *  complètes (http:, data:, //…), caractères de contrôle, guillemets doubles, accents graves, ?, #, <, >, {, }, ;, *,
 *  « url( », % qui n'introduit pas un octet encodé, chemins de plus de 200 caractères. */
export function normalizeUrlPrefix(raw: string): { value: string } | { error: UrlPrefixError } {
  let s = raw.trim();
  if (!s) return { value: DEFAULT_URL_PREFIX };
  if (/[\u0000-\u001F\u007F-\u009F]/.test(s)) return { error: 'chars' };
  s = s.replace(/\\/g, '/');
  if (/^[a-z][a-z0-9+.-]*:/i.test(s) || s.startsWith('//')) return { error: 'protocol' };
  if (/["`<>{};?#*]|url\(/i.test(s) || /%(?![0-9a-f]{2})/i.test(s)) return { error: 'chars' };
  s = s.replace(/\/{2,}/g, '/');
  if (s === '.') s = './';
  if (!s.endsWith('/')) s += '/';
  if (s.length > 200) return { error: 'format' };
  return { value: s };
}

/** Adresse d'un fichier dans le CSS : préfixe + nom réellement écrit, % # ? du nom encodés (sinon lus comme octet
 *  encodé, fragment ou requête). Espaces, parenthèses et lettres accentuées restent tels quels, entre guillemets. */
export const fontUrl = (prefix: string, name: string) => prefix + name.replace(/[%#?]/g, (c) => encodeURIComponent(c));

export function cssForRule(r: FaceRule, display: FontDisplay = 'swap', prefix = DEFAULT_URL_PREFIX): string {
  const lines = ['@font-face {', `  font-family: ${q(r.family)};`];
  const srcs: string[] = [];
  if (r.files.eot) {
    lines.push(`  src: url(${q(fontUrl(prefix, r.files.eot))});`);
    srcs.push(`url(${q(fontUrl(prefix, r.files.eot) + '?#iefix')}) format("embedded-opentype")`);
  }
  for (const f of ORDER) if (r.files[f]) srcs.push(`url(${q(fontUrl(prefix, r.files[f]))}) format(${q(FORMAT_CSS[f])})`);
  lines.push('  src: ' + srcs.join(',\n       ') + ';');
  lines.push(`  font-weight: ${r.weight};`);
  if (r.stretch) lines.push(`  font-stretch: ${r.stretch};`);
  if (r.fontStyle && (r.fontStyle !== 'normal' || r.explicitStyle)) lines.push(`  font-style: ${r.fontStyle};`);
  if (r.variation) lines.push(`  font-variation-settings: ${r.variation};`);
  lines.push(`  font-display: ${display};`, '}');
  return lines.join('\n');
}

export function buildCss(outputs: SavedOutput[], display: FontDisplay = 'swap', prefix = DEFAULT_URL_PREFIX): string {
  const rules = faceRules(outputs);
  return ['/* Fontshift · fontshift-fonts.css */', '', ...rules.map((r) => cssForRule(r, display, prefix)).flatMap((r) => [r, ''])].join('\n').trimEnd() + '\n';
}

export const slug = (s: string) => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

/** Thème Tailwind v4 : une variable --font-* par famille, puis un exemple d'usage Twig. */
export function tailwindSnippet(outputs: SavedOutput[], twigComment: string): string {
  const families = [...new Set(outputs.map((o) => o.family))];
  const first = families[0] ? slug(families[0]) : 'sans';
  return [
    '@import "tailwindcss";',
    '@import "./fontshift-fonts.css";',
    '',
    '@theme {',
    ...families.map((f) => `  --font-${slug(f)}: ${q(f)}, sans-serif;`),
    '}',
    '',
    `{# ${twigComment} #}`,
    `<h1 class="font-${first} font-semibold">…</h1>`,
  ].join('\n');
}

export type Token = { k: 'k' | 'p' | 's' | 'x' | 'm'; text: string };

/** Coloration minimale (CSS et Twig) pour l'affichage du code. Une ligne vide n'a aucun élément : l'affichage la rend
 *  par un saut de ligne, pour qu'une copie par sélection redonne exactement le code (sans espace ajoutée). */
export function highlight(code: string): Token[][] {
  return code.split('\n').map((line) => {
    if (/^\s*(\/\*|\{#)/.test(line)) return [{ k: 'm', text: line }];
    const out: Token[] = [];
    const re = /(@[\w-]+)|("[^"]*")|(^\s*[\w-]+(?=\s*:))|(class(?==))|([^@"]+?(?=@|"|$))/g;
    let m: RegExpExecArray | null;
    let last = 0;
    while ((m = re.exec(line))) {
      if (m.index > last) out.push({ k: 'x', text: line.slice(last, m.index) });
      if (m[1]) out.push({ k: 'k', text: m[1] });
      else if (m[2]) out.push({ k: 's', text: m[2] });
      else if (m[3] || m[4]) out.push({ k: 'p', text: m[3] || m[4] });
      else out.push({ k: 'x', text: m[0] });
      last = re.lastIndex;
      if (m[0] === '') re.lastIndex++;
    }
    if (last < line.length) out.push({ k: 'x', text: line.slice(last) });
    return out;
  });
}
