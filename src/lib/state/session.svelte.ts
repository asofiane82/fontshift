// Session de conversion : file des polices, options, exécution et résultats.
// L'état vit ici, hors des composants : changer de langue ou d'écran n'interrompt rien.
import { engine } from '../engine/client.svelte';
import { updates } from './updates.svelte';
import type { ConvertOptions, ConvertResult, FaceInfo, Format, MergeResult, NamedInstance, OutputFile } from '../engine/types';
import { defaultOutputDir, homeDir, prepareOutputDir, readPath, writeOutput, type PickedFile } from '../platform';
import { buildCss, DEFAULT_URL_PREFIX, normalizeUrlPrefix } from '../css';

export type Subset = 'full' | 'latin' | 'latinExt' | 'custom';
/** Stratégie d'affichage pendant le chargement, écrite dans chaque règle @font-face du CSS généré. */
export type FontDisplay = 'swap' | 'auto' | 'block' | 'fallback' | 'optional';
export const FONT_DISPLAYS: readonly FontDisplay[] = ['swap', 'auto', 'block', 'fallback', 'optional'];
/** Valeurs par défaut des options de conversion (celles que rétablit « Réinitialiser les options » ; la destination n'en fait pas partie). */
export const DEFAULT_OPTIONS = {
  formats: { woff2: true, woff: true, ttf: false, otf: false, eot: false } as Record<Format, boolean>,
  styles: ['variable'] as StyleKey[],
  subset: 'full' as Subset,
  customText: '',
  css: true,
  fontDisplay: 'swap' as FontDisplay,
  urlPrefix: DEFAULT_URL_PREFIX,
};
/** Paramètres d'une conversion, figés au lancement : objet simple (aucun proxy Svelte), sérialisable. */
export interface RunSettings {
  formats: Format[];
  styles: StyleKey[];
  subset: Subset;
  customText: string;
  css: boolean;
  fontDisplay: FontDisplay;
  urlPrefix: string;
  dest: string;
}
export type ExportSpec = { kind: 'auto' } | { kind: 'keep' } | { kind: 'all' } | { kind: 'instance'; instance: NamedInstance };

export interface RunState {
  state: 'waiting' | 'running' | 'done' | 'failed';
  progress: number;
  error?: string;
  outputs?: SavedOutput[];
  /** Gain de poids d'un fichier complet ; absent quand seuls des styles ont été extraits. */
  gain?: number;
  files?: number;
  /** Police fusionnée avec d'autres graisses en une police variable. */
  merged?: boolean;
}

export interface FontItem {
  id: string;
  fileName: string;
  path?: string;
  source: 'local' | 'google';
  bytes: Uint8Array;
  size: number;
  status: 'analysing' | 'ready' | 'error';
  error?: string;
  info?: FaceInfo;
  previewFamily?: string;
  exportSpec: ExportSpec;
  run?: RunState;
}

export interface SavedOutput extends Omit<OutputFile, 'data'> {
  path: string;
  /** Fichier variable dont la police d'origine a un axe ital (0 à 1) : règles @font-face droite et italique. */
  italAxis?: boolean;
  sourceId: string;
  sourceName: string;
  sourceSize: number;
  previewFamily?: string;
}

export interface ResultSource {
  id: string;
  name: string;
  family: string;
  size: number;
  previewFamily?: string;
  variable: boolean;
  /** Fusion : noms des fichiers réunis en une police variable. */
  mergedFrom?: string[];
}

export interface RunResults {
  outputs: SavedOutput[];
  sources: ResultSource[];
  warnings: { code: string; file: string }[];
  failures: { name: string; error: string }[];
  dest: string;
  cssPath?: string;
  css?: string;
  /** font-display et chemin des polices écrits dans le CSS de cette conversion. */
  fontDisplay: FontDisplay;
  urlPrefix: string;
  finishedAt: number;
}

const OPTIONS_KEY = 'fontaine.options';
const ERROR_KEYS: Record<string, string> = {
  mergeFailed: 'conv.errorMerge',
  type1: 'conv.errorType1',
  unknownFormat: 'conv.errorUnknown',
  corrupt: 'conv.errorCorrupt',
  eotCompressed: 'conv.errorEotCompressed',
  convertFailed: 'conv.errorConvert',
  noFormat: 'conv.errorConvert',
};

let counter = 0;
const uid = () => `f${Date.now().toString(36)}${(++counter).toString(36)}`;

