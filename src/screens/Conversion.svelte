<script lang="ts">
  import Icon from '../components/Icon.svelte';
  import Button from '../components/Button.svelte';
  import Tabs from '../components/Tabs.svelte';
  import { actions } from '../lib/actions.svelte';
  import Select from '../components/Select.svelte';
  import Toggle from '../components/Toggle.svelte';
  import InfoTip from '../components/InfoTip.svelte';
  import Toast from '../components/Toast.svelte';
  import Specimen from '../components/Specimen.svelte';
  import { t, fmt } from '../lib/i18n/index.svelte';
  import { session, FONT_DISPLAYS, styleKey, styleName, resultSummary, type FontItem, type MergeGroup, type Subset } from '../lib/state/session.svelte';
  import { ui } from '../lib/state/ui.svelte';
  import { engine } from '../lib/engine/client.svelte';
  import type { Format } from '../lib/engine/types';
  import { filesFromBrowser, isTauri, pickFolder, FONT_EXTENSIONS } from '../lib/platform';
  import { fontUrl, normalizeUrlPrefix, type UrlPrefixError } from '../lib/css';

  const id = $props.id();
  let htmlDrag = $state(false);
  let tab = $state<'preview' | 'details' | 'glyphs'>('preview');
  let expanded = $state(false);
  let mergeHelp = $state(false);

  // Destination : affiche le sous-dossier réel de la prochaine conversion (polices, dossier, fin de conversion).
  $effect(() => {
    void session.folderLabel;
    void session.dest;
    void session.phase;
    void session.results;
    void session.refreshNextFolder();
  });

  const sel = $derived(session.selected);
  const dragging = $derived(ui.dragging || htmlDrag);
  const count = $derived(session.ready.length);
  const formats: { id: Format; label: string }[] = [
    { id: 'woff2', label: 'WOFF2' },
    { id: 'woff', label: 'WOFF' },
    { id: 'ttf', label: 'TTF' },
    { id: 'otf', label: 'OTF' },
    { id: 'eot', label: 'EOT' },
  ];

  // Ajout de polices : même action que le menu Fichier et Cmd/Ctrl+O.
  const browse = () => actions.addFonts();

  async function onHtmlDrop(e: DragEvent) {
    e.preventDefault();
    htmlDrag = false;
    if (!isTauri && e.dataTransfer?.files.length) await session.addFiles(await filesFromBrowser(e.dataTransfer.files));
  }

  async function chooseDest() {
    const dir = await pickFolder(t('conv.destChoose'), session.dest);
    if (dir) {
      session.dest = dir;
      session.saveOptions();
    }
  }

  function meta(item: FontItem) {
    const info = item.info!;
    const parts = [info.variable ? t('conv.variable') : t('conv.static')];
    if (info.variable) parts.push(t('conv.axes', { count: info.axes.length }));
    parts.push(fmt.size(item.size));
    const spec = item.exportSpec;
    if (spec.kind === 'instance') parts.push(spec.instance.name || t('conv.static'));
    if (spec.kind === 'all') parts.push(t('vf.exportAllSub', { count: info.instances.length }));
    if (session.mergeOf(item.id)) parts.push(t('merge.inList'));
    return parts.join(' · ');
  }

  // Fusion de graisses statiques en police variable
  function mergeRange(g: MergeGroup) {
    return (g.check?.axes ?? []).map((a) => t(a.tag === 'wght' ? 'merge.rangeWeight' : 'merge.rangeWidth', { min: fmt.num(a.min), max: fmt.num(a.max) })).join(', ');
  }
  function mergeStyles(g: MergeGroup) {
    return g.ids.map((i) => session.items.find((x) => x.id === i)?.info?.style).filter(Boolean).join(' · ');
  }
  /** Quelques caractères en cause, lisibles (sans accents seuls ni espaces). */
  function shownChars(chars = '') {
    const list = [...chars].filter((c) => !/[\p{M}\p{Z}\p{C}]/u.test(c));
    return list.length ? ` (${list.slice(0, 8).join(' ')}${list.length > 8 ? ' …' : ''})` : '';
  }
  function mergeRefusal(g: MergeGroup) {
    const c = g.check ?? {};
    if (c.error === 'mergeIncompatible') return t('merge.errIncompatible', { count: c.count ?? 0, chars: shownChars(c.chars) });
    if (c.error === 'mergeGlyphSet') return t('merge.errGlyphSet', { count: c.count ?? 0 });
    if (c.error === 'mergeSameStyle') return t('merge.errSameStyle', { files: fmt.list(c.files ?? []), weight: c.weight ?? '' });
    if (c.error === 'mergeMixed') return t('merge.errMixed');
    return t('merge.errOther');
  }

  // Pendant une conversion, les options et les actions qui la modifieraient sont désactivées (paramètres figés au lancement).
  const running = $derived(session.phase === 'running');

  // Chemin CSS des polices : saisie libre, validée à la frappe, enregistrée à la validation (Entrée ou sortie du champ).
  // Une valeur refusée n'est jamais enregistrée : le champ reprend la valeur en vigueur et l'explique.
  let prefixDraft = $state(session.urlPrefix);
  let prefixErr = $state<UrlPrefixError | null>(null);
  let prefixKept = $state(false);
  $effect(() => {
    prefixDraft = session.urlPrefix; // réinitialisation des options, réglages chargés
    prefixErr = null;
    prefixKept = false;
  });
  function prefixInput(v: string) {
    prefixDraft = v;
    const r = normalizeUrlPrefix(v);
    prefixErr = 'error' in r ? r.error : null;
    prefixKept = false;
  }
  function prefixCommit() {
    const r = normalizeUrlPrefix(prefixDraft);
    if ('value' in r) {
      session.urlPrefix = r.value;
      session.saveOptions();
      prefixDraft = r.value;
      prefixErr = null;
      prefixKept = false;
    } else {
      prefixErr = r.error;
      prefixKept = true;
      prefixDraft = session.urlPrefix;
    }
  }
  // Aperçu discret : première police de la liste, premier format choisi.
  const prefixSample = $derived.by(() => {
    const r = normalizeUrlPrefix(prefixDraft);
    const first = session.ready[0];
    const stem = first ? first.fileName.replace(/\.[^.]+$/, '') : t('conv.cssPathSampleName');
    return fontUrl('value' in r ? r.value : session.urlPrefix, `${stem}.${session.chosenFormats[0] ?? 'woff2'}`);
  });

  // font-display : le mot-clé CSS comme libellé, son effet en aide.
  const displayOptions = $derived(FONT_DISPLAYS.map((k) => ({ id: k, label: k, hint: t('conv.display.' + k) })));
  const subsetOptions = $derived(
    (['full', 'latin', 'latinExt', 'custom'] as Subset[]).map((k) => ({ id: k, label: t('conv.subset.' + k), hint: t('conv.subsetHint.' + k) })),
  );

  const details = $derived.by(() => {
    const info = sel?.info;
    if (!sel || !info) return [];
    return [
      [t('conv.details.family'), info.family || '—'],
      [t('conv.details.style'), info.style || '—'],
      [t('conv.details.format'), `${info.sourceFormat} · ${info.outlines}`],
      [t('conv.details.glyphs'), fmt.num(info.glyphs)],
      [t('conv.details.axes'), info.variable ? info.axes.map((a) => a.tag).join(', ') : t('conv.static')],
      [t('conv.details.instances'), info.instances.length ? fmt.num(info.instances.length) : '—'],
      [t('conv.details.size'), fmt.size(sel.size)],
      [t('conv.details.version'), info.version.replace(/^Version\s*/i, '') || '—'],
    ];
  });

  const toast = $derived.by(() => {
    const tt = session.toast;
    if (!tt) return null;
    // Fin de conversion réussie : la barre d'action affiche déjà ce bilan, sans masquer les réglages.
    if (tt.kind === 'done') return null;
    if (tt.kind === 'error') return { title: t('toast.errorTitle'), body: t('conv.failedCount', { count: tt.failed ?? 0 }), tone: 'warning' as const };
    if (tt.kind === 'added') return { title: t('toast.addedTitle', { count: tt.count }), body: t('toast.addedBody'), tone: 'success' as const };
    if (tt.kind === 'updating') return { title: t('upd.convBlockedTitle'), body: t('upd.convBlockedBody'), tone: 'warning' as const };
    return { title: t('conv.cancelled'), body: '', tone: 'neutral' as const };
  });

  const tabs = $derived([
    { key: 'preview' as const, label: t('conv.tabPreview') },
    { key: 'details' as const, label: t('conv.tabDetails') },
    { key: 'glyphs' as const, label: t('conv.tabGlyphs') },
  ]);

  // Barre d'action : résumé de ce qui sera produit, toujours visible sous la zone qui défile.
  const chosenFormats = $derived(formats.filter((f) => session.formats[f.id]).map((f) => f.label));
  const summaryMain = $derived(`${t('conv.barFonts', { count })} · ${fmt.list(chosenFormats)}`);
  const summaryMore = $derived(
    [
      t('conv.subset.' + session.subset).replace(/…$/, ''),
      session.css ? t('conv.barCss') : '',
      session.nextFolder ? `${session.displayDest}/${session.nextFolder}` : session.displayDest,
    ]
      .filter(Boolean)
      .join(' · '),
  );
  const done = $derived.by(() => {
    if (!session.results) return null;
    const sum = resultSummary(session.results);
    const total = t('res.total', { count: sum.files, size: fmt.size(sum.total) });
    return sum.gain !== null ? t('toast.doneBody', { pct: fmt.pct(sum.gain), total }) : total;
  });
