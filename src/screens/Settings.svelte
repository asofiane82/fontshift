<script lang="ts">
  // Fenêtre des réglages : thème, apparence et langue sont indépendants, enregistrés
  // automatiquement et appliqués aussitôt à toutes les fenêtres.
  import Icon from '../components/Icon.svelte';
  import Button from '../components/Button.svelte';
  import Select from '../components/Select.svelte';
  import Flag from '../components/Flag.svelte';
  import type { IconName } from '../lib/icons';
  import BrandLogo from '../components/BrandLogo.svelte';
  import { APP_ICON_SVG } from '../lib/brand';
  import { t } from '../lib/i18n/index.svelte';
  import { prefs, THEMES, LANGS, LANG_INFO, DEFAULTS, type LangPref, type ThemeKey } from '../lib/prefs.svelte';
  import { tokens, themeName } from '../lib/theme/palette.js';
  import { isMac, isTauri, listenAll, setWindowTitle } from '../lib/platform';
  import { updates } from '../lib/state/updates.svelte';
  import { tabKeys } from '../lib/tabs';

  const id = $props.id();
  // Onglet demandé à l'ouverture (« À propos » depuis le menu) ; un nouvel appel, fenêtre ouverte, arrive par événement.
  let tab = $state<'appearance' | 'about'>(new URLSearchParams(location.search).get('tab') === 'about' ? 'about' : 'appearance');
  $effect(() => {
    let off = () => {};
    void listenAll('settings:tab', (p) => p === 'about' && (tab = 'about')).then((fn) => (off = fn));
    return () => off();
  });
  let resetDone = $state(false);
  const version = __APP_VERSION__;
  void updates.init(true); // vérification silencieuse : l’onglet À propos affiche directement l’état

  $effect(() => {
    void setWindowTitle(t('app.windowSettings'));
  });

  const tabs: { key: typeof tab; icon: IconName; label: string }[] = $derived([
    { key: 'appearance', icon: 'swatch', label: t('set.appearance') },
    { key: 'about', icon: 'info', label: t('set.about') },
  ]);

  const thumbs = $derived(
    THEMES.map((k) => {
      const c = tokens(k, prefs.dark) as Record<string, string>;
      return { key: k as ThemeKey, name: themeName(k), c };
    }),
  );

  const modes = $derived([
    { key: 'light' as const, icon: 'sun' as IconName, label: t('set.light') },
    { key: 'dark' as const, icon: 'moon' as IconName, label: t('set.dark') },
    { key: 'system' as const, icon: 'desktop' as IconName, label: t('set.system') },
  ]);

  const langLabel = (l: LangPref) => (l === 'system' ? t('set.languageSystem', { language: LANG_INFO[prefs.systemLang].native }) : LANG_INFO[l].native);
  const langOptions = $derived((['system', ...LANGS] as LangPref[]).map((l) => ({ id: l, label: langLabel(l) })));
  const flagOf = (l: LangPref) => LANG_INFO[l === 'system' ? prefs.systemLang : l].flag;

  // Icône native (tuile Carbon) : en sombre, un liseré clair d'un pixel et une ombre portée la détachent du fond,
  // sans modifier l'icône elle-même.
  const iconFilter = $derived(
    prefs.dark ? 'drop-shadow(0 0 0.75px rgb(244 246 251 / 0.45)) drop-shadow(0 8px 18px rgb(0 0 0 / 0.5))' : 'drop-shadow(0 6px 14px rgb(12 15 20 / 0.16))',
  );

  const set = <K extends 'theme' | 'appearance' | 'lang'>(k: K, v: (typeof prefs)[K]) => {
    prefs.set(k, v);
    resetDone = false;
  };

</script>