/** Graisses standard proposées pour les polices variables (noms repris dans les fichiers). */
export const WEIGHTS: { value: number; name: string }[] = [
  { value: 100, name: 'Thin' },
  { value: 200, name: 'ExtraLight' },
  { value: 300, name: 'Light' },
  { value: 400, name: 'Regular' },
  { value: 500, name: 'Medium' },
  { value: 600, name: 'SemiBold' },
  { value: 700, name: 'Bold' },
  { value: 800, name: 'ExtraBold' },
  { value: 900, name: 'Black' },
];

/** Style à générer : « variable » (le fichier variable complet) ou une graisse, droite ou italique (« 700i »). */
export type StyleKey = string;
export const styleKey = (weight: number, italic: boolean): StyleKey => `${weight}${italic ? 'i' : ''}`;
export function styleName(weight: number, italic: boolean) {
  const name = WEIGHTS.find((w) => w.value === weight)?.name ?? String(weight);
  return italic ? (weight === 400 ? 'Italic' : `${name} Italic`) : name;
}

/** Ce qu'une police variable sait produire : plage de graisse, versions droite et italique. */
function capability(info: FaceInfo) {
  const axis = (tag: string) => info.axes.find((a) => a.tag === tag);
  const wght = axis('wght'), ital = axis('ital'), slnt = axis('slnt');
  const slanted = !!ital || !!slnt;
  return {
    min: wght ? wght.min : 400,
    max: wght ? wght.max : 400,
    upright: !info.italic || slanted,
    italic: info.italic || slanted,
    coords(weight: number, italic: boolean): Record<string, number> {
      const c: Record<string, number> = {};
      if (wght) c.wght = weight;
      if (ital) c.ital = italic ? ital.max : ital.min;
      else if (slnt) c.slnt = italic ? slnt.min : Math.min(Math.max(0, slnt.min), slnt.max);
      return c;
    },
  };
}

/** Nom du sous-dossier d'une conversion : les familles, dans l'ordre de la liste (3 au plus, puis « + N »). */
function folderName(items: FontItem[]) {
  const families = [...new Set(items.map((i) => (i.info?.family || i.fileName.replace(/\.[^.]+$/, '')).trim()))].filter(Boolean);
  if (!families.length) return 'Fontshift';
  const shown = families.slice(0, 3).join(' + ');
  return families.length > 3 ? `${shown} + ${families.length - 3}` : shown;
}

/** Un fichier produit est-il la même police que sa source (donc comparable en poids) ?
 *  Non pour un style extrait d'une police variable : il ne contient qu'une partie de la police. */
export function isComparable(o: SavedOutput, s: ResultSource) {
  return s.mergedFrom ? o.variable : o.variable === s.variable;
}

/** Bilan d'une conversion : nombre et poids réels des fichiers, gain quand il a un sens pour toute la conversion. */
export function resultSummary(r: RunResults) {
  const total = r.outputs.reduce((a, o) => a + o.size, 0);
  let from = 0, to = 0, comparable = r.sources.length > 0;
  for (const s of r.sources) {
    const outs = r.outputs.filter((o) => o.sourceId === s.id && isComparable(o, s));
    if (!outs.length) comparable = false;
    else {
      from += s.size;
      to += Math.min(...outs.map((o) => o.size));
    }
  }
  return { files: r.outputs.length, total, gain: comparable && from ? to / from - 1 : null };
}

/** Graisses statiques d'une même famille qui peuvent devenir une police variable. */
export interface MergeGroup {
  key: string;
  family: string;
  italic: boolean;
  ids: string[];
  status: 'checking' | 'ok' | 'refused';
  check?: MergeResult;
  enabled: boolean;
  seq?: number;
}

const STYLE_WORD = /[\s-]+(thin|hairline|(extra|ultra)[\s-]?light|light|book|regular|normal|roman|medium|(semi|demi)[\s-]?bold|(extra|ultra)[\s-]?bold|bold|black|heavy|italic|oblique|((semi|extra|ultra)[\s-]?)?condensed|narrow|((semi|extra|ultra)[\s-]?)?expanded|extended|wide)$/i;

/** Nom de famille sans le style (« Inter Light » → « Inter ») pour regrouper les graisses. */
export function baseFamily(name: string) {
  let n = name.trim(), prev = '';
  while (n && n !== prev) {
    prev = n;
    n = n.replace(STYLE_WORD, '').trim();
  }
  return n || name.trim();
}

