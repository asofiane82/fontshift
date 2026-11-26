// Espace typographique (Aperçu avancé) : réglages de présentation, positions des axes et CSS.
// Ces réglages ne servent qu'à l'aperçu : ils ne modifient jamais les fichiers générés. Seule la position des axes
// peut être exportée, quand l'utilisateur choisit « Cette position » et l'ajoute à la conversion.
import { untrack } from 'svelte';
import { session, type FontItem } from './session.svelte';
import type { FaceInfo } from '../engine/types';

export type PreviewMode = 'specimen' | 'cascade' | 'paragraph' | 'compare';
export type PreviewBg = 'theme' | 'light' | 'dark';
export type Column = 'a' | 'b';
export interface Presentation {
  size: number;
  tracking: number;
  leading: number;
}
/** Colonne du mode Comparer : sa police et sa propre position des axes (indépendante des autres modes et de
 *  l'autre colonne, même quand les deux colonnes affichent la même police). */
export interface Slot {
  fontId: string | null;
  pos: Record<string, number>;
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
  compare: { size: 40, tracking: 0, leading: 1.2 },
};
const preset = (m: PreviewMode) => ({ ...PRESENTATION[m] });

/** Largeur (classe OS/2 1 à 9) en pourcentage CSS. */
const WIDTH_PCT = [50, 62.5, 75, 87.5, 100, 112.5, 125, 150, 200];
const round = (v: number, d = 2) => Math.round(v * 10 ** d) / 10 ** d;
const emptySlot = (): Slot => ({ fontId: null, pos: {} });

class Workspace {
  mode = $state<PreviewMode>('specimen');
  /** Fond des modes Spécimen, Cascade et Paragraphe ; le mode Comparer a le sien (compare.bg). */
  bg = $state<PreviewBg>('theme');
  /** Textes personnalisés ; vides, l'aperçu prend le texte par défaut de la langue. */
  text = $state('');
  paragraph = $state('');
  presentation = $state<Record<PreviewMode, Presentation>>({
    specimen: preset('specimen'),
    cascade: preset('cascade'),
    paragraph: preset('paragraph'),
    compare: preset('compare'),
  });
  /** Position des axes par police, pour les modes Spécimen, Cascade et Paragraphe. */
  positions = $state<Record<string, Record<string, number>>>({});
  /** Mode Comparer : deux colonnes indépendantes, la colonne active (CSS, export, axes) et ses réglages communs. */
  compare = $state<{ a: Slot; b: Slot; active: Column; bg: PreviewBg; text: string }>({ a: emptySlot(), b: emptySlot(), active: 'a', bg: 'theme', text: '' });
  /** Panneau des réglages déplié dans la disposition étroite (à 900 × 640) ; toujours visible au-delà. */
  panelOpen = $state(true);
  /** Familles chargées pour l'aperçu, avec les plages réelles de la police (pas de graisse ni d'italique simulés). */
  faces = $state<Record<string, string | null>>({});
  /** Polices d'aperçu ajoutées au document, à retirer quand leur police quitte la session. */
  #loaded = new Map<string, FontFace>();

  get current() {
    return this.presentation[this.mode];
  }

  /** Réinitialise la mise en forme du mode affiché et la position des axes de la police en cours ; les autres modes
   *  gardent leurs réglages. En Comparer : réglages communs et axes de la colonne active ; les polices restent. */
  reset(fontId?: string) {
    if (this.mode === 'compare') {
      this.presentation.compare = preset('compare');
      this.compare.bg = 'theme';
      this.compare[this.compare.active].pos = {};
      return;
    }
    for (const m of ['specimen', 'cascade', 'paragraph'] as const) this.presentation[m] = preset(m);
    this.bg = 'theme';
    if (fontId) delete this.positions[fontId];
  }

  /** Colonnes du mode Comparer : A reprend la police en cours (et sa position), B une autre police s'il y en a une,
   *  sinon la même police à une autre instance nommée. Une colonne dont la police a quitté la session est reprise. */
  initCompare(fonts: FontItem[], current: FontItem) {
    const has = (id: string | null) => !!id && fonts.some((f) => f.id === id);
    if (!has(this.compare.a.fontId)) this.compare.a = { fontId: current.id, pos: { ...(this.positions[current.id] ?? {}) } };
    if (has(this.compare.b.fontId)) return;
    const aId = this.compare.a.fontId;
    const other = fonts.find((f) => f.id !== aId);
    if (other) {
      this.compare.b = { fontId: other.id, pos: {} };
      return;
    }
    const a = fonts.find((f) => f.id === aId);
    const insts = a?.info?.instances ?? [];
    const aw = this.compare.a.pos.wght ?? a?.info?.axes.find((x) => x.tag === 'wght')?.default ?? 400;
    const far = [...insts].sort((x, y) => Math.abs((y.coords.wght ?? 0) - aw) - Math.abs((x.coords.wght ?? 0) - aw))[0];
    this.compare.b = { fontId: aId, pos: far ? { ...far.coords } : {} };
  }

  /** Nouvelle police pour une colonne : position par défaut, colonne rendue active (la même police garde sa position). */
  setSlotFont(col: Column, fontId: string) {
    if (this.compare[col].fontId !== fontId) this.compare[col] = { fontId, pos: {} };
    this.compare.active = col;
  }

  /** Permute A et B avec leurs réglages (police et position) ; la colonne active suit sa police. */
  swap() {
    const { a, b } = this.compare;
    this.compare.a = b;
    this.compare.b = a;
    this.compare.active = this.compare.active === 'a' ? 'b' : 'a';
  }

  /** Police chargée une seconde fois pour l'aperçu, déclarée avec ses plages réelles (graisse, chasse, inclinaison) :
   *  font-weight, font-stretch et font-style pilotent alors les vrais axes, ou désignent le style réel d'une
   *  police statique, sans synthèse du navigateur. Une même police sert aux deux colonnes du mode Comparer. */
  async ensureFace(item: FontItem) {
    if (!item.info || item.id in this.faces) return;
    this.faces[item.id] = null;
    const family = 'ftn-ws-' + item.id;
    try {
      const face = new FontFace(family, item.bytes.slice().buffer as ArrayBuffer, descriptors(item.info));
      await face.load();
      if (!(item.id in this.faces)) return; // police retirée pendant le chargement
      document.fonts.add(face);
      this.#loaded.set(item.id, face);
      this.faces[item.id] = family;
    } catch {
      if (item.id in this.faces) this.faces[item.id] = item.previewFamily ?? '';
    }
  }

  /** Libère les ressources d'aperçu des polices qui ont quitté la session : police d'aperçu, position des axes,
   *  colonnes du mode Comparer (reprises à l'affichage suivant). */
  release(liveIds: Set<string>) {
    for (const id of new Set([...Object.keys(this.faces), ...Object.keys(this.positions)])) {
      if (liveIds.has(id)) continue;
      const face = this.#loaded.get(id);
      if (face) document.fonts.delete(face);
      this.#loaded.delete(id);
      delete this.faces[id];
      delete this.positions[id];
    }
    for (const col of ['a', 'b'] as const) {
      const id = this.compare[col].fontId;
      if (id && !liveIds.has(id)) this.compare[col] = emptySlot();
    }
  }
}

export const workspace = new Workspace();

// Suit la session pendant toute la vie de l'application : une police retirée de la liste libère son aperçu, même
// quand l'Aperçu avancé n'est pas affiché.
$effect.root(() => {
  $effect(() => {
    const live = new Set(session.items.map((i) => i.id));
    untrack(() => workspace.release(live));
  });
});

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
