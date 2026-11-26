<script lang="ts">
  // Aperçu avancé : espace de travail typographique pour les polices statiques et variables. Les réglages de
  // présentation (mode, taille, interlettrage, interligne, fond) restent dans l'aperçu ; seule la position des axes
  // d'une police variable peut être exportée, par la barre du bas.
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
  import type { Axis } from '../lib/engine/types';
  import { workspace, CASCADE, LIMITS, PARAGRAPH_GAP, fontDeclarations, presentationDeclarations, styleOf, type PreviewBg, type PreviewMode } from '../lib/state/workspace.svelte';

  const id = $props.id();
  const fonts = $derived(session.items.filter((i) => i.status === 'ready' && i.info));
  const preparing = $derived(session.items.some((i) => i.status === 'analysing'));
  let chosenId = $state<string | null>(null);
  const font = $derived<FontItem | undefined>(
    fonts.find((f) => f.id === chosenId) ?? (session.selected?.status === 'ready' && session.selected.info ? session.selected : fonts[0]),
  );
  const info = $derived(font?.info);
  const variable = $derived(!!info?.variable);
  const axes = $derived((info?.axes ?? []).filter((a) => !a.hidden));

  // Police déclarée avec ses plages réelles pour l'aperçu (chargée une fois par police).
  $effect(() => {
    const f = font;
    if (f) untrack(() => void workspace.ensureFace(f));
  });
  const family = $derived(font ? workspace.faces[font.id] : null);

  const pos = $derived.by(() => {
    if (!font || !info) return {} as Record<string, number>;
    const base = Object.fromEntries(info.axes.map((a) => [a.tag, a.default]));
    return { ...base, ...(workspace.positions[font.id] ?? {}) };
  });
  const setAxis = (tag: string, v: number) => {
    if (!font) return;
    workspace.positions[font.id] = { ...(workspace.positions[font.id] ?? {}), [tag]: v };
  };
  const instanceOn = (coords: Record<string, number>) => Object.entries(coords).every(([k, v]) => Math.abs((pos[k] ?? 0) - v) < 0.01);
  const matching = $derived(info?.instances.find((i) => instanceOn(i.coords)));

  const label = (a: Axis) => (a.tag === 'wght' ? t('vf.weight') : a.tag === 'wdth' ? t('vf.width') : a.tag === 'opsz' ? t('vf.opsz') : a.name || t('vf.axisGeneric', { tag: a.tag }));
  const valueText = (a: Axis, v: number) => (a.tag === 'wdth' ? fmt.num(v, 1) + ' %' : fmt.num(v, a.max - a.min <= 2 ? 2 : 0));

  // Présentation du mode actif, et CSS identique à celui appliqué à l'aperçu (seule la famille diffère : la police
  // réelle dans le code copié, sa copie de travail dans l'aperçu).
  const mode = $derived(workspace.mode);
  const p = $derived(workspace.presentation[workspace.mode]);
  const fontDecl = $derived(info ? fontDeclarations(info, pos) : []);
  const presDecl = $derived(presentationDeclarations(mode, p));
  const previewStyle = $derived(`${family ? `font-family: '${family}'; ` : ''}${styleOf(fontDecl)} ${styleOf(presDecl)}`);
  const sampleText = $derived(workspace.text.trim() ? workspace.text : t('vf.sample'));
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
  const SIZE_RANGE: Record<PreviewMode, [number, number]> = { specimen: [8, 240], cascade: [8, 240], paragraph: [8, 40] };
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

  function addToConversion() {
    if (!font || !info) return;
    let spec: ExportSpec = { kind: 'keep' };
    if (exportKind === 'all') spec = { kind: 'all' };
    if (exportKind === 'pos') {
      const name = matching?.name || axes.map((a) => `${a.tag}${Math.round(pos[a.tag])}`).join(' ');
      spec = { kind: 'instance', instance: { name, coords: { ...pos } } };
    }
    session.addDerived(font.id, spec);
    session.toast = { kind: 'added', count: 1 };
    ui.go('conversion');
  }