function loadOptions() {
  try {
    return JSON.parse(localStorage.getItem(OPTIONS_KEY) || '{}');
  } catch {
    return {};
  }
}

class Session {
  items = $state<FontItem[]>([]);
  selectedId = $state<string | null>(null);

  formats = $state<Record<Format, boolean>>({ ...DEFAULT_OPTIONS.formats });
  styles = $state<StyleKey[]>([...DEFAULT_OPTIONS.styles]);
  subset = $state<Subset>(DEFAULT_OPTIONS.subset);
  customText = $state(DEFAULT_OPTIONS.customText);
  css = $state(DEFAULT_OPTIONS.css);
  fontDisplay = $state<FontDisplay>(DEFAULT_OPTIONS.fontDisplay);
  urlPrefix = $state(DEFAULT_OPTIONS.urlPrefix);
  dest = $state('');
  home = $state('');

  merges = $state<MergeGroup[]>([]);
  private mergeSeq = 0;

  phase = $state<'idle' | 'running' | 'done'>('idle');
  progress = $state({ done: 0, total: 0 });
  results = $state<RunResults | null>(null);
  unseen = $state(false);
  toast = $state<{ kind: 'done' | 'error' | 'cancelled' | 'added' | 'updating'; count: number; failed?: number } | null>(null);

  private cancelled = false;
  /** Polices d'aperçu (« ftn-<id> ») ajoutées à document.fonts, libérées quand plus rien ne les affiche. */
  private previews = new Map<string, FontFace>();
  /** Réservation demandée au côté natif : un second lancement attend la réponse au lieu d'en demander une autre. */
  private reserving = false;
  private ticker: ReturnType<typeof setInterval> | null = null;

  constructor() {
    const o = loadOptions();
    if (o.formats) this.formats = { ...this.formats, ...o.formats };
    if (Array.isArray(o.styles) && o.styles.length) this.styles = o.styles;
    if (o.subset) this.subset = o.subset;
    if (typeof o.customText === 'string') this.customText = o.customText;
    if (typeof o.css === 'boolean') this.css = o.css;
    if (FONT_DISPLAYS.includes(o.fontDisplay)) this.fontDisplay = o.fontDisplay; // réglages antérieurs : swap
    if (typeof o.urlPrefix === 'string') {
      const p = normalizeUrlPrefix(o.urlPrefix); // réglages antérieurs ou valeur refusée : ./
      if ('value' in p) this.urlPrefix = p.value;
    }
    if (o.dest) this.dest = o.dest;
    void homeDir().then((h) => (this.home = h));
    if (!this.dest) void defaultOutputDir().then((d) => (this.dest = d));
  }

  saveOptions() {
    const { formats, styles, subset, customText, css, fontDisplay, urlPrefix, dest } = this;
    try {
      localStorage.setItem(OPTIONS_KEY, JSON.stringify({ formats, styles, subset, customText, css, fontDisplay, urlPrefix, dest }));
    } catch {
      /* options gardées pour la session */
    }
  }

  /** Options de conversion aux valeurs par défaut (la destination n'est pas une option réinitialisable). */
  get optionsAreDefault() {
    const d = DEFAULT_OPTIONS;
    return (
      (Object.keys(d.formats) as Format[]).every((f) => !!this.formats[f] === d.formats[f]) &&
      this.styles.length === d.styles.length && this.styles.every((k) => d.styles.includes(k)) &&
      this.subset === d.subset && this.customText === d.customText && this.css === d.css &&
      this.fontDisplay === d.fontDisplay && this.urlPrefix === d.urlPrefix
    );
  }

  /** Rétablit les options de conversion par défaut ; polices, positions, destination, résultats, thème et langue restent. */
  resetOptions() {
    if (this.phase === 'running') return;
    const d = DEFAULT_OPTIONS;
    this.formats = { ...d.formats };
    this.styles = [...d.styles];
    this.subset = d.subset;
    this.customText = d.customText;
    this.css = d.css;
    this.fontDisplay = d.fontDisplay;
    this.urlPrefix = d.urlPrefix;
    this.saveOptions();
  }

