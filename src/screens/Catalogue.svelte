<script lang="ts">
  import Icon from '../components/Icon.svelte';
  import Toggle from '../components/Toggle.svelte';
  import Button from '../components/Button.svelte';
  import EmptyState from '../components/EmptyState.svelte';
  import { t, fmt } from '../lib/i18n/index.svelte';
  import { catalog, type Category } from '../lib/state/catalog.svelte';
  import { session } from '../lib/state/session.svelte';
  import { ui } from '../lib/state/ui.svelte';

  const id = $props.id();
  catalog.load();

  const shown = $derived(catalog.filtered.slice(0, catalog.limit));
  const cats: ('all' | Category)[] = ['all', 'sans', 'serif', 'display', 'hand', 'mono'];
  const sample = $derived(t('gf.sample'));

  // Aperçus : la feuille Google Fonts de chaque carte visible, limitée aux lettres affichées.
  const loaded = new Set<string>();
  function preview(node: HTMLElement, family: string) {
    const io = new IntersectionObserver((entries) => {
      if (!entries.some((e) => e.isIntersecting)) return;
      io.disconnect();
      const f = catalog.families.find((x) => x.family === family);
      if (!f) return;
      const href = catalog.previewHref(f, sample);
      if (loaded.has(href)) return;
      loaded.add(href);
      const link = document.createElement('link');
      link.rel = 'stylesheet';
      link.href = href;
      document.head.appendChild(link);
    });
    io.observe(node);
    return { destroy: () => io.disconnect() };
  }

  // Ouvert depuis l'Aperçu avancé : on y revient après le téléchargement. Le filtre « Variables uniquement » reste
  // celui choisi par l'utilisateur (l'Aperçu avancé accepte aussi les polices statiques).
  const forPreview = ui.returnTo === 'variables';

  async function download() {
    const added = await catalog.downloadSelected();
    if (!added.length) return;
    session.toast = { kind: 'added', count: added.length };
    if (forPreview) {
      session.selectedId = added[0];
      ui.go('variables');
    } else {
      ui.go('conversion');
    }
  }

  const selNames = $derived(catalog.selected);
  const downloading = $derived(!!catalog.download && catalog.download.done < catalog.download.total);
</script>