</script>

<!-- Écran Conversion : la zone de travail défile, la barre d'action reste ancrée en bas sans recouvrir le contenu. -->
<div class="flex h-full min-h-0 flex-col">
  <div class="min-h-0 flex-1 overflow-y-auto">
    <div class="@container mx-auto w-full max-w-[1240px] px-page pt-6 pb-8">
      <header class="flex flex-col gap-1.5">
        <h1 class="m-0 font-display text-display font-semibold text-fg">{t('conv.title')}</h1>
        <p class="m-0 text-body text-fg-muted">{t('conv.subtitle')}</p>
      </header>

      <!-- Fenêtre large : sources et aperçu à gauche, réglages à droite (la place restante va sous l'aperçu).
           Fenêtre étroite : une seule colonne, dans l'ordre d'usage et de lecture (sources, réglages, aperçu). -->
      <div class="mt-5 grid grid-cols-1 items-start gap-4 @min-[860px]:grid-cols-[minmax(0,1fr)_minmax(320px,372px)] @min-[860px]:grid-rows-[auto_1fr] @min-[860px]:gap-5">
        <!-- Sources : dépôt et liste -->
        <section class="flex min-w-0 flex-col gap-3 @min-[860px]:col-start-1 @min-[860px]:row-start-1">
          <section
            aria-label={t('conv.dropAria')}
            ondragover={(e) => {
              e.preventDefault();
              htmlDrag = true;
            }}
            ondragleave={() => (htmlDrag = false)}
            ondrop={onHtmlDrop}
            class="rounded-card border border-dashed transition-colors duration-150 ease-standard {dragging ? 'border-accent bg-selected-soft' : 'border-accent-line bg-sunken'} {session.items.length
              ? 'flex flex-wrap items-center gap-x-3 gap-y-2 py-2.5 pr-2.5 pl-4'
              : 'flex flex-col items-center justify-center gap-2 px-5 pt-7 pb-6'}"
          >
            {#if session.items.length}
              <Icon name="cloudUp" size={22} stroke={1.4} class="text-accent-text" />
              <span class="min-w-0 flex-1 text-body text-fg-muted">{dragging ? t('conv.dropRelease', { count: ui.dragCount }) : t('conv.dropMore')}</span>
              <Button size="sm" icon="folder" onclick={browse}>{t('conv.browse')}</Button>
            {:else}
              <Icon name="cloudUp" size={44} stroke={1.2} class="text-accent-text" />
              <span class="text-center font-display text-title font-semibold text-fg">{dragging ? t('conv.dropRelease', { count: ui.dragCount }) : t('conv.dropTitle')}</span>
              <span class="text-center text-small text-fg-muted">{t('conv.dropFormats')}</span>
              <Button variant="primary" icon="folder" class="mt-2" onclick={browse}>{t('conv.browse')}</Button>
            {/if}
            <input
              data-font-input
              type="file"
              multiple
              accept={FONT_EXTENSIONS.map((e) => '.' + e).join(',')}
              class="sr-only"
              tabindex="-1"
              aria-hidden="true"
              onchange={async (e) => {
                const input = e.currentTarget as HTMLInputElement;
                if (input.files?.length) await session.addFiles(await filesFromBrowser(input.files));
                input.value = '';
              }}
            />
          </section>

          {#if session.items.length}
            <div class="bg-card shadow-card overflow-hidden rounded-card border border-line">
              <div class="flex flex-wrap items-center justify-between gap-x-3 gap-y-1 border-b border-line py-1.5 pr-1.5 pl-4">
                <span class="text-small text-fg-muted">{t('conv.listSummary', { count, size: fmt.size(session.totalSize) })}</span>
                {#if session.phase !== 'done'}
                  <Button variant="ghost" size="sm" icon="trash" disabled={running} onclick={() => session.clear()}>{t('conv.clearAll')}</Button>
                {/if}
              </div>
              <ul class="m-0 list-none p-0">
                {#each session.items as item (item.id)}
                  {@const isSel = sel?.id === item.id}
                  {@const run = item.run}
                  <li class="relative flex items-center gap-2.5 border-t border-line py-2 pr-1.5 pl-4 transition-colors duration-150 ease-standard first:border-t-0 {isSel ? 'bg-selected-soft' : 'hover:bg-hover'}">
                    {#if isSel}<span aria-hidden="true" class="absolute inset-y-2 left-0 w-[3px] rounded-r-full bg-accent"></span>{/if}
                    <button type="button" aria-pressed={isSel} onclick={() => (session.selectedId = item.id)} class="flex min-w-0 flex-1 items-center gap-3 rounded-chip text-left">
                      <span
                        aria-hidden="true"
                        class="flex size-10 shrink-0 items-center justify-center rounded-chip border bg-elevated text-[18px] text-fg {item.status === 'error' || run?.state === 'failed' ? 'border-error-line' : 'border-line'}"
                        style:font-family={item.previewFamily ?? 'inherit'}>Aa</span
                      >
                      <span class="flex min-w-0 flex-col gap-0.5">
                        <span class="text-body font-semibold [overflow-wrap:anywhere] text-fg">{item.fileName}</span>
                        {#if item.status === 'analysing'}
                          <span class="text-small text-fg-subtle">{t('conv.analysing')}</span>
                        {:else if item.status === 'error' || run?.state === 'failed'}
                          <span class="inline-flex items-center gap-1.5 text-small text-error">
                            <Icon name="alert" size={15} stroke={1.6} />
                            {t(item.error ?? run?.error ?? 'conv.errorConvert')}
                          </span>
                        {:else}
                          <span class="text-small text-fg-muted">{meta(item)}</span>
                        {/if}
                      </span>
                    </button>
                    {#if run?.state === 'waiting'}
                      <span class="shrink-0 text-small whitespace-nowrap text-fg-subtle">{t('conv.waiting')}</span>
                    {:else if run?.state === 'running'}
                      <span class="flex shrink-0 flex-col items-end gap-1.5">
                        <span class="text-small whitespace-nowrap text-fg-muted tabular-nums">{t('conv.converting', { pct: fmt.pct(run.progress).replace('+', '') })}</span>
                        <span class="h-[3px] w-24 overflow-hidden rounded-full bg-line"><span class="bg-progress block h-full transition-[width] duration-150" style:width="{run.progress * 100}%"></span></span>
                      </span>
                    {:else if run?.state === 'done'}
                      <!-- Coche : police convertie. Teinte de succès pour une vraie réduction du poids seulement, comme
                           le bilan et l'écran Résultats ; neutre pour un écart nul (« 0 % ») ou une hausse. -->
                      {@const lighter = run.merged || run.gain === undefined || run.gain < -0.005}
                      <span title={t('conv.converted')} class="inline-flex shrink-0 items-center gap-[5px] rounded-md px-2 py-[3px] text-small font-semibold whitespace-nowrap tabular-nums {lighter ? 'bg-success-soft text-success' : 'bg-fill text-fg-muted'}">
                        <Icon name="check" size={14} />
                        {run.merged ? t('merge.badgeDone') : run.gain !== undefined ? fmt.pct(run.gain) : t('res.filesCount', { count: run.files ?? 0 })}
                      </span>
                    {/if}
                    <button
                      type="button"
                      onclick={() => session.remove(item.id)}
                      disabled={session.phase === 'running'}
                      aria-label={t('conv.remove', { name: item.fileName })}
                      title={t('conv.remove', { name: item.fileName })}
                      class="flex size-8 shrink-0 items-center justify-center rounded-chip text-fg-muted transition-colors duration-150 hover:bg-fill hover:text-fg disabled:opacity-40"
                    >
                      <Icon name="close" size={16} stroke={1.6} />
                    </button>
                  </li>
                {/each}
              </ul>
            </div>
          {/if}
          {#if engine.state === 'loading' && session.items.some((i) => i.status === 'analysing')}
            <p class="m-0 flex items-center gap-2 text-small text-fg-muted" role="status">
              <span class="size-3.5 animate-spin rounded-full border-2 border-track border-t-accent" aria-hidden="true"></span>
              {t('conv.engineLoading')}
            </p>
          {:else if engine.state === 'error'}
            <p class="m-0 flex items-center gap-2 text-small text-error" role="alert" title={engine.detail}><Icon name="alert" size={16} />{t('conv.errorEngine')}</p>
          {/if}
        </section>

        <!-- Réglages : fusion, styles, formats, options -->
        <section class="@container/opts bg-card shadow-card flex min-w-0 flex-col gap-4 rounded-card border border-line p-card @min-[860px]:col-start-2 @min-[860px]:row-span-2 @min-[860px]:row-start-1">
          {#if session.merges.length}
            <div class="flex flex-wrap items-center gap-x-2 gap-y-1">
              <Icon name="merge" size={18} class="text-fg-muted" />
              <h2 class="m-0 flex-1 font-display text-heading font-semibold text-fg">{t('merge.title')}</h2>
              <button
                type="button"
                aria-expanded={mergeHelp}
                aria-controls="mh-{id}"
                onclick={() => (mergeHelp = !mergeHelp)}
                class="inline-flex min-h-8 items-center gap-1.5 rounded-chip px-2 text-small font-medium whitespace-nowrap text-accent-text transition-colors duration-150 hover:bg-fill"
              >
                <Icon name="info" size={16} />
                {t('merge.howTitle')}
              </button>
            </div>
            <p class="m-0 -mt-2 text-small text-fg-muted">{t('merge.intro')}</p>
            {#if mergeHelp}
              <div id="mh-{id}" class="flex flex-col gap-2 rounded-control bg-sunken px-3.5 py-3 text-small text-fg-muted">
                <p class="m-0">{t('merge.how1')}</p>
                <p class="m-0">{t('merge.how2')}</p>
                <p class="m-0 font-semibold text-fg">{t('merge.limitsTitle')}</p>
                <ul class="m-0 flex list-disc flex-col gap-1 pl-5">
                  {#each ['limit1', 'limit2', 'limit3', 'limit4', 'limit5'] as k (k)}
                    <li>{t('merge.' + k)}</li>
                  {/each}
                </ul>
              </div>
            {/if}
            {#each session.merges as g, gi (g.key)}
              {@const label = g.family + (g.italic ? ' Italic' : '')}
              <div class="flex flex-col gap-2 rounded-control px-3.5 py-3 transition-colors duration-150 {g.enabled ? 'bg-selected shadow-[inset_0_0_0_1px_var(--ftn-accent-line)]' : 'bg-sunken shadow-[inset_0_0_0_1px_var(--ftn-border)]'}">
                <div class="flex items-center gap-3">
                  <span class="flex min-w-0 flex-1 flex-col gap-0.5">
                    <span id="mg-{id}-{gi}" class="text-body font-semibold [overflow-wrap:anywhere] text-fg">{t('merge.group', { family: label, count: g.ids.length })}</span>
                    <span class="text-small [overflow-wrap:anywhere] text-fg-muted">{mergeStyles(g)}</span>
                  </span>
                  <Toggle checked={g.enabled} disabled={g.status !== 'ok' || session.phase === 'running'} label={t('merge.toggleAria', { family: label })} onchange={(v) => session.setMerge(g.key, v)} />
                </div>
                {#if g.status === 'checking'}
                  <p class="m-0 flex items-center gap-2 text-small text-fg-muted" role="status">
                    <span class="size-3.5 shrink-0 animate-spin rounded-full border-2 border-track border-t-accent" aria-hidden="true"></span>
                    {t('merge.checking')}
                  </p>
                {:else if g.status === 'ok'}
                  <p class="m-0 flex items-start gap-2 text-small text-fg-muted">
                    <Icon name="checkCircle" size={17} class="text-success" />
                    {t(g.enabled ? 'merge.okOn' : 'merge.ok', { count: g.ids.length, range: mergeRange(g) })}
                  </p>
                {:else}
                  <p class="m-0 flex items-start gap-2 rounded-chip bg-warning-soft px-2.5 py-2 text-small text-warning">
                    <Icon name="alert" size={17} stroke={1.6} />
                    <span>{mergeRefusal(g)} {t('merge.separately')}</span>
                  </p>
                {/if}
              </div>
            {/each}
            <div class="h-px bg-line"></div>
          {/if}
          {#if session.variableItems.length}
            {@const choices = session.styleChoices}
            {@const withItalic = choices.some((c) => c.italic)}
            <div class="flex items-center gap-2">
              <Icon name="variables" size={18} class="text-fg-muted" />
              <h2 id="sty-{id}" class="m-0 flex-1 font-display text-heading font-semibold text-fg">{t('conv.stylesTitle')}</h2>
              <InfoTip topic={t('conv.stylesTitle')} text={t('conv.stylesInfo')} />
            </div>
            <div role="group" aria-labelledby="sty-{id}" class="-mt-1 grid gap-1.5 {withItalic ? 'grid-cols-2' : 'grid-cols-2 @min-[420px]/opts:grid-cols-3'}">
              {#snippet chip(key: string, label: string, sub: string, wide = false)}
                {@const on = session.styles.includes(key)}
                <button type="button" aria-pressed={on} disabled={running} onclick={() => session.toggleStyle(key)} class="choice min-h-9 gap-1.5 px-2 text-left {wide ? 'col-span-full' : ''}">
                  <span class="flex size-4 shrink-0 items-center justify-center">{#if on}<Icon name="check" size={15} />{/if}</span>
                  <span class="min-w-0 flex-1 truncate text-small font-semibold">{label}</span>
                  <span class="shrink-0 text-caption whitespace-nowrap text-fg-muted tabular-nums">{sub}</span>
                </button>
              {/snippet}
              {@render chip('variable', t('conv.styleVariable'), t('conv.styleVariableSub'), true)}
              {#each choices as c (c.weight)}
                {#if c.upright}
                  {@render chip(styleKey(c.weight, false), styleName(c.weight, false), String(c.weight))}
                {:else if withItalic}
                  <span></span>
                {/if}
                {#if c.italic}
                  {@render chip(styleKey(c.weight, true), styleName(c.weight, true), String(c.weight))}
                {:else if withItalic}
                  <span></span>
                {/if}
              {/each}
            </div>
            <div class="h-px bg-line"></div>
          {/if}
          <div class="flex items-center gap-2">
            <Icon name="layers" size={18} class="text-fg-muted" />
            <h2 class="m-0 font-display text-heading font-semibold text-fg">{t('conv.formatsTitle')}</h2>
          </div>
          <div role="group" aria-label={t('conv.formatsTitle')} class="-mt-1 grid grid-cols-3 gap-1.5">
            {#each formats as f (f.id)}
              {@const on = session.formats[f.id]}
              <button type="button" aria-pressed={on} disabled={running} onclick={() => session.toggleFormat(f.id)} class="choice min-h-10 justify-center gap-1.5 px-2 text-body font-semibold whitespace-nowrap">
                {#if on}<Icon name="check" size={15} />{/if}
                {f.label}
              </button>
            {/each}
          </div>
          {#if session.formats.eot}
            <p class="m-0 -mt-1 flex items-center gap-2 rounded-chip bg-warning-soft px-2.5 py-2 text-small text-warning">
              <Icon name="alert" size={16} stroke={1.6} />
              {t('conv.eotWarning')}
            </p>
          {/if}

          <div class="h-px bg-line"></div>

          <div class="flex items-center gap-2">
            <Icon name="variables" size={18} class="text-fg-muted" />
            <h2 class="m-0 font-display text-heading font-semibold text-fg">{t('conv.optionsTitle')}</h2>
          </div>
          <div class="-mt-1 flex flex-col gap-3">
            <div class="flex flex-col gap-1.5">
              <div class="flex items-center gap-2">
                <span id="sub-{id}" class="min-w-0 flex-1 text-body text-fg-muted">{t('conv.optSubset')}</span>
                <InfoTip topic={t('conv.optSubset')} text={t('conv.optSubsetInfo')} />
              </div>
              <Select
                value={session.subset}
                options={subsetOptions}
                labelledby="sub-{id}"
                menuWidth="w-full"
                disabled={running}
                onchange={(v) => {
                  session.subset = v;
                  session.saveOptions();
                }}
              />
            </div>
            {#if session.subset === 'custom'}
              <label class="flex flex-col gap-1.5">
                <span class="text-small text-fg-muted">{t('conv.customLabel')}</span>
                <input
                  type="text"
                  bind:value={session.customText}
                  disabled={running}
                  onchange={() => session.saveOptions()}
                  placeholder={t('conv.customPlaceholder')}
                  class="min-h-10 rounded-control border border-field-line bg-elevated px-3 font-mono text-body text-fg transition-colors duration-150 placeholder:font-sans placeholder:text-fg-subtle enabled:hover:border-fg-muted disabled:cursor-not-allowed disabled:opacity-50"
                />
              </label>
            {/if}
            <div class="flex items-center gap-2">
              <span id="css-{id}" class="min-w-0 flex-1 text-body text-fg-muted">{t('conv.optCss')}</span>
              <Toggle
                checked={session.css}
                labelledby="css-{id}"
                disabled={running}
                onchange={(v) => {
                  session.css = v;
                  session.saveOptions();
                }}
              />
              <InfoTip topic={t('conv.optCss')} text={t('conv.optCssInfo')} />
            </div>
            {#if session.css}
              <div class="flex flex-col gap-1.5">
                <div class="flex items-center gap-2">
                  <span id="disp-{id}" class="min-w-0 flex-1 text-body text-fg-muted">{t('conv.optDisplay')}</span>
                  <InfoTip topic={t('conv.optDisplay')} text={t('conv.optDisplayInfo')} />
                </div>
                <Select
                  value={session.fontDisplay}
                  options={displayOptions}
                  labelledby="disp-{id}"
                  menuWidth="w-full"
                  disabled={running}
                  onchange={(v) => {
                    session.fontDisplay = v;
                    session.saveOptions();
                  }}
                />
              </div>
              <div class="flex flex-col gap-1.5">
                <div class="flex items-center gap-2">
                  <label for="cssp-{id}" class="min-w-0 flex-1 text-body text-fg-muted">{t('conv.optCssPath')}</label>
                  <InfoTip topic={t('conv.optCssPath')} text={t('conv.optCssPathInfo')} />
                </div>
                <input
                  id="cssp-{id}"
                  type="text"
                  value={prefixDraft}
                  disabled={running}
                  spellcheck="false"
                  autocomplete="off"
                  placeholder="./"
                  aria-invalid={prefixErr && !prefixKept ? 'true' : undefined}
                  aria-describedby="csspm-{id}"
                  oninput={(e) => prefixInput((e.currentTarget as HTMLInputElement).value)}
                  onchange={prefixCommit}
                  onkeydown={(e) => e.key === 'Enter' && prefixCommit()}
                  class="min-h-10 rounded-control border bg-elevated px-3 font-mono text-body text-fg transition-colors duration-150 placeholder:text-fg-subtle disabled:cursor-not-allowed disabled:opacity-50 {prefixErr && !prefixKept ? 'border-error' : 'border-field-line enabled:hover:border-fg-muted'}"
                />
                <p id="csspm-{id}" aria-live="polite" class="m-0 text-caption [overflow-wrap:anywhere] {prefixErr ? 'text-error' : 'text-fg-muted'}">
                  {#if prefixErr}
                    {t('conv.cssPathErr.' + prefixErr)}{#if prefixKept}{' '}{t('conv.cssPathKept', { value: session.urlPrefix })}{/if}
                  {:else}
                    {t('conv.cssPathExample')} <span class="font-mono">{prefixSample}</span>
                  {/if}
                </p>
              </div>
            {/if}
            <div class="flex flex-col gap-1.5">
              <div class="flex items-center gap-2">
                <span id="dest-{id}" class="min-w-0 flex-1 text-body text-fg-muted">{t('conv.optDest')}</span>
                <InfoTip topic={t('conv.optDest')} text={t('conv.optDestInfo')} />
              </div>
              <button
                type="button"
                aria-labelledby="dest-{id} destv-{id}"
                disabled={running}
                onclick={chooseDest}
                title={session.nextFolder ? `${session.displayDest}/${session.nextFolder} — ${t('conv.destChoose')}` : t('conv.destChoose')}
                class="flex min-h-10 w-full items-center gap-2 rounded-control border border-control-line bg-elevated px-3 text-left text-body text-fg transition-colors duration-150 enabled:hover:border-line-strong disabled:cursor-not-allowed disabled:opacity-50"
              >
                <Icon name="folder" size={17} class="text-fg-muted" />
                <span id="destv-{id}" class="flex min-w-0 flex-1">
                  {#if session.nextFolder}
                    <span class="min-w-0 shrink truncate text-fg-muted">{session.displayDest}/</span>
                    <span class="min-w-0 shrink-[0.2] truncate font-semibold">{session.nextFolder}</span>
                  {:else}
                    <span class="min-w-0 truncate">{session.displayDest}</span>
                  {/if}
                </span>
              </button>
            </div>
            <div class="-mb-1 flex justify-end">
              <Button variant="ghost" size="sm" icon="replay" class="-mr-2" disabled={running || session.optionsAreDefault} title={t('conv.resetOptionsHint')} onclick={() => session.resetOptions()}>
                {t('conv.resetOptions')}
              </Button>
            </div>
          </div>
        </section>

        <!-- Aperçu de la police choisie, sous la liste -->
        <section class="min-w-0 overflow-hidden rounded-card border border-line bg-sunken @min-[860px]:col-start-1 @min-[860px]:row-start-2">
          <div class="flex items-center gap-1 border-b border-line pt-1.5 pr-1.5 pl-2">
            <Tabs {tabs} bind:value={tab} id="prev-{id}" label={t('conv.previewTabs')} class="flex-1" />
            <button
              type="button"
              onclick={() => (expanded = !expanded)}
              aria-pressed={expanded}
              aria-label={t('conv.expand')}
              title={t('conv.expand')}
              class="mb-1.5 flex size-8 shrink-0 items-center justify-center rounded-chip text-fg-muted transition-colors duration-150 hover:bg-fill hover:text-fg"
            >
              <Icon name="expand" size={18} />
            </button>
          </div>
          <div role="tabpanel" id="prev-{id}-panel" aria-labelledby="prev-{id}-tab-{tab}" class="flex items-center justify-center px-2.5 py-2 {expanded ? 'min-h-[440px]' : 'min-h-[240px]'}">
            {#if tab === 'preview'}
              <Specimen item={sel} />
            {:else if tab === 'details'}
              {#if sel?.info}
                <div class="flex w-full items-center gap-5 px-2 py-2.5">
                  <span aria-hidden="true" class="shrink-0 text-[84px] leading-none text-specimen" style:font-family={sel.previewFamily ?? 'inherit'}>Ag</span>
                  <dl class="m-0 grid min-w-0 flex-1 grid-cols-2 gap-x-4 gap-y-3">
                    {#each details as [label, value] (label)}
                      <div class="flex flex-col gap-0.5 border-b border-line pb-2">
                        <dt class="text-caption text-fg-subtle">{label}</dt>
                        <dd class="m-0 text-body font-medium [overflow-wrap:anywhere] text-fg tabular-nums">{value}</dd>
                      </div>
                    {/each}
                  </dl>
                </div>
              {:else}
                <p class="text-fg-muted">{t('conv.emptyList')}</p>
              {/if}
            {:else if sel?.info}
              <div class="flex w-full flex-col gap-2.5 px-1.5 py-2">
                <div aria-hidden="true" class="grid grid-cols-[repeat(auto-fill,minmax(34px,1fr))] gap-1">
                  {#each sel.info.sample.slice(0, expanded ? 96 : 48) as ch, i (i)}
                    <span class="flex h-[34px] items-center justify-center rounded-md bg-surface text-[19px] text-specimen" style:font-family={sel.previewFamily ?? 'inherit'}>{ch}</span>
                  {/each}
                </div>
                <span class="text-caption text-fg-subtle">{t('conv.glyphsNote')}</span>
              </div>
            {:else}
              <p class="text-fg-muted">{t('conv.emptyList')}</p>
            {/if}
          </div>
        </section>
      </div>
    </div>
  </div>

  <!-- Barre d'action ancrée : hors de la zone qui défile, elle ne recouvre jamais le contenu. -->
  <footer aria-label={t('conv.actionsAria')} class="@container/bar relative shrink-0 border-t border-line bg-app">
    {#if toast}
      <div class="absolute right-page bottom-[calc(100%+12px)] z-50 max-w-[calc(100%-3rem)]">
        <Toast title={toast.title} body={toast.body} tone={toast.tone} onclose={() => (session.toast = null)} />
      </div>
    {/if}
    <div class="mx-auto flex min-h-[70px] w-full max-w-[1240px] flex-wrap items-center gap-x-4 gap-y-2.5 px-page py-3">
      {#if session.phase === 'running'}
        <div role="status" class="flex min-w-[220px] flex-1 flex-col gap-2">
          <span class="text-body font-medium text-fg tabular-nums">{t('conv.running', { done: fmt.num(Math.min(session.progress.total, session.progress.done + 1)), total: fmt.num(session.progress.total) })}</span>
          <span class="h-1 overflow-hidden rounded-full bg-line">
            <span class="bg-progress block h-full transition-[width] duration-200 ease-standard" style:width="{(session.progress.done / Math.max(1, session.progress.total)) * 100}%"></span>
          </span>
        </div>
        <Button onclick={() => session.cancel()}>{t('conv.cancel')}</Button>
      {:else if session.phase === 'done'}
        <!-- Fenêtre étroite : le bilan peut passer sur deux lignes et les deux actions secondaires gardent leur icône seule
             (libellé lu par les lecteurs d'écran, info-bulle au survol) : la barre tient sur une rangée. -->
        <div class="flex min-w-[200px] flex-1 flex-col">
          <span class="text-body font-semibold text-fg">{t('toast.doneTitle', { count: session.results?.sources.length ?? 0 })}</span>
          {#if done}<span class="text-small text-fg-muted tabular-nums">{done}</span>{/if}
        </div>
        <div class="flex items-center justify-end gap-2">
          <Button variant="ghost" icon="replay" title="{t('conv.replay')}. {t('conv.replayHint')}" labelClass="@max-[880px]/bar:sr-only" onclick={() => session.replay()}>{t('conv.replay')}</Button>
          <Button icon="plus" title="{t('top.newSession')}. {t('conv.newHint')}" labelClass="@max-[880px]/bar:sr-only" onclick={() => session.newSession()}>{t('top.newSession')}</Button>
          <Button
            variant="primary"
            size="lg"
            iconEnd="arrowRight"
            onclick={() => {
              session.unseen = false;
              ui.go('results');
            }}>{t('conv.viewResults')}</Button
          >
        </div>
      {:else}
        <div class="flex min-w-[200px] flex-1 flex-col">
          {#if count}
            <span class="truncate text-body font-semibold text-fg">{summaryMain}</span>
            <span class="truncate text-small text-fg-muted" title={summaryMore}>{summaryMore}</span>
          {:else}
            <span class="text-body text-fg-muted">{t('conv.barEmpty')}</span>
          {/if}
        </div>
        <Button variant="primary" size="lg" icon="convert" disabled={!actions.canConvert} onclick={() => actions.convert()}>
          {count ? t('conv.cta', { count }) : t('conv.convert')}
        </Button>
      {/if}
    </div>
  </footer>
</div>