  get selected() {
    return this.items.find((i) => i.id === this.selectedId) ?? this.items.find((i) => i.status === 'ready') ?? null;
  }
  get ready() {
    return this.items.filter((i) => i.status === 'ready');
  }
  get totalSize() {
    return this.ready.reduce((a, i) => a + i.size, 0);
  }
  get chosenFormats(): Format[] {
    return (['woff2', 'woff', 'ttf', 'otf', 'eot'] as Format[]).filter((f) => this.formats[f]);
  }
  get displayDest() {
    return this.home && this.dest.startsWith(this.home) ? '~' + this.dest.slice(this.home.length) : this.dest;
  }

  /** Sous-dossier où ira la prochaine conversion (« Montserrat », « Montserrat (2) »…), affiché dans Destination. */
  nextFolder = $state('');
  get folderLabel() {
    return this.ready.length ? folderName(this.ready) : '';
  }
  async refreshNextFolder() {
    const name = this.folderLabel, base = this.dest;
    // Conversion terminée : on montre le dossier où les fichiers viennent d'être enregistrés.
    if (this.phase === 'done' && this.results?.dest && this.results.dest !== base) {
      this.nextFolder = this.results.dest.split(/[\\/]/).pop() || name;
      return;
    }
    if (!name || !base) {
      this.nextFolder = '';
      return;
    }
    try {
      const dir = await prepareOutputDir(base, name);
      this.nextFolder = dir === base ? name : dir.split(/[\\/]/).pop() || name;
    } catch {
      this.nextFolder = name;
    }
  }

  /** Ajoute ou retire un style ; au moins un reste choisi. */
  toggleStyle(k: StyleKey) {
    if (this.phase === 'running') return;
    const next = this.styles.includes(k) ? this.styles.filter((x) => x !== k) : [...this.styles, k];
    if (!next.length) return;
    this.styles = next;
    this.saveOptions();
  }

  /** Polices variables de la liste concernées par le choix des styles. */
  get variableItems() {
    return this.ready.filter((i) => i.info?.variable && i.exportSpec.kind === 'auto');
  }

  /** Styles que les polices variables de la liste savent produire, par graisse. */
  get styleChoices(): { weight: number; name: string; upright: boolean; italic: boolean }[] {
    const caps = this.variableItems.map((i) => capability(i.info!));
    return WEIGHTS.map((w) => {
      const fits = caps.filter((c) => w.value >= c.min && w.value <= c.max);
      return { weight: w.value, name: w.name, upright: fits.some((c) => c.upright), italic: fits.some((c) => c.italic) };
    }).filter((w) => w.upright || w.italic);
  }

  toggleFormat(f: Format) {
    if (this.phase === 'running') return;
    const next = { ...this.formats, [f]: !this.formats[f] };
    if (!Object.values(next).some(Boolean)) return;
    this.formats = next;
    this.saveOptions();
  }

  async addPaths(paths: string[]) {
    const files: PickedFile[] = [];
    for (const p of paths) {
      try {
        files.push(await readPath(p));
      } catch {
        const id = uid();
        this.items.push({ id, fileName: p.split(/[\\/]/).pop() || p, path: p, source: 'local', bytes: new Uint8Array(), size: 0, status: 'error', error: 'conv.errorRead', exportSpec: { kind: 'auto' } });
      }
    }
    return this.addFiles(files);
  }

  /** Ajoute des fichiers ; une collection TTC donne une entrée par police. */
  async addFiles(files: PickedFile[], source: 'local' | 'google' = 'local') {
    if (this.phase === 'done') this.phase = 'idle';
    const added: string[] = [];
    for (const file of files) {
      const id = uid();
      this.items.push({ id, fileName: file.name, path: file.path, source, bytes: file.bytes, size: file.bytes.length, status: 'analysing', exportSpec: { kind: 'auto' } });
      added.push(id);
      void this.analyse(id);
    }
    if (!this.selectedId && added.length) this.selectedId = added[0];
    return added;
  }

  private patch(id: string, fn: (item: FontItem) => void) {
    const item = this.items.find((i) => i.id === id);
    if (item) fn(item);
  }