<!-- Écran Google Fonts : le catalogue défile, la barre de sélection reste ancrée en bas sans recouvrir les cartes. -->
<div class="flex h-full min-h-0 flex-col">
  <div class="min-h-0 flex-1 overflow-y-auto">
    <div class="@container mx-auto flex w-full max-w-[1240px] flex-col gap-5 px-page pt-6 pb-8">
      <header class="flex flex-col gap-1.5">
        <h1 class="m-0 font-display text-display font-semibold text-fg">{t('gf.title')}</h1>
        <p class="m-0 text-body text-fg-muted">{t('gf.subtitle')}</p>
      </header>

      <div class="flex flex-col gap-3">
        <div class="flex flex-wrap items-center gap-3">
          <label class="field min-h-11 flex-[1_1_300px]">
            <Icon name="search" size={18} />
            <span class="sr-only">{t('gf.searchLabel')}</span>
            <input type="search" bind:value={catalog.query} placeholder={t('gf.search')} />
          </label>
          <div class="field min-h-11 gap-3 pr-1.5 pl-3.5">
            <span id="var-{id}" class="text-body whitespace-nowrap text-fg">{t('gf.variableOnly')}</span>
            <Toggle checked={catalog.variableOnly} labelledby="var-{id}" onchange={(v) => (catalog.variableOnly = v)} />
          </div>
        </div>
        <div class="flex flex-wrap items-center gap-x-4 gap-y-2">
          <div role="group" aria-label={t('gf.category')} class="flex flex-wrap items-center gap-1.5">
            {#each cats as k (k)}
              <button type="button" aria-pressed={catalog.category === k} onclick={() => (catalog.category = k)} class="choice min-h-9 px-3.5 text-body whitespace-nowrap {catalog.category === k ? 'font-semibold' : 'font-medium'}">
                {t('gf.cats.' + k)}
              </button>
            {/each}
          </div>
          {#if catalog.state === 'ready'}
            <span class="ml-auto text-small text-fg-subtle tabular-nums">{t('gf.count', { count: catalog.filtered.length })}</span>
          {/if}
        </div>
      </div>

      {#if catalog.state === 'loading' || catalog.state === 'idle'}
        <div role="status" class="flex flex-col gap-3">
          <p class="m-0 flex items-center gap-2.5 text-body text-fg-muted">
            <span aria-hidden="true" class="size-4 animate-spin rounded-full border-2 border-line-strong border-t-accent"></span>
            {t('gf.loading')}
          </p>
          <!-- Cartes d'attente : même gabarit que les cartes du catalogue -->
          <div aria-hidden="true" class="grid grid-cols-[repeat(auto-fill,minmax(min(280px,100%),1fr))] gap-3.5">
            {#each { length: 6 } as _, i (i)}
              <div class="flex h-[188px] flex-col gap-2.5 rounded-card border border-line bg-card p-4">
                <span class="h-3.5 w-2/5 rounded-full bg-sunken"></span>
                <span class="h-3 w-1/4 rounded-full bg-sunken"></span>
                <span class="mt-3 h-6 w-4/5 rounded-full bg-sunken"></span>
                <span class="h-6 w-3/5 rounded-full bg-sunken"></span>
              </div>
            {/each}
          </div>
        </div>
      {:else if catalog.state === 'error'}
        <EmptyState icon="alert" title={t('gf.errorTitle')} body={t('gf.errorBody')} dashed={false}>
          <Button icon="replay" onclick={() => catalog.load(true)}>{t('gf.retry')}</Button>
        </EmptyState>
      {:else if catalog.state === 'unavailable'}
        <EmptyState icon="desktop" body={t('gf.desktopOnly')} dashed={false} />
      {:else if shown.length === 0}
        <EmptyState icon="search" title={t('gf.emptyTitle')} body={t('gf.emptyBody')}>
          <Button icon="replay" onclick={() => catalog.resetFilters()}>{t('gf.reset')}</Button>
        </EmptyState>
      {:else}
        <div class="grid grid-cols-[repeat(auto-fill,minmax(min(280px,100%),1fr))] gap-3.5">
          {#each shown as f (f.family)}
            {@const on = catalog.selected.includes(f.family)}
            <article use:preview={f.family} class="flex min-w-0 flex-col rounded-card border transition-colors duration-150 ease-standard {on ? 'border-accent-line bg-selected-soft' : 'bg-card shadow-card border-line'}">
              <div class="flex items-start justify-between gap-3 px-4 pt-3.5">
                <div class="flex min-w-0 flex-col gap-0.5">
                  <h2 class="m-0 truncate text-body font-semibold text-fg" title={f.family}>{f.family}</h2>
                  <span class="text-small text-fg-muted">{[t('gf.cats.' + f.category), t('gf.styles', { count: f.styles })].join(' · ')}</span>
                </div>
                <button
                  type="button"
                  aria-pressed={on}
                  aria-label={t(on ? 'gf.removeFamily' : 'gf.add', { name: f.family })}
                  title={t(on ? 'gf.removeFamily' : 'gf.add', { name: f.family })}
                  onclick={() => catalog.toggle(f.family)}
                  class="choice min-h-8 shrink-0 gap-1.5 px-2.5 text-small font-semibold whitespace-nowrap"
                >
                  <Icon name={on ? 'check' : 'plus'} size={15} />
                  {t(on ? 'gf.added' : 'gf.addShort')}
                </button>
              </div>
              <!-- Aperçu dans la police elle-même : deux lignes entières au plus, jamais coupées en hauteur -->
              <p class="m-0 line-clamp-2 h-[72px] px-4 pt-2.5 text-[24px] leading-[1.27] [overflow-wrap:anywhere] text-specimen" style:font-family="'{f.family}', var(--font-sans)" style:font-weight={f.previewWeight}>
                {sample}
              </p>
              <div class="mt-auto flex min-h-10 flex-wrap items-center gap-x-3 gap-y-1 border-t border-line px-4 py-2 text-caption text-fg-muted">
                {#if f.axes.length}
                  {#each f.axes as a (a.tag)}
                    <span class="font-mono whitespace-nowrap tabular-nums">{a.tag} {fmt.num(a.min)}–{fmt.num(a.max)}</span>
                  {/each}
                {:else}
                  <span>{t('conv.static')}</span>
                {/if}
              </div>
            </article>
          {/each}
        </div>
        {#if catalog.filtered.length > shown.length}
          <Button class="mx-auto" onclick={() => (catalog.limit += 60)}>{t('gf.more')}</Button>
        {/if}
      {/if}
    </div>
  </div>

  <!-- Barre de sélection ancrée : résumé et téléchargement, hors de la zone qui défile. -->
  <footer aria-label={t('gf.selectionAria')} class="shrink-0 border-t border-line bg-app">
    <div class="mx-auto flex min-h-[70px] w-full max-w-[1240px] flex-wrap items-center gap-x-4 gap-y-2.5 px-page py-3">
      <div role="status" class="flex min-w-[200px] flex-1 flex-col">
        <span class="text-body font-semibold text-fg tabular-nums">
          {#if catalog.download}
            {t('gf.downloading', { done: fmt.num(catalog.download.done), total: fmt.num(catalog.download.total) })}
          {:else}
            {selNames.length ? t('gf.selCount', { count: selNames.length }) : t('gf.selNone')}
          {/if}
        </span>
        <span class="text-small text-fg-muted">
          {#if catalog.download?.failed.length}
            <span class="text-error">{t('gf.downloadError', { name: fmt.list(catalog.download.failed) })}</span>
          {:else}
            {selNames.length ? t('gf.selNames', { list: fmt.list(selNames) }) : t('gf.selHint')}
          {/if}
        </span>
      </div>
      <Button variant="primary" size="lg" icon="cloudDown" loading={downloading} disabled={!selNames.length} onclick={download}>
        {t(forPreview ? 'gf.ctaPreview' : 'gf.cta')}
      </Button>
    </div>
  </footer>
</div>