</script>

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
        <!-- Police choisie et sa fiche : ce qu'elle permet réellement -->
        <div class="flex flex-wrap items-center gap-x-5 gap-y-2">
          <div class="w-[280px] max-w-full shrink-0">
            <span id="font-{id}" class="sr-only">{t('vf.font')}</span>
            <Select
              value={font.id}
              labelledby="font-{id}"
              menuWidth="w-full"
              triggerClass="min-h-11 py-1 pl-1.5"
              options={fonts.map((f) => ({
                id: f.id,
                label: f.info?.family ?? f.fileName,
                hint: `${f.fileName} · ${f.info?.variable ? t('conv.axes', { count: f.info.axes.length }) : `${t('conv.static')} · ${f.info?.style ?? ''}`}`,
              }))}
              onchange={(v) => (chosenId = v)}
            >
              {#snippet lead()}
                <span class="flex size-8 shrink-0 items-center justify-center rounded-chip bg-sunken text-[16px] text-fg" style:font-family={font?.previewFamily ?? 'inherit'}>Aa</span>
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

        <!-- Deux colonnes dès 600 px de large. Sous 860 px (fenêtre de 900 × 640), le panneau des réglages peut être
             replié pour laisser toute la largeur à l'aperçu ; au-delà, il reste toujours affiché. -->
        <div
          class="grid grid-cols-1 items-start gap-4 {workspace.panelOpen ? '@min-[600px]:grid-cols-[minmax(0,1fr)_256px]' : ''} @min-[860px]:grid-cols-[minmax(0,1fr)_300px] @min-[860px]:gap-5"
        >
          <div class="flex min-w-0 flex-col gap-3">
            <!-- Mode d'aperçu ; dans la disposition étroite, le bouton des réglages les replie ou les affiche (même place). -->
            <div class="flex items-center justify-between gap-2">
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

            <div
              role="tabpanel"
              id="mode-{id}-panel"
              aria-labelledby="mode-{id}-tab-{mode}"
              class="min-h-[280px] overflow-hidden rounded-card border transition-colors duration-150 ease-standard {STAGE[workspace.bg]} {mode === 'cascade' ? 'px-5 py-4' : 'px-6 py-5'}"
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
                        <span class="sticky left-0 z-[1] w-16 shrink-0 py-[0.06em] pr-4 text-right whitespace-nowrap transition-colors duration-150 ease-standard {STAGE_BG[workspace.bg]}" style="{previewStyle} font-size: {s}px;">
                          <span class="font-mono text-caption font-normal tracking-normal not-italic tabular-nums opacity-70 [font-stretch:normal] [font-variation-settings:normal]">{t('vf.px', { value: fmt.num(s) })}</span>
                        </span>
                        <p data-selectable data-preview class="m-0 py-[0.06em] whitespace-nowrap" style="{previewStyle} font-size: {s}px;">{sampleText}</p>
                      </div>
                    {/each}
                  </div>
                </div>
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
                <h2 id="css-{id}" class="m-0 flex-1 font-display text-heading font-semibold text-fg">{t('vf.cssTitle')}</h2>
                <Button size="sm" icon={copied ? 'checkCircle' : 'copy'} onclick={copy}>{copied ? t('vf.copied') : t('vf.copy')}</Button>
                <span role="status" class="sr-only">{copied ? t('vf.copied') : ''}</span>
              </div>
              <!-- Lignes longues repliées avec retrait (comme dans Résultats) : pas de défilement horizontal dans le bloc. -->
              <pre data-selectable class="m-0 px-4 py-3 font-mono text-[13px] leading-[1.6] text-code-text">{#each highlight(cssText) as ln, i (i)}<span class="block whitespace-pre-wrap [overflow-wrap:anywhere]" style:padding-left="2ch" style:text-indent="-2ch">{#each ln as part, j (j)}<span class={COLORS[part.k]}>{part.text}</span>{/each}</span>{/each}</pre>
              <p class="m-0 flex items-start gap-2 border-t border-line px-4 py-2.5 text-caption text-fg-muted">
                <Icon name="info" size={15} class="mt-px shrink-0" />{t('vf.cssNote')}
              </p>
            </section>
          </div>

          <!-- Réglages de l'aperçu, adaptés à la police sélectionnée -->
          <section
            id="ctl-panel-{id}"
            aria-labelledby="ctl-{id}"
            class="bg-card shadow-card min-w-0 flex-col gap-4 rounded-card border border-line p-card {workspace.panelOpen ? 'flex' : 'hidden @min-[860px]:flex'}"
          >
            <!-- Réinitialiser : icône seule (nom accessible et info-bulle), pour garder le titre sur une ligne dans les trois langues. -->
            <div class="-my-1 flex items-center justify-between gap-2">
              <h2 id="ctl-{id}" class="m-0 font-display text-heading font-semibold text-fg">{t('vf.controls')}</h2>
              <Button variant="ghost" size="sm" icon="replay" labelClass="sr-only" class="-mr-2 w-8 shrink-0 px-0" title={t('vf.resetHint')} onclick={() => workspace.reset(font?.id)}>{t('vf.resetHint')}</Button>
            </div>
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
                      class="h-8 cursor-pointer accent-[var(--ftn-accent)]"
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
                      <button type="button" aria-pressed={on} onclick={() => font && (workspace.positions[font.id] = { ...inst.coords })} class="choice min-h-8 px-2.5 text-small whitespace-nowrap {on ? 'font-semibold' : 'font-medium'}">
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
                    class="h-9 min-w-0 flex-1 cursor-pointer accent-[var(--ftn-accent)]"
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
                class="h-9 cursor-pointer accent-[var(--ftn-accent)]"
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
                class="h-9 cursor-pointer accent-[var(--ftn-accent)]"
              />
            </div>

            <div class="flex flex-col gap-1.5">
              <span id="bg-{id}" class="text-small font-medium text-fg">{t('vf.background')}</span>
              <div role="radiogroup" aria-labelledby="bg-{id}" class="grid grid-cols-3 gap-1">
                {#each backgrounds as b (b.key)}
                  <button type="button" role="radio" aria-checked={workspace.bg === b.key} onclick={() => (workspace.bg = b.key)} class="choice min-h-8 justify-center px-2 text-small {workspace.bg === b.key ? 'font-semibold' : 'font-medium'}">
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
            <span class="truncate text-caption text-fg-muted" title={chosenExport.sub}>{chosenExport.sub}</span>
          </div>
          <Button variant="primary" size="lg" icon="plus" onclick={addToConversion}>{t('vf.cta')}</Button>
        {:else}
          <p class="m-0 min-w-[220px] flex-1 text-small text-fg-muted">{t('vf.staticExport')}</p>
          <Button icon="convert" onclick={() => actions.navigate('conversion')}>{t('vf.goConvert')}</Button>
        {/if}
      </div>
    </footer>
  {/if}
</div>