  private async analyse(id: string) {
    const item = this.items.find((i) => i.id === id);
    if (!item) return;
    try {
      const res = await engine.open(item.bytes, item.fileName);
      if (res.error || !res.faces?.length) {
        this.patch(id, (i) => {
          i.status = 'error';
          i.error = ERROR_KEYS[res.error ?? 'corrupt'] ?? 'conv.errorCorrupt';
        });
        return;
      }
      const [first, ...rest] = res.faces;
      await this.setFace(id, first);
      // Collection : les polices suivantes deviennent des entrées distinctes.
      const index = this.items.findIndex((i) => i.id === id);
      rest.forEach((face, n) => {
        const extra: FontItem = {
          id: uid(),
          fileName: `${item.fileName} · ${face.fullName || face.family}`,
          path: item.path,
          source: item.source,
          bytes: face.extracted ?? item.bytes,
          size: face.extracted?.length ?? item.size,
          status: 'analysing',
          exportSpec: { kind: 'auto' },
        };
        this.items.splice(index + 1 + n, 0, extra);
        void this.setFace(extra.id, face);
      });
    } catch (err) {
      if ((err as Error).message === 'cancelled') return void this.analyse(id);
      this.patch(id, (i) => {
        i.status = 'error';
        i.error = engine.state === 'error' ? 'conv.errorEngine' : 'conv.errorCorrupt';
      });
      this.refreshMerges();
    }
  }

  private async setFace(id: string, face: FaceInfo) {
    const extracted = face.extracted;
    delete face.extracted;
    let previewFamily: string | undefined;
    const item = this.items.find((i) => i.id === id);
    if (!item) return;
    const bytes = extracted ?? item.bytes;
    try {
      const name = 'ftn-' + id;
      const ff = new FontFace(name, bytes.slice().buffer as ArrayBuffer);
      await ff.load();
      document.fonts.add(ff);
      this.previews.set(name, ff);
      previewFamily = name;
    } catch {
      previewFamily = undefined;
    }
    this.patch(id, (i) => {
      i.info = face;
      i.bytes = bytes;
      i.status = 'ready';
      i.previewFamily = previewFamily;
      if (extracted && i.fileName.endsWith('.eot')) i.size = item.size;
    });
    this.refreshMerges();
  }

  remove(id: string) {
    this.items = this.items.filter((i) => i.id !== id);
    if (this.selectedId === id) this.selectedId = this.items[0]?.id ?? null;
    this.refreshMerges();
    this.releasePreviews();
  }

  clear() {
    if (this.phase === 'running') this.cancel();
    this.items = [];
    this.selectedId = null;
    this.phase = 'idle';
    this.merges = [];
    this.releasePreviews();
  }

  /** Libère les polices d'aperçu que plus rien n'affiche : ni une police de la liste (copies « Cette position »
   *  comprises, qui partagent celle de leur police), ni les résultats de la dernière conversion. */
  private releasePreviews() {
    const used = new Set<string | undefined>(this.items.map((i) => i.previewFamily));
    for (const s of this.results?.sources ?? []) used.add(s.previewFamily);
    for (const o of this.results?.outputs ?? []) used.add(o.previewFamily);
    for (const [family, face] of this.previews) {
      if (used.has(family)) continue;
      document.fonts.delete(face);
      this.previews.delete(family);
    }
  }

  /** Regroupe les polices statiques d'une même famille (au moins deux graisses ou chasses) et vérifie leur fusion. */
  refreshMerges() {
    if (this.items.some((i) => i.status === 'analysing')) return; // on attend la fin de l'analyse
    const groups = new Map<string, FontItem[]>();
    for (const item of this.ready) {
      const info = item.info!;
      if (info.variable || item.exportSpec.kind !== 'auto') continue;
      const key = `${baseFamily(info.family || item.fileName).toLowerCase()}|${info.italic ? 'i' : ''}`;
      groups.set(key, [...(groups.get(key) ?? []), item]);
    }
    const next: MergeGroup[] = [];
    for (const [key, members] of groups) {
      if (new Set(members.map((m) => `${m.info!.weight}/${m.info!.widthClass}`)).size < 2) continue;
      members.sort((a, b) => a.info!.widthClass - b.info!.widthClass || a.info!.weight - b.info!.weight);
      const ids = members.map((m) => m.id);
      const prev = this.merges.find((g) => g.key === key);
      if (prev && prev.ids.join() === ids.join()) {
        next.push(prev);
        continue;
      }
      const group: MergeGroup = { key, family: baseFamily(members[0].info!.family || members[0].fileName), italic: !!members[0].info!.italic, ids, status: 'checking', enabled: prev?.enabled ?? false };
      next.push(group);
      void this.checkMerge(group, members);
    }
    this.merges = next;
  }

