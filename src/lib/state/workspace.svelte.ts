// Espace typographique (Aperçu avancé) : réglages de présentation, positions des axes et CSS.
// Ces réglages ne servent qu'à l'aperçu : ils ne modifient jamais les fichiers générés. Seule la position des axes
// peut être exportée, quand l'utilisateur choisit « Cette position » et l'ajoute à la conversion.
import type { FontItem } from './session.svelte';
import type { FaceInfo } from '../engine/types';

export type PreviewMode = 'specimen' | 'cascade' | 'paragraph';
export type PreviewBg = 'theme' | 'light' | 'dark';
export interface Presentation {
  size: number;
  tracking: number;
  leading: number;
}

export const LIMITS = {
  size: { min: 6, max: 320 },
  tracking: { min: -0.1, max: 0.3, step: 0.005 },
  leading: { min: 0.8, max: 2.5, step: 0.05 },
};
export const CASCADE = [96, 72, 56, 40, 32, 24, 18, 14, 12] as const;
/** Paragraphe : longueur de ligne maximale et espace entre deux paragraphes, appliqués à l'aperçu et copiés. */
export const MEASURE = '68ch';
export const PARAGRAPH_GAP = '0.9em';

const PRESENTATION: Record<PreviewMode, Presentation> = {
  specimen: { size: 56, tracking: 0, leading: 1.15 },
  cascade: { size: 0, tracking: 0, leading: 1.2 },
  paragraph: { size: 18, tracking: 0, leading: 1.55 },
};
const clone = () => structuredClone(PRESENTATION);

/** Largeur (classe OS/2 1 à 9) en pourcentage CSS. */
const WIDTH_PCT = [50, 62.5, 75, 87.5, 100, 112.5, 125, 150, 200];
const round = (v: number, d = 2) => Math.round(v * 10 ** d) / 10 ** d;

class Workspace {
  mode = $state<PreviewMode>('specimen');
  bg = $state<PreviewBg>('theme');
  /** Textes personnalisés ; vides, l'aperçu prend le texte par défaut de la langue. */
  text = $state('');
  paragraph = $state('');
  presentation = $state<Record<PreviewMode, Presentation>>(clone());
  /** Position des axes par police (valeurs absentes = valeur par défaut de l'axe). */
  positions = $state<Record<string, Record<string, number>>>({});
  /** Panneau des réglages déplié dans la disposition étroite (à 900 × 640) ; toujours visible au-delà. */
  panelOpen = $state(true);
  /** Familles chargées pour l'aperçu, avec les plages réelles de la police (pas de graisse ni d'italique simulés). */
  faces = $state<Record<string, string | null>>({});

  get current() {
    return this.presentation[this.mode];
  }

  /** Réinitialise la présentation (taille, interlettrage, interligne, fond) et la position des axes de la police. */
  reset(fontId?: string) {
    this.presentation = clone();
    this.bg = 'theme';
    if (fontId) delete this.positions[fontId];
  }

  /** Police chargée une seconde fois pour l'aperçu, déclarée avec ses plages réelles (graisse, chasse, inclinaison) :
   *  font-weight, font-stretch et font-style pilotent alors les vrais axes, ou désignent le style réel d'une
   *  police statique, sans synthèse du navigateur. */
  async ensureFace(item: FontItem) {
    if (!item.info || item.id in this.faces) return;
    this.faces[item.id] = null;
    const family = 'ftn-ws-' + item.id;
    try {
      const face = new FontFace(family, item.bytes.slice().buffer as ArrayBuffer, descriptors(item.info));
      await face.load();
      document.fonts.add(face);
      this.faces[item.id] = family;
    } catch {
      this.faces[item.id] = item.previewFamily ?? '';
    }
  }
}

export const workspace = new Workspace();

export function descriptors(info: FaceInfo): FontFaceDescriptors {
  const axis = (tag: string) => info.axes.find((a) => a.tag === tag);
  const wght = axis('wght');
  const wdth = axis('wdth');
  const slnt = axis('slnt');
  const stretch = WIDTH_PCT[Math.min(9, Math.max(1, info.widthClass || 5)) - 1];
  return {
    weight: wght ? `${wght.min} ${wght.max}` : String(info.weight || 400),
    stretch: wdth ? `${wdth.min}% ${wdth.max}%` : `${stretch}%`,
    style: slnt ? `oblique ${Math.min(-slnt.max, -slnt.min)}deg ${Math.max(-slnt.max, -slnt.min)}deg` : info.italic ? 'italic' : 'normal',
  };
}

/** Déclarations CSS de la police à la position choisie : appliquées telles quelles à l'aperçu et copiées. */
export function fontDeclarations(info: FaceInfo, pos: Record<string, number>): [string, string][] {
  if (!info.variable) {
    const decl: [string, string][] = [['font-weight', String(info.weight || 400)]];
    if (info.italic) decl.push(['font-style', 'italic']);
    const stretch = WIDTH_PCT[Math.min(9, Math.max(1, info.widthClass || 5)) - 1];
    if (stretch !== 100) decl.push(['font-stretch', `${stretch}%`]);
    return decl;
  }
  const decl: [string, string][] = [];
  const rest: string[] = [];
  for (const a of info.axes) {
    const v = round(pos[a.tag] ?? a.default);
    if (a.tag === 'wght') decl.push(['font-weight', String(v)]);
    else if (a.tag === 'wdth') decl.push(['font-stretch', `${v}%`]);
    else if (a.tag === 'slnt') decl.push(['font-style', v === 0 ? 'normal' : `oblique ${round(-v)}deg`]);
    else rest.push(`"${a.tag}" ${v}`);
  }
  if (!info.axes.some((a) => a.tag === 'slnt') && info.italic) decl.push(['font-style', 'italic']);
  if (rest.length) decl.push(['font-variation-settings', rest.join(', ')]);
  return decl;
}

/** Mise en forme de l'aperçu : taille (sauf en cascade, où elle dépend de la ligne), interligne, interlettrage, et
 *  longueur de ligne en paragraphe. */
export function presentationDeclarations(mode: PreviewMode, p: Presentation): [string, string][] {
  const decl: [string, string][] = [];
  if (mode !== 'cascade') decl.push(['font-size', `${round(p.size, 1)}px`]);
  decl.push(['line-height', String(round(p.leading))]);
  decl.push(['letter-spacing', p.tracking === 0 ? '0' : `${round(p.tracking, 3)}em`]);
  if (mode === 'paragraph') decl.push(['max-width', MEASURE]);
  return decl;
}

export const styleOf = (decl: [string, string][]) => decl.map(([k, v]) => `${k}: ${v};`).join(' ');