<div class="flex h-full flex-col bg-app">
  <!-- En-tête de la fenêtre : titre et onglets (zone de déplacement de la fenêtre) -->
  <header class="shrink-0 border-b border-line bg-tabbar" data-tauri-drag-region>
    <div class="grid h-[52px] grid-cols-[1fr_auto_1fr] items-center px-3.5" data-tauri-drag-region>
      <span data-tauri-drag-region class={isMac && isTauri ? 'w-20' : ''}></span>
      <h1 class="m-0 font-display text-heading font-semibold whitespace-nowrap text-fg" data-tauri-drag-region>{t('set.title')}</h1>
      <span></span>
    </div>

    <div
      role="tablist"
      tabindex="-1"
      aria-label={t('set.tabs')}
      onkeydown={(e) => tabKeys(e, tabs.map((x) => x.key), tab, (k) => (tab = k), (k) => `set-${id}-tab-${k}`)}
      class="flex flex-wrap justify-center gap-1.5 px-4 pt-1 pb-3"
      data-tauri-drag-region
    >
      {#each tabs as tb (tb.key)}
        {@const on = tab === tb.key}
        <button
          type="button"
          role="tab"
          id="set-{id}-tab-{tb.key}"
          aria-selected={on}
          aria-controls="set-{id}-panel"
          tabindex={on ? 0 : -1}
          onclick={() => (tab = tb.key)}
          class="flex min-h-[60px] min-w-[104px] flex-col items-center justify-center gap-1 rounded-control px-3.5 py-1.5 text-small transition-colors duration-150 ease-standard {on ? 'bg-selected font-semibold text-fg' : 'font-medium text-fg-muted hover:bg-hover hover:text-fg'}"
        >
          <Icon name={tb.icon} size={22} />
          <span class="whitespace-nowrap">{tb.label}</span>
        </button>
      {/each}
    </div>
  </header>

  <main class="min-h-0 flex-1 overflow-auto">
    <div role="tabpanel" id="set-{id}-panel" aria-labelledby="set-{id}-tab-{tab}" class="mx-auto flex max-w-[760px] flex-col gap-7 px-6 pt-6 pb-7">
      {#if tab === 'appearance'}
        <section aria-labelledby="th-{id}" class="flex flex-col gap-3.5">
          <div class="flex flex-col gap-1">
            <h2 id="th-{id}" class="m-0 font-display text-heading font-semibold text-fg">{t('set.theme')}</h2>
            <p class="m-0 text-small text-fg-muted">{t('set.themeDesc')}</p>
          </div>
          <div role="radiogroup" aria-labelledby="th-{id}" class="grid grid-cols-2 gap-3">
            {#each thumbs as th (th.key)}
              {@const on = prefs.theme === th.key}
              <button
                type="button"
                role="radio"
                aria-checked={on}
                onclick={() => set('theme', th.key)}
                class="flex min-w-0 flex-col gap-2.5 rounded-card p-2 pb-2.5 text-left transition-[background-color,box-shadow] duration-150 ease-standard {on
                  ? 'bg-selected-soft shadow-[inset_0_0_0_1.5px_var(--ftn-accent)]'
                  : 'bg-surface shadow-[inset_0_0_0_1px_var(--ftn-border)] hover:shadow-[inset_0_0_0_1px_var(--ftn-border-strong)]'}"
              >
                <!-- Miniature : l'interface du thème dans l'apparence active (barre latérale, titre, zone de dépôt, action) -->
                <span aria-hidden="true" class="flex h-[104px] overflow-hidden rounded-chip border" style:background={th.c.backgroundFill} style:border-color={th.c.border}>
                  <span class="flex w-[30%] shrink-0 flex-col gap-[6px] border-r px-[7px] py-2" style:background={th.c.sidebar} style:border-color={th.c.border}>
                    <span class="mb-[2px] flex pl-0.5"><BrandLogo variant="monogram" height={15} /></span>
                    <span class="flex h-[13px] items-center rounded-[4px] px-[5px]" style:background={th.c.selected}>
                      <span class="block h-[4px] w-[70%] rounded-full" style:background={th.c.textPrimary}></span>
                    </span>
                    <span class="mx-[5px] block h-[4px] w-[55%] rounded-full" style:background={th.c.textTertiary} style:opacity="0.55"></span>
                    <span class="mx-[5px] block h-[4px] w-[62%] rounded-full" style:background={th.c.textTertiary} style:opacity="0.55"></span>
                  </span>
                  <span class="flex min-w-0 flex-1 flex-col gap-[5px] px-2.5 py-2.5">
                    <span class="block h-[6px] w-[52%] rounded-full" style:background={th.c.textPrimary}></span>
                    <span class="block h-[4px] w-[72%] rounded-full" style:background={th.c.textTertiary} style:opacity="0.55"></span>
                    <span class="mt-0.5 flex flex-1 items-center justify-center rounded-[5px] border border-dashed" style:border-color={th.c.accentDash} style:background={th.c.surfaceSunken}>
                      <span class="block h-[10px] w-[38%] rounded-[3px]" style:background={th.c.accentFill} style:box-shadow="inset 0 0 0 1px {th.c.accentEdge}"></span>
                    </span>
                    <span class="flex h-[16px] items-center gap-[4px] rounded-[4px] border px-[5px]" style:background={th.c.surface} style:border-color={th.c.border}>
                      <span class="block h-[4px] w-[30%] rounded-full" style:background={th.c.textTertiary} style:opacity="0.55"></span>
                      <span class="ml-auto block h-[7px] w-[18%] rounded-[2px]" style:background={th.c.selected} style:box-shadow="inset 0 0 0 1px {th.c.accent}"></span>
                    </span>
                  </span>
                </span>
                <span class="flex min-w-0 items-center gap-2 px-1">
                  <span class="min-w-0 truncate text-body font-semibold text-fg">{th.name}</span>
                  {#if th.key === DEFAULTS.theme}
                    <span class="shrink-0 rounded-md bg-badge px-[7px] py-0.5 text-caption font-medium whitespace-nowrap text-fg-muted">{t('set.themeDefault')}</span>
                  {/if}
                  <span class="flex-1"></span>
                  <span class="flex size-5 shrink-0 items-center justify-center rounded-full {on ? 'bg-action-flat' : 'border-[1.5px] border-line-strong'}">
                    {#if on}<Icon name="check" size={13} />{/if}
                  </span>
                </span>
              </button>
            {/each}
          </div>
        </section>

        <section aria-labelledby="md-{id}" class="flex flex-col gap-3.5">
          <div class="flex flex-col gap-1">
            <h2 id="md-{id}" class="m-0 font-display text-heading font-semibold text-fg">{t('set.mode')}</h2>
            <p class="m-0 text-small text-fg-muted">{t('set.modeDesc')}</p>
          </div>
          <div role="radiogroup" aria-labelledby="md-{id}" class="grid grid-cols-3 gap-2">
            {#each modes as m (m.key)}
              {@const on = prefs.appearance === m.key}
              <button type="button" role="radio" aria-checked={on} onclick={() => set('appearance', m.key)} class="choice min-h-11 justify-center gap-2 px-3 text-body {on ? 'font-semibold' : 'font-medium'}">
                <Icon name={m.icon} size={18} />
                <span class="truncate">{m.label}</span>
              </button>
            {/each}
          </div>
        </section>

        <section aria-labelledby="lg-{id}" class="flex flex-col gap-3.5">
          <div class="flex flex-col gap-1">
            <h2 id="lg-{id}" class="m-0 font-display text-heading font-semibold text-fg">{t('set.language')}</h2>
            <p class="m-0 text-small text-fg-muted">{t('set.languageDesc')}</p>
          </div>
          <div class="max-w-[380px]">
            <Select value={prefs.lang} options={langOptions} labelledby="lg-{id}" menuWidth="w-full" align="left" triggerClass="min-h-11 gap-3 pl-3.5" onchange={(v) => set('lang', v)}>
              {#snippet lead()}
                {#if prefs.lang === 'system'}
                  <Icon name="desktop" size={20} class="text-fg-muted" />
                {:else}
                  <Flag code={flagOf(prefs.lang)} />
                {/if}
              {/snippet}
              {#snippet optionLead(o)}
                {#if o.id === 'system'}
                  <span class="mx-0.5"><Icon name="desktop" size={20} class="text-fg-muted" /></span>
                {:else}
                  <Flag code={flagOf(o.id)} />
                {/if}
              {/snippet}
            </Select>
          </div>
          <p class="m-0 flex items-center gap-2 text-small text-fg-muted">
            <Icon name="info" size={17} class="shrink-0 text-accent-text" />
            {t('set.languageNote')}
          </p>
        </section>
      {:else}
        <section aria-label={t('set.about')} class="flex flex-col gap-4">
          <div class="bg-card shadow-card flex flex-wrap items-center gap-6 rounded-card border border-line p-6">
            <span role="img" aria-label={t('set.iconAria')} class="block size-[104px] shrink-0 [&>svg]:size-full" style:filter={iconFilter}>{@html APP_ICON_SVG}</span>
            <div class="flex min-w-0 flex-[1_1_220px] flex-col gap-1.5">
              <span class="text-fg"><BrandLogo variant="wordmark" height={34} label={t('app.name')} /></span>
              <span class="text-body text-fg-muted tabular-nums">{t('app.version', { version })}</span>
              <span class="text-body text-fg-muted">{t('set.platforms')}</span>
            </div>
          </div>
          {#if updates.enabled}
            <div class="bg-card flex flex-wrap items-center justify-between gap-x-4 gap-y-3 rounded-card border border-line px-6 py-4">
              <p role="status" class="m-0 flex min-w-0 items-center gap-2 text-body text-fg-muted">
                {#if updates.available}
                  <Icon name="cloudDown" size={18} class="shrink-0 text-accent-text" />
                  {updates.status === 'installError' ? t('upd.installError') : t('upd.availableLong', { version: updates.available })}
                {:else if updates.status === 'upToDate'}
                  <Icon name="checkCircle" size={18} class="shrink-0 text-success" />
                  {t('upd.upToDate')}
                {:else if updates.status === 'error'}
                  <Icon name="alert" size={18} class="shrink-0" />
                  {t('upd.error')}
                {/if}
              </p>
              {#if updates.available}
                <Button variant="primary" loading={updates.status === 'installing'} onclick={() => updates.install()}>
                  {updates.status === 'installing' ? t('upd.installing') : t('upd.installRestart')}
                </Button>
              {:else}
                <Button icon="replay" loading={updates.status === 'checking'} onclick={() => updates.check()}>
                  {updates.status === 'checking' ? t('upd.checking') : t('upd.check')}
                </Button>
              {/if}
            </div>
          {/if}
          <p class="m-0 flex items-start gap-2.5 rounded-card border border-line bg-sunken px-4 py-3.5 text-small leading-normal text-fg-muted">
            <Icon name="shield" size={19} class="shrink-0 text-accent-text" />
            {t('set.local')}
          </p>
        </section>
      {/if}
    </div>
  </main>

  <footer class="flex shrink-0 flex-wrap items-center justify-between gap-x-4 gap-y-2.5 border-t border-line bg-tabbar px-6 py-3">
    <p role="status" class="m-0 flex min-w-[140px] flex-1 items-center gap-2 text-small text-fg-muted">
      <Icon name="checkCircle" size={18} class="shrink-0 text-success" />
      {resetDone ? t('toast.resetDone') : t('set.autosave')}
    </p>
    <Button
      icon="replay"
      title={t('set.resetDesc')}
      onclick={() => {
        prefs.reset();
        resetDone = true;
      }}>{t('set.reset')}</Button
    >
  </footer>
</div>