  private async checkMerge(group: MergeGroup, members: FontItem[]) {
    const seq = (group.seq = ++this.mergeSeq);
    let res: MergeResult;
    try {
      res = await engine.merge(members.map((m) => ({ bytes: m.bytes, name: m.fileName })), { family: group.family, build: false });
    } catch (err) {
      if ((err as Error).message === 'cancelled') return void this.checkMerge(group, members);
      res = { error: 'mergeFailed' };
    }
    const live = this.merges.find((g) => g.seq === seq);
    if (!live) return; // la liste a changé entre-temps
    live.check = res;
    live.status = res.ok ? 'ok' : 'refused';
    if (!res.ok) live.enabled = false;
  }

  setMerge(key: string, enabled: boolean) {
    const g = this.merges.find((x) => x.key === key);
    if (g && g.status === 'ok') g.enabled = enabled;
    if (this.phase === 'done') this.phase = 'idle';
  }

  /** Groupe de fusion actif auquel appartient une police (fusion demandée et possible). */
  mergeOf(id: string) {
    return this.merges.find((g) => g.enabled && g.status === 'ok' && g.ids.includes(id)) ?? null;
  }

  newSession() {
    this.clear();
    this.toast = null;
  }

  /** Ajout depuis l'écran Polices variables : même police, export choisi. */
  addDerived(sourceId: string, spec: ExportSpec) {
    const src = this.items.find((i) => i.id === sourceId);
    if (!src?.info) return;
    if (src.exportSpec.kind === 'auto' && !src.run) {
      src.exportSpec = spec;
      this.selectedId = src.id;
      return;
    }
    const copy: FontItem = { ...src, id: uid(), exportSpec: spec, run: undefined, info: src.info };
    this.items.splice(this.items.indexOf(src) + 1, 0, copy);
    this.selectedId = copy.id;
    if (this.phase === 'done') this.phase = 'idle';
  }

  /** Une ou deux conversions par police : le fichier variable et/ou les styles statiques choisis. */
  /** Travaux du moteur pour une police, à partir des paramètres figés au lancement (objets simples, sans proxy). */
  private jobsFor(item: FontItem, settings: RunSettings): ConvertOptions[] {
    // Copie simple de la spécification (position : axes et valeurs exactes) : l'objet rangé dans la session est observé
    // par Svelte (proxy) et le navigateur refuse de le transmettre au moteur (DataCloneError à postMessage).
    const spec = $state.snapshot(item.exportSpec) as ExportSpec;
    const base: ConvertOptions = {
      formats: [...settings.formats],
      variable: 'keep',
      subset: settings.subset,
      customText: settings.customText,
      stem: item.fileName.replace(/\.[^.]+$/, '').replace(/ · .*$/, ''),
    };
    if (spec.kind === 'all') return [{ ...base, variable: 'static' }];
    if (spec.kind === 'instance') return [{ ...base, instances: [spec.instance] }];
    if (spec.kind !== 'auto' || !item.info?.variable) return [base];

    const cap = capability(item.info);
    const instances = WEIGHTS.flatMap((w) =>
      [false, true]
        .filter((it) => settings.styles.includes(styleKey(w.value, it)))
        .filter((it) => w.value >= cap.min && w.value <= cap.max && (it ? cap.italic : cap.upright))
        .map((it) => ({ name: styleName(w.value, it), coords: cap.coords(w.value, it) })),
    );
    const jobs: ConvertOptions[] = [];
    if (settings.styles.includes('variable')) jobs.push(base);
    if (instances.length) jobs.push({ ...base, variable: 'static', instances });
    return jobs.length ? jobs : [base]; // aucun style choisi n'existe dans cette police : fichier variable
  }

