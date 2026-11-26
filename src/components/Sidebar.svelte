<script lang="ts">
  import Icon from './Icon.svelte';
  import BrandLogo from './BrandLogo.svelte';
  import Button from './Button.svelte';
  import { WORDMARK } from '../lib/brand';
  import type { IconName } from '../lib/icons';
  import { t, fmt } from '../lib/i18n/index.svelte';
  import { ui, type Route } from '../lib/state/ui.svelte';
  import { session } from '../lib/state/session.svelte';
  import { updates } from '../lib/state/updates.svelte';
  import UpdateProgress from './UpdateProgress.svelte';
  import { isMac, isTauri, openSettingsWindow } from '../lib/platform';
  import { actions } from '../lib/actions.svelte';

  const LOGO_H = 44;
  // Carte de mise à jour : proposée (sauf « Plus tard »), en cours, prête ou installée, ou en échec après un essai.
  const us = $derived(updates.s);
  const card = $derived.by(() => {
    const s = us;
    if (!s?.enabled || !s.version) return null;
    if (s.phase === 'downloading' || s.phase === 'installing' || s.phase === 'downloaded') return s.phase;
    if (s.dismissed) return null;
    if (s.phase === 'available' || s.phase === 'installed') return s.phase;
    if (s.phase === 'error' && s.errorStage !== 'check') return 'error';
    return null;
  });
  const resultCount = $derived(session.results?.sources.length ?? 0);
  const items: { key: Route; icon: IconName; label: () => string }[] = [
    { key: 'conversion', icon: 'convert', label: () => t('nav.conversion') },
    { key: 'google', icon: 'google', label: () => t('nav.google') },
    { key: 'variables', icon: 'variables', label: () => t('nav.variables') },
    { key: 'results', icon: 'layers', label: () => t('nav.results') },
  ];
</script>

<aside class="flex w-[236px] shrink-0 flex-col border-r border-line bg-sidebar">
  <!-- Les boutons de fenêtre macOS se placent ici (barre de titre transparente). -->
  <div class={isMac && isTauri ? 'h-[52px] shrink-0' : 'h-4 shrink-0'} data-tauri-drag-region></div>
  <div class="flex flex-col gap-1.5 px-5 pt-2.5 text-fg" data-tauri-drag-region>
    <BrandLogo height={LOGO_H} label={t('app.name')} />
    <!-- slogan aligné sur le début du logotype -->
    <span class="text-small leading-tight text-fg-muted" style:padding-left="{(WORDMARK.x * LOGO_H) / 100}px" data-tauri-drag-region>{t('app.tagline')}</span>
  </div>
  <nav aria-label={t('nav.main')} class="flex flex-col gap-1 px-3.5 pt-[30px]">
    {#each items as item (item.key)}
      {@const on = ui.route === item.key}
      <button
        type="button"
        aria-current={on ? 'page' : undefined}
        onclick={() => actions.navigate(item.key)}
        class="flex min-h-10 items-center gap-3 rounded-control pr-2.5 pl-3 text-left text-body transition-colors duration-150 ease-standard {on ? 'bg-selected font-semibold text-fg' : 'font-medium text-fg-muted hover:bg-fill hover:text-fg'}"
      >
        <Icon name={item.icon} size={20} />
        <span class="min-w-0 flex-1 truncate">{item.label()}</span>
        {#if item.key === 'results' && resultCount > 0}
          <span aria-label={t('nav.resultsBadge', { count: resultCount })} class="min-w-6 shrink-0 rounded-md bg-badge px-[7px] py-0.5 text-center text-caption font-semibold text-fg tabular-nums">{fmt.num(resultCount)}</span>
        {/if}
      </button>
    {/each}
  </nav>
  <div class="min-h-6 flex-1" data-tauri-drag-region></div>
  {#if card}
    <!-- Mise à jour : discret, sans interrompre le travail ; le détail et le déroulé sont dans Réglages › À propos. -->
    <div role="status" class="mx-3.5 mb-2 flex flex-col gap-2.5 rounded-card border border-line bg-card px-3.5 py-3">
      <p class="m-0 flex items-start gap-2 text-small font-semibold text-fg">
        <Icon name={card === 'error' ? 'alert' : card === 'installed' ? 'checkCircle' : 'cloudDown'} size={18} class="mt-px shrink-0 {card === 'error' ? 'text-error' : card === 'installed' ? 'text-success' : 'text-accent-text'}" />
        <span class="min-w-0">{t('upd.card.' + card, { version: us?.version ?? '' })}</span>
      </p>
      {#if card === 'downloading' || card === 'installing'}
        <UpdateProgress compact />
      {:else if card === 'installed' || card === 'downloaded'}
        <p class="m-0 text-caption leading-snug text-fg-muted">{us?.busy ? t('upd.card.busy') : t('upd.card.' + card + 'Body', { version: us?.version ?? '' })}</p>
      {/if}
      {#if card !== 'downloading' && card !== 'installing'}
        <div class="flex flex-wrap gap-2">
          {#if card === 'installed'}
            <Button variant="primary" size="sm" disabled={us?.busy || us?.simulated} onclick={() => updates.restart()}>{t('upd.restartShort')}</Button>
          {:else if card === 'downloaded' && us?.os !== 'windows'}
            <Button variant="primary" size="sm" disabled={us?.busy} onclick={() => updates.apply()}>{t('upd.install')}</Button>
          {:else}
            <Button variant="primary" size="sm" onclick={() => openSettingsWindow('about')}>{t('upd.view')}</Button>
          {/if}
          {#if card !== 'downloaded'}
            <Button variant="ghost" size="sm" onclick={() => updates.dismiss()}>{t('upd.later')}</Button>
          {/if}
        </div>
      {/if}
    </div>
  {/if}
  <div class="px-3.5 pb-[18px]">
    <button type="button" onclick={() => openSettingsWindow()} class="flex min-h-10 w-full items-center gap-3 rounded-control px-3 text-left text-body font-medium text-fg-muted transition-colors duration-150 ease-standard hover:bg-fill hover:text-fg">
      <Icon name="cog" size={20} />
      <span class="truncate">{t('nav.settings')}</span>
    </button>
  </div>
</aside>
