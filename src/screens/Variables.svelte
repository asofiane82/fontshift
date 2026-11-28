<script lang="ts">
  // Aperçu avancé : espace de travail typographique pour les polices statiques et variables. Les réglages de
  // présentation (mode, taille, interlettrage, interligne, fond) restent dans l'aperçu ; seule la position des axes
  // d'une police variable peut être exportée, par la barre du bas. En mode Comparer, deux colonnes A et B ont chacune
  // leur police et leur position ; la colonne active donne les axes, le CSS et l'export.
  import { untrack } from 'svelte';
  import Icon from '../components/Icon.svelte';
  import Select from '../components/Select.svelte';
  import Button from '../components/Button.svelte';
  import Tabs from '../components/Tabs.svelte';
  import EmptyState from '../components/EmptyState.svelte';
  import { t, fmt } from '../lib/i18n/index.svelte';
  import { session, type ExportSpec, type FontItem } from '../lib/state/session.svelte';
  import { ui } from '../lib/state/ui.svelte';
  import { actions } from '../lib/actions.svelte';
  import { highlight } from '../lib/css';
  import { tabKeys } from '../lib/tabs';
  import { prefs } from '../lib/prefs.svelte';
  import { tokens, rgba, contrast } from '../lib/theme/palette.js';
  import type { Axis, FaceInfo } from '../lib/engine/types';
  import { workspace, CASCADE, LIMITS, PARAGRAPH_GAP, fontDeclarations, presentationDeclarations, styleOf, type Column, type PreviewBg, type PreviewMode } from '../lib/state/workspace.svelte';

  const id = $props.id();
  // Une entrée par fichier de police : les copies créées par « Ajouter à la conversion » partagent le fichier d'origine.
  const ready = $derived(session.items.filter((i) => i.status === 'ready' && i.info));
  const fonts = $derived(ready.filter((f, i) => ready.findIndex((g) => g.bytes === f.bytes) === i));
  const canon = (f: FontItem | undefined) => (f ? (fonts.find((g) => g.bytes === f.bytes) ?? f) : undefined);
  const preparing = $derived(session.items.some((i) => i.status === 'analysing'));
  let chosenId = $state<string | null>(null);
  // Police des modes Spécimen, Cascade et Paragraphe.
  const baseFont = $derived<FontItem | undefined>(
    fonts.find((f) => f.id === chosenId) ?? (session.selected?.status === 'ready' && session.selected.info ? canon(session.selected) : fonts[0]),
  );
  const mode = $derived(workspace.mode);
  const comparing = $derived(mode === 'compare');
  const COLS = ['a', 'b'] as const;
  const COL: Record<Column, string> = { a: 'A', b: 'B' };

  // Comparer : colonnes prêtes dès l'entrée dans le mode (A reprend la police en cours), reprises si leur police part.
  $effect.pre(() => {
    if (!comparing || !baseFont) return;
    const list = fonts;
    const current = baseFont;
    untrack(() => workspace.initCompare(list, current));
  });

  // Ce qu'affiche une colonne ou le mode en cours : police, position complète (défauts compris), famille d'aperçu.
  type View = { font: FontItem; info: FaceInfo; pos: Record<string, number>; family: string | null | undefined; col: Column | null };
  function viewOf(f: FontItem | undefined, saved: Record<string, number> | undefined, col: Column | null): View | undefined {
    if (!f?.info) return undefined;
    const base = Object.fromEntries(f.info.axes.map((a) => [a.tag, a.default]));
    return { font: f, info: f.info, pos: { ...base, ...(saved ?? {}) }, family: workspace.faces[f.id], col };
  }
  const cols = $derived.by(() => {
    const pick = (c: Column) => viewOf(fonts.find((f) => f.id === workspace.compare[c].fontId), workspace.compare[c].pos, c);
    return { a: pick('a'), b: pick('b') };
  });
  const baseView = $derived(viewOf(baseFont, baseFont ? workspace.positions[baseFont.id] : undefined, null));
  // Cible des axes, du CSS et de l'export : la colonne active en Comparer, sinon la police en cours.
  const target = $derived((comparing ? cols[workspace.compare.active] : undefined) ?? baseView);
  const font = $derived(target?.font);
  const info = $derived(target?.info);
  const variable = $derived(!!info?.variable);
  const axes = $derived((info?.axes ?? []).filter((a) => !a.hidden));
  const family = $derived(target?.family ?? null);
  const pos = $derived(target?.pos ?? ({} as Record<string, number>));

  // Police déclarée avec ses plages réelles pour l'aperçu (chargée une fois par police, partagée par A et B).
  $effect(() => {
    const ids = [baseFont?.id, workspace.compare.a.fontId, workspace.compare.b.fontId];
    const list = fonts.filter((f) => ids.includes(f.id));
    untrack(() => list.forEach((f) => void workspace.ensureFace(f)));
  });

  // Position des axes : celle de la colonne active en Comparer, celle de la police sinon (les deux restent séparées).
  function setPos(next: Record<string, number>) {
    if (!target) return;
    if (target.col) workspace.compare[target.col].pos = next;
    else workspace.positions[target.font.id] = next;
  }
  const setAxis = (tag: string, v: number) => setPos({ ...pos, [tag]: v });
  const onInstance = (at: Record<string, number>, coords: Record<string, number>) => Object.entries(coords).every(([k, v]) => Math.abs((at[k] ?? 0) - v) < 0.01);
  const instanceOn = (coords: Record<string, number>) => onInstance(pos, coords);
  const matching = $derived(info?.instances.find((i) => instanceOn(i.coords)));

  const label = (a: Axis) => (a.tag === 'wght' ? t('vf.weight') : a.tag === 'wdth' ? t('vf.width') : a.tag === 'opsz' ? t('vf.opsz') : a.name || t('vf.axisGeneric', { tag: a.tag }));
  const valueText = (a: Axis, v: number) => (a.tag === 'wdth' ? fmt.num(v, 1) + ' %' : fmt.num(v, a.max - a.min <= 2 ? 2 : 0));

  // Présentation du mode actif, et CSS identique à celui appliqué à l'aperçu (seule la famille diffère : la police
  // réelle dans le code copié, sa copie de travail dans l'aperçu).
  const p = $derived(workspace.presentation[workspace.mode]);
  const fontDecl = $derived(info ? fontDeclarations(info, pos) : []);
  const presDecl = $derived(presentationDeclarations(mode, p));
  const styleFor = (v: View) => `${v.family ? `font-family: '${v.family}'; ` : ''}${styleOf(fontDeclarations(v.info, v.pos))} ${styleOf(presDecl)}`;
  const previewStyle = $derived(`${family ? `font-family: '${family}'; ` : ''}${styleOf(fontDecl)} ${styleOf(presDecl)}`);
  const customText = $derived(comparing ? workspace.compare.text : workspace.text);
  const sampleText = $derived(customText.trim() ? customText : t('vf.sample'));
  // Légende d'une colonne : instance nommée (ou position libre) et valeurs des axes ; style réel d'une statique.
  function summary(v: View) {
    if (!v.info.variable) return `${t('conv.static')} · ${v.info.style} · ${fmt.num(v.info.weight)}`;
    const inst = v.info.instances.find((i) => onInstance(v.pos, i.coords));
    const ax = v.info.axes.filter((a) => !a.hidden).map((a) => `${a.tag} ${valueText(a, v.pos[a.tag])}`);
    return [inst?.name || t('vf.customPos'), ...ax].join(' · ');
  }
  const paragraphs = $derived(
    (workspace.paragraph.trim() ? workspace.paragraph : t('vf.paragraphSample'))
      .split(/\n\s*\n/)
      .map((s) => s.trim())
      .filter(Boolean),
  );
  const cssText = $derived.by(() => {
    if (!info) return '';
    const lines = [`/* ${variable ? t('vf.cssFont') : t('vf.cssFontStatic')} */`, `font-family: "${info.family}";`, ...fontDecl.map(([k, v]) => `${k}: ${v};`), ''];
    lines.push(`/* ${t('vf.cssPresentation')} */`);
    // Cascade : neuf tailles, une par ligne ; aucune déclaration font-size unique ne les reproduit.
    if (mode === 'cascade') lines.push(`/* ${t('vf.cssCascadeSize')} */`, `/* ${CASCADE.map((s) => fmt.num(s)).join(', ')} px */`);
    lines.push(...presDecl.map(([k, v]) => `${k}: ${v};`));
    // Paragraphe : marges et espace entre paragraphes réellement appliqués (règles imbriquées).
    if (mode === 'paragraph') lines.push('p { margin: 0; }', `p + p { margin-top: ${PARAGRAPH_GAP}; }`);
    return lines.join('\n');
  });
  const COLORS = { k: 'text-code-keyword', p: 'text-code-property', s: 'text-code-string', x: 'text-code-text', m: 'text-code-comment' };
  let copied = $state(false);
  async function copy() {
    try {
      await navigator.clipboard.writeText(cssText);
      copied = true;
      setTimeout(() => (copied = false), 1600);
    } catch {
      copied = false;
    }
  }

  const modeTabs = $derived([
    { key: 'specimen' as const, label: t('vf.modeSpecimen') },
    { key: 'cascade' as const, label: t('vf.modeCascade') },
    { key: 'paragraph' as const, label: t('vf.modeParagraph') },
    { key: 'compare' as const, label: t('vf.modeCompare') },
  ]);
  const backgrounds: { key: PreviewBg; label: () => string }[] = [
    { key: 'theme', label: () => t('vf.bgTheme') },
    { key: 'light', label: () => t('vf.bgLight') },
    { key: 'dark', label: () => t('vf.bgDark') },
  ];
  // Fond indépendant du thème : clair (blanc, texte Carbon) ou sombre (Carbon, texte Ice White).
  const STAGE: Record<PreviewBg, string> = {
    theme: 'bg-surface text-specimen border-line',
    light: 'border-[#D9DDE3] bg-white text-[#0C0F14]',
    dark: 'border-[#292F39] bg-[#0C0F14] text-[#F4F6FB]',
  };
  // Cascade : flèches gauche et droite (natif), Début et Fin vont au début ou à la fin des lignes, sans faire défiler la page.
  function cascadeKeys(e: KeyboardEvent) {
    if (e.key !== 'Home' && e.key !== 'End') return;
    e.preventDefault();
    const el = e.currentTarget as HTMLElement;
    el.scrollLeft = e.key === 'Home' ? 0 : el.scrollWidth;
  }
  const STAGE_BG: Record<PreviewBg, string> = { theme: 'bg-surface', light: 'bg-white', dark: 'bg-[#0C0F14]' };
  // Aperçu : couleurs d'accent de la carte active (filet ≥ 3:1, texte ≥ 4,5:1) et du focus clavier sur chaque fond :
  // celles du thème sur le fond du thème, celles de sa version claire sur le fond clair, de sa version sombre sur le
  // fond sombre. Les cartes A et B gardent le fond de l'aperçu : la sélection ne change pas la présentation.
  const STAGE_INK: Record<PreviewBg, string> = { theme: '', light: '#0C0F14', dark: '#F4F6FB' };
  const STAGE_GAP: Record<PreviewBg, string> = { theme: 'var(--ftn-surface)', light: '#FFFFFF', dark: '#0C0F14' };
  // Filet de la carte active : aplat d'accent du thème (Lemon électrique compris) sur 2 px ; si l'aplat se détache mal
  // du fond (Lemon clair), 2 px d'aplat bordés d'un filet extérieur d'un pixel à l'accent contrasté (olive).
  function selection(k: Record<string, string>, ground: string) {
    const band = k.accentFill;
    return contrast(band, ground) >= 3 ? `inset 0 0 0 2px ${band}` : `inset 0 0 0 1px ${k.accent}, inset 0 0 0 3px ${band}`;
  }
  const stageVars = $derived.by(() => {
    if (bg === 'theme') {
      const t = tokens(prefs.theme, prefs.dark) as Record<string, string>;
      return `--st-sel: ${selection(t, t.surface)}; --st-text: var(--ftn-accent-text); --st-fill: var(--ftn-accent-fill); --st-on: var(--ftn-accent-foreground); --st-edge: var(--ftn-accent-edge-soft); --st-rest: var(--ftn-border); --focus-gap: var(--ftn-surface);`;
    }
    const k = tokens(prefs.theme, bg === 'dark') as Record<string, string>;
    return `--st-sel: ${selection(k, STAGE_GAP[bg])}; --st-text: ${k.accentText}; --st-fill: ${k.accentFill}; --st-on: ${k.accentForeground}; --st-edge: ${k.accentEdgeSoft}; --st-rest: ${rgba(STAGE_INK[bg], 0.16)}; --focus-gap: ${STAGE_GAP[bg]}; --ftn-focus-ring: ${k.focusRing}; --ftn-focus-edge: ${k.focusEdge}; --ftn-focus-halo: ${k.focusHalo};`;
  });
  // Colonne choisie à la souris (n'importe où dans sa carte) ou au clavier : elle devient active et reçoit le focus,
  // pour que les flèches passent ensuite d'une colonne à l'autre.
  function pickColumn(c: Column) {
    workspace.compare.active = c;
    document.getElementById(`col-${id}-${c}`)?.focus({ preventScroll: true });
    colPointer = false;
  }
  // Anneau de focus de la carte : montré quand on arrive au clavier (Tab, flèches, Début, Fin), jamais après un clic.
  // L'heuristique :focus-visible des moteurs diffère (WebKit ne l'applique pas aux flèches après un clic, ou l'applique
  // au clic qui suit un usage du clavier) : l'interface suit donc elle-même l'origine du focus dans le groupe.
  let colKeys = $state(false);
  let colFocus = $state(false);
  let colPointer = false;
  // Partie parcourue d'un curseur (rail d'accent), bornée à 0–100 %.
  const rangeFill = (v: number, min: number, max: number) => `${Math.min(100, Math.max(0, ((v - min) / (max - min || 1)) * 100))}%`;
  const SIZE_RANGE: Record<PreviewMode, [number, number]> = { specimen: [8, 240], cascade: [8, 240], paragraph: [8, 40], compare: [8, 160] };
  // Fond : propre au mode Comparer, commun aux trois autres modes.
  const bg = $derived(comparing ? workspace.compare.bg : workspace.bg);
  const setBg = (b: PreviewBg) => (comparing ? (workspace.compare.bg = b) : (workspace.bg = b));
  // Nom d'une police : famille et style réel (deux statiques d'une même famille restent distinctes), ou « Variable ».
  const styleName = (i: FaceInfo) => (i.variable ? t('conv.variable') + (i.italic ? ` ${i.style}` : '') : i.style);
  const fontName = (i: FaceInfo) => (i.variable ? i.family : `${i.family} ${i.style}`);
  const fontOptions = $derived(
    fonts.map((f) => ({
      id: f.id,
      label: f.info ? `${f.info.family} — ${styleName(f.info)}` : f.fileName,
      hint: `${f.fileName} · ${
        f.info?.variable
          ? f.info.axes
              .filter((a) => !a.hidden)
              .map((a) => `${a.tag} ${fmt.num(a.min)}–${fmt.num(a.max)}`)
              .join(' · ')
          : `${t('vf.weight')} ${fmt.num(f.info?.weight ?? 400)}`
      }`,
    })),
  );
  const setPres = (k: 'size' | 'tracking' | 'leading', v: number) => {
    if (!Number.isFinite(v)) return;
    const lim = LIMITS[k];
    workspace.presentation[workspace.mode][k] = Math.min(lim.max, Math.max(lim.min, v));
  };

  const stats = $derived.by(() => {
    if (!info || !font) return [] as [string, string][];
    const list: [string, string][] = [
      [t('vf.type'), variable ? `${t('conv.variable')} · ${t('conv.axes', { count: axes.length })}` : t('conv.static')],
    ];
    if (!variable) list.push([t('vf.style'), `${info.style} · ${fmt.num(info.weight)}`]);
    list.push([t('vf.glyphs'), fmt.num(info.glyphs)]);
    if (variable) list.push([t('vf.instancesCount'), fmt.num(info.instances.length)]);
    list.push([t('vf.fileSize'), fmt.size(font.size)], [t('vf.outlines'), info.outlines]);
    return list;
  });
  const tables = $derived((info?.tables ?? []).filter((x) => ['fvar', 'gvar', 'avar', 'HVAR', 'VVAR', 'MVAR', 'STAT', 'CFF2', 'cvar'].includes(x)));

  // Export (polices variables) : la police entière, la position choisie en statique, ou toutes les instances nommées.
  let exportKind = $state<'var' | 'pos' | 'all'>('var');
  const posSub = $derived([...axes.map((a) => `${label(a)} ${valueText(a, pos[a.tag])}`), t('vf.exportAllSub', { count: 1 })].join(' · '));
  const exportsList = $derived([
    { id: 'var' as const, short: t('vf.exportVarShort'), title: t('vf.exportVar'), sub: t('vf.exportVarSub') },
    { id: 'pos' as const, short: t('vf.exportPosShort'), title: t('vf.exportPos'), sub: posSub },
    {
      id: 'all' as const,
      short: t('vf.exportAllShort', { count: info?.instances.length ?? 0 }),
      title: t('vf.exportAll', { count: info?.instances.length ?? 0 }),
      sub: t('vf.exportAllSub', { count: info?.instances.length ?? 0 }),
    },
  ]);
  $effect(() => {
    if (exportKind === 'all' && !info?.instances.length) exportKind = 'var';
  });
  const chosenExport = $derived(exportsList.find((e) => e.id === exportKind) ?? exportsList[0]);
  // Comparer : police concernée par l'export, nommée dans la barre (colonne active).
  const exportFor = $derived(comparing && target?.col && info ? `${t('vf.column', { col: COL[target.col] })} · ${fontName(info)}` : '');

  function addToConversion() {
    if (!font || !info) return;
    let spec: ExportSpec = { kind: 'keep' };
    if (exportKind === 'all') spec = { kind: 'all' };
    if (exportKind === 'pos') {
      // Nom de la position : coordonnées au centième (pas des curseurs), sans zéros inutiles ; deux positions
      // distinctes des curseurs ne portent jamais le même nom (« ital0.5 », « GRAD-50 »), le moteur gardant point et
      // signe moins. Une valeur hors grille (valeur par défaut d'un axe au millième, rare) est arrondie : un homonyme
      // éventuel est enregistré sous « Nom (2) », jamais écrasé (write_file choisit toujours un nom libre).
      const name = matching?.name || axes.map((a) => `${a.tag}${Math.round(pos[a.tag] * 100) / 100 + 0}`).join(' ');
      spec = { kind: 'instance', instance: { name, coords: { ...pos } } };
    }
    session.addDerived(font.id, spec);
    session.toast = { kind: 'added', count: 1 };
    ui.go('conversion');
  }