  async start() {
    if (this.phase === 'running' || this.reserving || !this.ready.length) return;
    // Réservation auprès du côté natif, sous le même verrou que l'installation et le redémarrage d'une mise à jour :
    // refusée pendant une installation ou après l'engagement du redémarrage ; accordée, elle les bloque jusqu'à la fin.
    this.reserving = true;
    let reservation;
    try {
      reservation = await updates.beginConversion();
    } finally {
      this.reserving = false;
    }
    if (reservation.refused) {
      this.toast = { kind: 'updating', count: 0 };
      return;
    }
    // Polices retirées pendant la réservation (quelques millisecondes) : rien à convertir, réservation rendue.
    const queue = this.ready;
    if (!queue.length) return void updates.endConversion(reservation.token);
    this.saveOptions();
    // Instantané de tous les paramètres au lancement : chaque police de la conversion utilise ces valeurs, même si
    // l'écran change ensuite (contrôles désactivés pendant la conversion). Objets simples, transmissibles au moteur.
    const settings: RunSettings = {
      formats: [...this.chosenFormats],
      styles: [...this.styles],
      subset: this.subset,
      customText: this.customText,
      css: this.css,
      fontDisplay: this.fontDisplay,
      urlPrefix: this.urlPrefix,
      dest: this.dest,
    };
    this.cancelled = false;
    this.phase = 'running';
    this.toast = null;
    try {
      await this.run(queue, settings);
    } finally {
      // Réussite, erreur ou interruption : jamais de conversion « en cours » orpheline (contrôles réactivés).
      this.stopAnimation();
      if (this.phase === 'running') {
        for (const i of this.items) if (i.run && i.run.state !== 'done' && i.run.state !== 'failed') i.run = undefined;
        this.phase = 'idle';
        this.toast = { kind: 'error', count: 0, failed: 1 };
      }
      // Conversion terminée, en erreur ou interrompue : installation et redémarrage de nouveau possibles.
      void updates.endConversion(reservation.token);
    }
  }

  private async run(queue: FontItem[], settings: RunSettings) {
    // Unités de travail, figées au lancement : une police seule, ou les graisses d'une famille fusionnées en police
    // variable ; travaux du moteur calculés ici (positions et instances comprises), pas pendant la conversion.
    const plan: { ids: string[]; family: string | null; key: string | null; jobs: ConvertOptions[]; ital: boolean }[] = [];
    const taken = new Set<string>();
    for (const item of queue) {
      if (taken.has(item.id)) continue;
      const group = this.mergeOf(item.id);
      const unit = group ? queue.filter((i) => group.ids.includes(i.id)) : [item];
      unit.forEach((i) => taken.add(i.id));
      const merged = !!group && unit.length > 1;
      plan.push({
        ids: unit.map((i) => i.id),
        family: merged ? group.family : null,
        key: merged ? group.key : null,
        jobs: merged
          ? [{ formats: [...settings.formats], variable: 'keep', subset: settings.subset, customText: settings.customText }]
          : this.jobsFor(item, settings),
        // Axe ital (0 à 1) dans la police d'origine : deux règles @font-face (droite et italique) pour le fichier variable.
        ital: !merged && !!item.info?.axes?.some((a) => a.tag === 'ital' && a.min <= 0 && a.max >= 1),
      });
    }
    this.progress = { done: 0, total: plan.length };
    for (const item of queue) item.run = { state: 'waiting', progress: 0 };
    // Chaque conversion range ses fichiers dans un sous-dossier au nom des polices (« Montserrat », « Roboto + Bitter »…).
    let dest = settings.dest;
    try {
      dest = await prepareOutputDir(settings.dest, folderName(queue));
    } catch {
      /* dossier de destination tel quel */
    }
    const results: RunResults = { outputs: [], sources: [], warnings: [], failures: [], dest, fontDisplay: settings.fontDisplay, urlPrefix: settings.urlPrefix, finishedAt: 0 };

    for (const step of plan) {
      if (this.cancelled) break;
      const lives = step.ids.map((id) => this.items.find((i) => i.id === id)).filter((i): i is FontItem => !!i);
      if (!lives.length) continue;
      const lead = lives[0];
      const merged = step.key !== null && lives.length > 1;
      for (const l of lives) l.run = { state: 'running', progress: 0 };
      this.animate(lives, settings.formats.length);
      try {
        const outputs: NonNullable<ConvertResult['outputs']> = [];
        const warnings: NonNullable<ConvertResult['warnings']> = [];
        let bytes = lead.bytes, name = lead.fileName, jobs = step.jobs;
        let source: ResultSource = { id: lead.id, name: lead.fileName, family: lead.info?.family ?? lead.fileName, size: lead.size, previewFamily: lead.previewFamily, variable: !!lead.info?.variable };
        if (merged) {
          const family = step.family ?? '';
          const res = await engine.merge(lives.map((l) => ({ bytes: l.bytes, name: l.fileName })), { family, build: true });
          if (this.cancelled) break;
          if (!res.ok || !res.font || !res.stem) throw new Error('conv.errorMerge');
          warnings.push(...(res.warnings ?? []));
          bytes = res.font;
          name = res.stem + '.ttf';
          jobs = step.jobs.map((j) => ({ ...j, stem: res.stem }));
          const regular = lives.find((l) => l.info?.weight === 400) ?? lead;
          source = { id: step.key!, name: lives.map((l) => l.fileName).join(', '), family, size: lives.reduce((a, l) => a + l.size, 0), previewFamily: regular.previewFamily, variable: true, mergedFrom: lives.map((l) => l.fileName) };
        }
        for (const job of jobs) {
          const res = await engine.convert(bytes, name, job);
          if (this.cancelled) break;
          if (res.error || !res.outputs) throw new Error(ERROR_KEYS[res.error ?? 'convertFailed'] ?? 'conv.errorConvert');
          outputs.push(...res.outputs);
          warnings.push(...(res.warnings ?? []));
        }
        if (this.cancelled) break;
        const saved: SavedOutput[] = [];
        for (const out of outputs) {
          // Annulation (bouton Annuler, fermeture confirmée de la fenêtre) : fichiers écrits conservés, aucun autre.
          if (this.cancelled) throw new Error('cancelled');
          let path: string;
          try {
            path = await writeOutput(dest, out.name, out.data);
          } catch {
            throw new Error('conv.errorWrite');
          }
          const { data: _data, ...meta } = out;
          saved.push({ ...meta, name: path.split(/[\\/]/).pop() || out.name, path, sourceId: source.id, sourceName: source.name, sourceSize: source.size, previewFamily: source.previewFamily, italAxis: step.ital && out.variable });
        }
        results.outputs.push(...saved);
        results.warnings.push(...warnings);
        results.sources.push(source);
        const whole = saved.filter((o) => isComparable(o, source));
        const primary = whole.find((o) => o.format === 'woff2') ?? whole[0];
        for (const l of lives) l.run = { state: 'done', progress: 1, outputs: saved, gain: primary ? primary.size / source.size - 1 : undefined, files: saved.length, merged };
      } catch (err) {
        if (this.cancelled || (err as Error).message === 'cancelled') break;
        const key = (err as Error).message.startsWith('conv.') ? (err as Error).message : 'conv.errorConvert';
        for (const l of lives) l.run = { state: 'failed', progress: 0, error: key };
        results.failures.push({ name: lives.map((l) => l.fileName).join(', '), error: key });
      } finally {
        this.stopAnimation();
      }
      this.progress = { done: this.progress.done + 1, total: plan.length };
    }

    if (this.cancelled) {
      for (const i of this.items) if (i.run && i.run.state !== 'done' && i.run.state !== 'failed') i.run = undefined;
      this.phase = 'idle';
      this.toast = { kind: 'cancelled', count: 0 };
      return;
    }

    if (results.outputs.length) {
      const css = buildCss(results.outputs, settings.fontDisplay, settings.urlPrefix);
      results.css = css;
      if (settings.css) {
        try {
          results.cssPath = await writeOutput(dest, 'fontshift-fonts.css', new TextEncoder().encode(css));
        } catch {
          results.failures.push({ name: 'fontshift-fonts.css', error: 'conv.errorWrite' });
        }
      }
    }
    results.finishedAt = Date.now();
    this.results = results;
    this.releasePreviews(); // résultats précédents remplacés
    this.unseen = true;
    this.phase = 'done';
    this.toast = { kind: results.failures.length ? 'error' : 'done', count: results.sources.length, failed: results.failures.length };
  }

  /** Progression estimée pendant qu'une police (ou un groupe fusionné) est traitée par le moteur. */
  private animate(items: FontItem[], formats: number) {
    const t0 = Date.now();
    const size = items.reduce((a, i) => a + i.size, 0);
    const expected = 900 * items.length + (size / 1000) * 6 * Math.max(1, formats);
    const ids = items.map((i) => i.id);
    this.ticker = setInterval(() => {
      const x = (Date.now() - t0) / expected;
      for (const live of this.items) {
        if (!ids.includes(live.id) || live.run?.state !== 'running') continue;
        live.run.progress = Math.min(0.95, 1 - Math.exp(-2.2 * x));
      }
    }, 80);
  }

  private stopAnimation() {
    if (this.ticker) clearInterval(this.ticker);
    this.ticker = null;
  }

  cancel() {
    if (this.phase !== 'running') return;
    this.cancelled = true;
    this.stopAnimation();
    engine.cancel();
  }

  replay() {
    for (const i of this.items) i.run = undefined;
    this.phase = 'idle';
    this.toast = null;
  }
}

export const session = new Session();