</script>

<!-- Police affichée dans un sélecteur : famille, puis style réel (ou « Variable » et ses axes) en petit, sur la même
     hauteur qu'une seule ligne de libellé. -->
{#snippet fontValue(o: { id: string; label: string })}
  {@const f = fonts.find((x) => x.id === o.id)}
  {#if f?.info}
    <span class="flex min-w-0 flex-col leading-[1.2]">
      <span class="truncate">{f.info.family}</span>
      <span class="truncate text-caption text-fg-muted"
        ><span class="sr-only">{', '}</span>{f.info.variable ? `${styleName(f.info)} · ${t('conv.axes', { count: f.info.axes.filter((a) => !a.hidden).length })}` : `${f.info.style} · ${fmt.num(f.info.weight)}`}</span
      >
    </span>
  {:else}
    <span class="block truncate">{o.label}</span>
  {/if}
{/snippet}

<!-- Écran Aperçu avancé : l'espace de travail défile, la barre d'export reste ancrée en bas. -->
<div class="flex h-full min-h-0 flex-col">
  <div class="min-h-0 flex-1 overflow-y-auto">
    <div class="@container mx-auto flex w-full max-w-[1240px] flex-col gap-4 px-page pt-6 pb-8">
      <header class="flex flex-col gap-1.5">
        <h1 class="m-0 font-display text-display font-semibold text-fg">{t('vf.title')}</h1>
        <p class="m-0 text-body text-fg-muted">{t('vf.subtitle')}</p>
      </header>

      {#if (!font || !info) && preparing}
        <EmptyState busy body={t('vf.preparing')} dashed={false} class="min-h-[360px]" />
      {:else if !font || !info}
        <EmptyState icon="variables" title={t('vf.emptyTitle')} body={t('vf.emptyBody')} class="min-h-[360px]">
          <Button variant="primary" icon="convert" onclick={() => actions.navigate('conversion')}>{t('vf.goConvert')}</Button>
          <Button icon="google" onclick={() => ui.go('google', 'variables')}>{t('nav.google')}</Button>
        </EmptyState>
      {:else}
        {#if comparing && cols.a && cols.b}
          <!-- Comparer : une police par colonne, et la permutation entre les deux -->
          <div role="group" aria-label={t('vf.compareFonts')} class="flex flex-wrap items-center gap-2">
            {#each COLS as c (c)}
              {#if c === 'b'}
                <Button icon="convert" labelClass="sr-only" class="w-10 shrink-0 px-0" title={t('vf.swap')} data-swap onclick={() => workspace.swap()}>{t('vf.swap')}</Button>
              {/if}
              <div class="min-w-[200px] flex-1 @min-[860px]:max-w-[320px]">
                <span id="font-{id}-{c}" class="sr-only">{t('vf.compareFont', { col: COL[c] })}</span>
                <Select
                  value={cols[c]?.font.id ?? ''}
                  labelledby="font-{id}-{c}"
                  menuWidth="w-[340px]"
                  align={c === 'a' ? 'left' : 'right'}
                  triggerClass="min-h-11 py-1 pl-1.5"
                  options={fontOptions}
                  display={fontValue}
                  onchange={(v) => workspace.setSlotFont(c, v)}
                >
                  {#snippet lead()}
                    <span
                      class="flex size-8 shrink-0 items-center justify-center rounded-chip text-body font-semibold transition-colors duration-150 ease-standard {workspace.compare.active === c
                        ? 'bg-action-flat'
                        : 'bg-sunken text-fg'}">{COL[c]}</span
                    >
                  {/snippet}
                </Select>
              </div>
            {/each}
          </div>
        {:else}
        <!-- Police choisie et sa fiche : ce qu'elle permet réellement -->
        <div class="flex flex-wrap items-center gap-x-5 gap-y-2">
          <div class="w-[280px] max-w-full shrink-0">
            <span id="font-{id}" class="sr-only">{t('vf.font')}</span>
            <Select
              value={font.id}
              labelledby="font-{id}"
              menuWidth="w-[340px]"
              align="left"
              triggerClass="min-h-11 py-1 pl-1.5"
              options={fontOptions}
              display={fontValue}
              onchange={(v) => (chosenId = v)}
            >
              {#snippet lead()}
                <!-- Échantillon décoratif dans la police : dessiné par un pseudo-élément, hors du nom accessible du
                     sélecteur (« Police » et la police choisie, WCAG 2.5.3). -->
                <span aria-hidden="true" class="flex size-8 shrink-0 items-center justify-center rounded-chip bg-sunken text-[16px] text-fg before:content-['Aa']" style:font-family={font?.previewFamily ?? 'inherit'}></span>
              {/snippet}
            </Select>
          </div>
          <section aria-label={t('vf.details')} class="min-w-0 flex-1">
            <dl class="m-0 flex flex-wrap gap-x-5 gap-y-1 text-small">
              {#each stats as [l, v] (l)}
                <div class="flex gap-1.5">
                  <dt class="text-fg-subtle">{l}</dt>
                  <dd class="m-0 font-medium text-fg tabular-nums">{v}</dd>
                </div>
              {/each}
              {#if tables.length}
                <div class="flex gap-1.5">
                  <dt class="text-fg-subtle">{t('vf.tablesLabel')}</dt>
                  <dd class="m-0 font-mono text-caption leading-[1.45rem] text-fg">{tables.join(' ')}</dd>
                </div>
              {/if}
            </dl>
          </section>
        </div>
        {/if}

        <!-- Deux colonnes dès 600 px de large. Sous 860 px (fenêtre de 900 × 640), les onglets des modes prennent toute
             la largeur (quatre modes) et le panneau des réglages peut être replié pour laisser toute la largeur à
             l'aperçu ; au-delà, les onglets restent au-dessus de l'aperçu et le panneau est toujours affiché. -->
        <div
          class="grid grid-cols-1 items-start gap-x-4 gap-y-3 {workspace.panelOpen
            ? '@min-[600px]:grid-cols-[minmax(0,1fr)_256px]'
            : ''} @min-[860px]:grid-cols-[minmax(0,1fr)_300px] @min-[860px]:grid-rows-[auto_1fr] @min-[860px]:gap-x-5"
        >
          <!-- Mode d'aperçu ; dans la disposition étroite, le bouton des réglages les replie ou les affiche (même place). -->
          <div class="col-span-full flex min-w-0 items-center justify-between gap-2 @min-[860px]:col-span-1">
            <Tabs tabs={modeTabs} bind:value={workspace.mode} id="mode-{id}" label={t('vf.modes')} />
            <button
              type="button"
              class="choice size-8 shrink-0 justify-center @min-[860px]:hidden"
              title={t('vf.panelToggle')}
              aria-expanded={workspace.panelOpen}
              aria-controls="ctl-panel-{id}"
              data-panel-toggle
              onclick={() => (workspace.panelOpen = !workspace.panelOpen)}
            >
              <Icon name="variables" size={17} stroke={1.6} /><span class="sr-only">{t('vf.panelToggle')}</span>
            </button>
          </div>

          <div class="flex min-w-0 flex-col gap-3 @min-[860px]:col-start-1">
            <div
              role="tabpanel"
              id="mode-{id}-panel"
              aria-labelledby="mode-{id}-tab-{mode}"
              style={stageVars}
              class="min-h-[280px] overflow-hidden rounded-card border transition-colors duration-150 ease-standard {STAGE[bg]} {mode === 'compare' ? 'flex flex-col p-3' : mode === 'cascade' ? 'px-5 py-4' : 'px-6 py-5'}"
            >
              {#if family === null || family === undefined}
                <p role="status" class="m-0 flex min-h-[240px] items-center justify-center gap-2.5 text-small opacity-70">
                  <span aria-hidden="true" class="size-4 animate-spin rounded-full border-2 border-current border-t-transparent"></span>{t('vf.preparing')}
                </p>
              {:else if mode === 'specimen'}
                <p data-selectable data-preview class="m-0 [overflow-wrap:anywhere]" style={previewStyle}>{sampleText}</p>
              {:else if mode === 'cascade'}
                <!-- Lignes entières, aux neuf tailles réelles : défilement horizontal limité à la cascade, zone focusable
                     pour la parcourir au clavier (flèches, Début, Fin) ; tailles toujours visibles à gauche. -->
                <!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions -->
                <div role="group" tabindex="0" aria-label={t('vf.cascadeScroll')} data-cascade onkeydown={cascadeKeys} class="overflow-x-auto overscroll-x-contain pb-1">
                  <div class="flex w-max min-w-full flex-col gap-1.5">
                    {#each CASCADE as s (s)}
                      <div class="flex">
                        <!-- Taille collée à gauche, sur un fond plein ; même ligne de texte que l'aperçu (police, taille,
                             interligne) pour que l'étiquette reste sur sa ligne de base. -->
                        <span class="sticky left-0 z-[1] w-16 shrink-0 py-[0.06em] pr-4 text-right whitespace-nowrap transition-colors duration-150 ease-standard {STAGE_BG[bg]}" style="{previewStyle} font-size: {s}px;">
                          <span class="font-mono text-caption font-normal tracking-normal not-italic tabular-nums opacity-70 [font-stretch:normal] [font-variation-settings:normal]">{t('vf.px', { value: fmt.num(s) })}</span>
                        </span>
                        <p data-selectable data-preview class="m-0 py-[0.06em] whitespace-nowrap" style="{previewStyle} font-size: {s}px;">{sampleText}</p>
                      </div>
                    {/each}
                  </div>
                </div>
              {:else if mode === 'compare'}
                {#if cols.a && cols.b}
                  <!-- Deux colonnes équilibrées dès 520 px de large, empilées en dessous. La colonne active (choisie au
                       clavier par son en-tête, ou d'un clic dans la colonne) donne les axes, le CSS et l'export. -->
                  <div class="@container/cmp flex flex-1 flex-col">
                    <div
                      role="radiogroup"
                      aria-label={t('vf.activeColumn')}
                      onfocusin={() => {
                        colFocus = true;
                        if (!colPointer) colKeys = true;
                      }}
                      onfocusout={() => (colFocus = false)}
                      class="grid flex-1 auto-rows-fr grid-cols-1 gap-3 @min-[520px]/cmp:grid-cols-2">
                      {#each COLS as c (c)}
                        {@const v = cols[c]!}
                        {@const on = workspace.compare.active === c}
                        <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
                        <div
                          data-col={c}
                          onpointerdown={() => {
                            colPointer = true;
                            colKeys = false;
                          }}
                          onclick={() => pickColumn(c)}
                          class="sh flex min-w-0 cursor-pointer flex-col gap-3 rounded-control p-3 {on && colKeys && colFocus
                            ? '[--sh-focus:var(--focus-shadow)]'
                            : ''} {on ? '[--sh-own:var(--st-sel)]' : '[--sh-own:inset_0_0_0_1px_var(--st-rest)]'}"
                        >
                          <button
                            type="button"
                            role="radio"
                            id="col-{id}-{c}"
                            aria-checked={on}
                            tabindex={on ? 0 : -1}
                            onkeydown={(e) => {
                              colKeys = true;
                              tabKeys(e, COLS, workspace.compare.active, (k) => (workspace.compare.active = k), (k) => `col-${id}-${k}`);
                            }}
                            class="flex max-w-full min-w-0 items-center gap-2 self-start rounded-chip font-sans text-small focus-visible:outline-none focus-visible:[--sh-focus:0_0_#0000]"
                          >
                            <span
                              class="flex size-6 shrink-0 items-center justify-center rounded-chip text-caption font-semibold {on
                                ? 'bg-[var(--st-fill)] text-[var(--st-on)] shadow-[inset_0_0_0_1px_var(--st-edge)]'
                                : 'shadow-[inset_0_0_0_1px_var(--st-rest)]'}"><span class="sr-only">{t('vf.columnWord') + ' '}</span>{COL[c]}</span
                            >
                            <span class="min-w-0 truncate font-semibold">{fontName(v.info)}</span>
                            {#if on}<span aria-hidden="true" class="shrink-0 font-medium text-[var(--st-text)]">· {t('vf.active')}</span>{/if}
                          </button>
                          <p data-selectable data-preview data-col={c} data-active={on || undefined} class="m-0 flex-1 [overflow-wrap:anywhere]" style={styleFor(v)}>{sampleText}</p>
                          <p class="m-0 font-sans text-caption opacity-75">{summary(v)}</p>
                        </div>
                      {/each}
                    </div>
                  </div>
                {/if}
              {:else}
                <div data-selectable data-preview class="[overflow-wrap:anywhere]" style={previewStyle}>
                  {#each paragraphs as para, i (i)}
                    <p style="margin: 0;{i ? ` margin-top: ${PARAGRAPH_GAP};` : ''}">{para}</p>
                  {/each}
                </div>
              {/if}
            </div>

            <!-- CSS de ce qui est affiché : la police (position exportable) puis la mise en forme (aperçu seulement) -->
            <section aria-labelledby="css-{id}" class="overflow-hidden rounded-card border border-line bg-sunken">
              <div class="flex items-center gap-2 border-b border-line py-1.5 pr-1.5 pl-4">
                <h2 id="css-{id}" class="m-0 flex min-w-0 flex-1 items-baseline gap-2 font-display text-heading font-semibold text-fg">
                  {#if comparing && target?.col}
                    <span class="shrink-0">{t('vf.cssTitleCol', { col: COL[target.col] })}</span><span class="min-w-0 truncate font-sans text-small font-medium text-fg-muted"
                      >{info ? fontName(info) : ''}</span
                    >
                  {:else}
                    {t('vf.cssTitle')}
                  {/if}
                </h2>
                <Button size="sm" icon={copied ? 'checkCircle' : 'copy'} onclick={copy}>{copied ? t('vf.copied') : t('vf.copy')}</Button>
                <span role="status" class="sr-only">{copied ? t('vf.copied') : ''}</span>
              </div>
              <!-- Lignes longues repliées avec retrait (comme dans Résultats) : pas de défilement horizontal dans le bloc. -->
              <pre data-selectable class="m-0 px-4 py-3 font-mono text-[13px] leading-[1.6] text-code-text">{#each highlight(cssText) as ln, i (i)}<span class="block whitespace-pre-wrap [overflow-wrap:anywhere]" style:padding-left="2ch" style:text-indent="-2ch">{#each ln as part, j (j)}<span class={COLORS[part.k]}>{part.text}</span>{:else}<br />{/each}</span>{/each}</pre>
              <p class="m-0 flex items-start gap-2 border-t border-line px-4 py-2.5 text-caption text-fg-muted">
                <Icon name="info" size={15} class="mt-px shrink-0" />{t('vf.cssNote')}
              </p>
            </section>
          </div>

          <!-- Réglages de l'aperçu, adaptés à la police sélectionnée -->
          <section
            id="ctl-panel-{id}"
            aria-labelledby="ctl-{id}"
            class="bg-card shadow-card min-w-0 flex-col gap-4 rounded-card border border-line p-card @min-[860px]:col-start-2 @min-[860px]:row-span-2 @min-[860px]:row-start-1 {workspace.panelOpen
              ? 'flex'
              : 'hidden @min-[860px]:flex'}"
          >
            <!-- Réinitialiser : icône seule (nom accessible et info-bulle), pour garder le titre sur une ligne dans les trois langues. -->
            <div class="-my-1 flex items-center justify-between gap-2">
              <h2 id="ctl-{id}" class="m-0 font-display text-heading font-semibold text-fg">{t('vf.controls')}</h2>
              <Button variant="ghost" size="sm" icon="replay" labelClass="sr-only" class="-mr-2 w-8 shrink-0 px-0" title={t('vf.resetHint')} onclick={() => workspace.reset(font?.id)}>{t('vf.resetHint')}</Button>
            </div>
            {#if comparing && target?.col}
              <!-- Comparer : les axes et l'export portent sur la colonne active, nommée ici -->
              <p class="m-0 -mt-1 flex min-w-0 items-center gap-2 rounded-control bg-sunken px-2.5 py-2 text-small text-fg">
                <span class="flex size-6 shrink-0 items-center justify-center rounded-chip bg-action-flat text-caption font-semibold"
                  ><span class="sr-only">{t('vf.columnWord') + ' '}</span>{COL[target.col]}</span
                >
                <span class="min-w-0 truncate font-medium">{fontName(info)}</span>
                <span class="ml-auto shrink-0 text-caption text-fg-muted">{t('vf.activeColumn')}</span>
              </p>
            {/if}
            <!-- Police d'abord (axes ou style réel : ce qui peut être exporté), puis la mise en forme de l'aperçu. -->
            {#if variable}
              <div class="flex flex-col gap-1">
                <h3 class="m-0 text-body font-semibold text-fg">{t('vf.axesTitle')}</h3>
                {#each axes as a (a.tag)}
                  <div class="flex flex-col gap-0.5 pt-1.5">
                    <div class="flex items-baseline justify-between gap-2">
                      <label for="ax-{id}-{a.tag}" class="text-small font-medium text-fg">{label(a)}</label>
                      <span class="text-small font-semibold text-fg tabular-nums">{valueText(a, pos[a.tag])}</span>
                    </div>
                    <input
                      id="ax-{id}-{a.tag}"
                      type="range"
                      min={a.min}
                      max={a.max}
                      step={a.max - a.min <= 2 ? 0.01 : a.tag === 'wdth' ? 0.5 : 1}
                      value={pos[a.tag]}
                      oninput={(e) => setAxis(a.tag, parseFloat((e.currentTarget as HTMLInputElement).value))}
                      style:--range-fill={rangeFill(pos[a.tag], a.min, a.max)}
                      class="range h-8"
                    />
                    <span class="font-mono text-caption text-accent-text tabular-nums">{a.tag} · {fmt.num(a.min)}–{fmt.num(a.max)}</span>
                  </div>
                {/each}
              </div>
              {#if info.instances.length}
                <div class="flex flex-col gap-2">
                  <span class="text-small font-medium text-fg">{t('vf.instances')}</span>
                  <div class="flex flex-wrap gap-1.5">
                    {#each info.instances as inst, i (i)}
                      {@const on = instanceOn(inst.coords)}
                      <button type="button" aria-pressed={on} onclick={() => setPos({ ...inst.coords })} class="choice min-h-8 px-2.5 text-small whitespace-nowrap {on ? 'font-semibold' : 'font-medium'}">
                        {inst.name || '—'}
                      </button>
                    {/each}
                  </div>
                </div>
              {/if}
            {:else}
              <div class="flex flex-col gap-1.5">
                <h3 class="m-0 text-body font-semibold text-fg">{t('vf.staticTitle')}</h3>
                <p class="m-0 text-small text-fg-muted">{t('vf.staticBody', { style: info.style, weight: fmt.num(info.weight) })}</p>
              </div>
            {/if}

            <div class="h-px bg-line"></div>

            <!-- Mise en forme : sert à l'aperçu seulement, jamais à l'export. -->
            <h3 class="m-0 -mb-1 text-body font-semibold text-fg">{t('vf.formatTitle')}</h3>
            <label class="flex flex-col gap-1.5">
              <span class="text-small font-medium text-fg">{t('vf.sampleLabel')}</span>
              {#if mode === 'paragraph'}
                <span class="field items-start py-2"><textarea rows="5" bind:value={workspace.paragraph} placeholder={t('vf.paragraphSample')}></textarea></span>
              {:else if comparing}
                <span class="field"><input type="text" bind:value={workspace.compare.text} placeholder={t('vf.sample')} /></span>
              {:else}
                <span class="field"><input type="text" bind:value={workspace.text} placeholder={t('vf.sample')} /></span>
              {/if}
            </label>

            {#if mode !== 'cascade'}
              <div class="flex flex-col gap-1.5">
                <label for="size-{id}" class="text-small font-medium text-fg">{t('vf.size')}</label>
                <div class="flex items-center gap-3">
                  <input
                    id="size-{id}"
                    type="range"
                    min={SIZE_RANGE[mode][0]}
                    max={SIZE_RANGE[mode][1]}
                    step="1"
                    value={p.size}
                    oninput={(e) => setPres('size', parseFloat((e.currentTarget as HTMLInputElement).value))}
                    style:--range-fill={rangeFill(p.size, SIZE_RANGE[mode][0], SIZE_RANGE[mode][1])}
                    class="range h-9 flex-1"
                  />
                  <span class="field min-h-9 w-[92px] shrink-0 gap-1 px-2.5">
                    <input
                      type="number"
                      aria-label={t('vf.sizePx')}
                      min={LIMITS.size.min}
                      max={LIMITS.size.max}
                      step="1"
                      value={p.size}
                      onchange={(e) => setPres('size', parseFloat((e.currentTarget as HTMLInputElement).value))}
                      class="tabular-nums"
                    />
                    <span aria-hidden="true" class="text-caption">px</span>
                  </span>
                </div>
              </div>
            {/if}

            <div class="flex flex-col gap-1.5">
              <div class="flex items-center justify-between">
                <label for="track-{id}" class="text-small font-medium text-fg">{t('vf.tracking')}</label>
                <output for="track-{id}" class="text-small text-fg-muted tabular-nums">{t('vf.em', { value: fmt.num(p.tracking, 3) })}</output>
              </div>
              <input
                id="track-{id}"
                type="range"
                min={LIMITS.tracking.min}
                max={LIMITS.tracking.max}
                step={LIMITS.tracking.step}
                value={p.tracking}
                oninput={(e) => setPres('tracking', parseFloat((e.currentTarget as HTMLInputElement).value))}
                style:--range-fill={rangeFill(p.tracking, LIMITS.tracking.min, LIMITS.tracking.max)}
                class="range h-9"
              />
            </div>

            <div class="flex flex-col gap-1.5">
              <div class="flex items-center justify-between">
                <label for="lead-{id}" class="text-small font-medium text-fg">{t('vf.leading')}</label>
                <output for="lead-{id}" class="text-small text-fg-muted tabular-nums">{fmt.num(p.leading, 2)}</output>
              </div>
              <input
                id="lead-{id}"
                type="range"
                min={LIMITS.leading.min}
                max={LIMITS.leading.max}
                step={LIMITS.leading.step}
                value={p.leading}
                oninput={(e) => setPres('leading', parseFloat((e.currentTarget as HTMLInputElement).value))}
                style:--range-fill={rangeFill(p.leading, LIMITS.leading.min, LIMITS.leading.max)}
                class="range h-9"
              />
            </div>

            <div class="flex flex-col gap-1.5">
              <span id="bg-{id}" class="text-small font-medium text-fg">{t('vf.background')}</span>
              <div role="radiogroup" aria-labelledby="bg-{id}" class="grid grid-cols-3 gap-1">
                {#each backgrounds as b (b.key)}
                  <button type="button" role="radio" aria-checked={bg === b.key} onclick={() => setBg(b.key)} class="choice min-h-8 justify-center px-2 text-small {bg === b.key ? 'font-semibold' : 'font-medium'}">
                    {b.label()}
                  </button>
                {/each}
              </div>
            </div>
          </section>
        </div>
      {/if}
    </div>
  </div>

  {#if font && info}
    <!-- Barre d'export ancrée : toujours accessible, y compris à 900 × 640. -->
    <footer aria-label={t('vf.exportTitle')} class="shrink-0 border-t border-line bg-app">
      <div class="mx-auto flex min-h-[70px] w-full max-w-[1240px] flex-wrap items-center gap-x-4 gap-y-2 px-page py-3">
        {#if variable}
          <div class="flex min-w-[260px] flex-1 flex-col gap-1.5">
            <div role="radiogroup" aria-label={t('vf.exportTitle')} class="flex flex-wrap gap-1.5">
              {#each exportsList as e (e.id)}
                <button
                  type="button"
                  role="radio"
                  aria-checked={exportKind === e.id}
                  title={e.title}
                  disabled={e.id === 'all' && !info.instances.length}
                  onclick={() => (exportKind = e.id)}
                  class="choice min-h-9 px-3 text-small whitespace-nowrap disabled:opacity-50 {exportKind === e.id ? 'font-semibold' : 'font-medium'}"
                >
                  {e.short}
                </button>
              {/each}
            </div>
            <span id="exp-{id}" class="truncate text-caption text-fg-muted" title={chosenExport.sub}>
              {#if exportFor}<span class="font-semibold text-fg">{exportFor}</span>{' — '}{/if}{chosenExport.sub}
            </span>
          </div>
          <Button variant="primary" size="lg" icon="plus" aria-describedby="exp-{id}" onclick={addToConversion}>{t('vf.cta')}</Button>
        {:else}
          <p id="exp-{id}" class="m-0 min-w-[220px] flex-1 text-small text-fg-muted">
            {#if exportFor}<span class="font-semibold text-fg">{exportFor}</span>{' — '}{/if}{t('vf.staticExport')}
          </p>
          <Button icon="convert" aria-describedby="exp-{id}" onclick={() => actions.navigate('conversion')}>{t('vf.goConvert')}</Button>
        {/if}
      </div>
    </footer>
  {/if}
</div>
