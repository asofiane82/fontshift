<script lang="ts">
  // Réglages › À propos : recherche manuelle et détail d'une mise à jour (versions, date, nouveautés, déroulé propre
  // au système, progression, erreurs). État partagé avec la fenêtre principale (lib/state/updates.svelte.ts).
  import Icon from './Icon.svelte';
  import Button from './Button.svelte';
  import UpdateProgress from './UpdateProgress.svelte';
  import { t, fmt } from '../lib/i18n/index.svelte';
  import { prefs } from '../lib/prefs.svelte';
  import { updates } from '../lib/state/updates.svelte';

  const id = $props.id();
  const s = $derived(updates.s);
  const phase = $derived(s?.phase ?? 'idle');
  const offer = $derived(!!s?.version && ['available', 'downloading', 'downloaded', 'installing', 'installed', 'error'].includes(phase) && s?.errorStage !== 'check');
  const date = $derived(s?.date ? new Intl.DateTimeFormat(prefs.resolvedLang, { dateStyle: 'long' }).format(new Date(s.date * 1000)) : null);
  const canSearch = $derived(!!s && !['checking', 'downloading', 'downloaded', 'installing', 'installed'].includes(phase));
  const errorText = $derived(s?.error ? t('upd.err.' + (s.error === 'install' && s.os === 'macos' ? 'installMac' : s.error)) : '');
</script>

{#if s?.enabled}
  <section aria-labelledby="upd-{id}" class="bg-card flex flex-col gap-4 rounded-card border border-line px-6 py-5">
    <div class="flex flex-wrap items-center justify-between gap-x-4 gap-y-3">
      <div class="flex min-w-0 flex-[1_1_220px] flex-col gap-1">
        <h2 id="upd-{id}" class="m-0 font-display text-heading font-semibold text-fg">{t('upd.title')}</h2>
        <p role="status" class="m-0 flex min-w-0 items-start gap-2 text-body text-fg-muted">
          {#if phase === 'checking'}
            {t('upd.checking')}
          {:else if phase === 'upToDate'}
            <Icon name="checkCircle" size={18} class="mt-0.5 shrink-0 text-success" />
            <span>{t('upd.upToDate', { version: s.current })}</span>
          {:else if phase === 'error' && s.errorStage === 'check'}
            <Icon name="alert" size={18} class="mt-0.5 shrink-0 text-error" />
            <span>{errorText}</span>
          {:else if phase === 'installed'}
            <Icon name="checkCircle" size={18} class="mt-0.5 shrink-0 text-success" />
            <span>{t('upd.statusInstalled', { version: s.version ?? '' })}</span>
          {:else if phase === 'downloading' || phase === 'downloaded' || phase === 'installing'}
            <Icon name="cloudDown" size={18} class="mt-0.5 shrink-0 text-accent-text" />
            <span>{t('upd.statusProgress', { version: s.version ?? '' })}</span>
          {:else if offer}
            <Icon name="cloudDown" size={18} class="mt-0.5 shrink-0 text-accent-text" />
            <span>{t('upd.availableLong', { version: s.version ?? '' })}</span>
          {:else}
            {t('upd.auto')}
          {/if}
        </p>
      </div>
      {#if canSearch}
        <Button icon="replay" loading={phase === 'checking'} onclick={() => updates.check(true)}>
          {phase === 'checking' ? t('upd.checkingShort') : t('upd.check')}
        </Button>
      {/if}
    </div>

    {#if offer && s}
      <div class="flex flex-col gap-3.5 border-t border-line pt-4">
        <div class="flex flex-col gap-1">
          <h3 class="m-0 text-body font-semibold text-fg">{t('upd.newVersion', { version: s.version ?? '' })}</h3>
          <p class="m-0 text-small text-fg-muted tabular-nums">
            {t('upd.installed', { version: s.current })}{#if date}{' · '}{t('upd.published', { date })}{/if}
          </p>
        </div>
        {#if s.notes}
          <div class="flex flex-col gap-1.5">
            <h4 id="updn-{id}" class="m-0 text-small font-semibold text-fg">{t('upd.notes')}</h4>
            <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
            <div tabindex="0" role="region" aria-labelledby="updn-{id}" class="focus-inset max-h-44 overflow-auto rounded-control border border-line bg-sunken px-3.5 py-2.5 text-small leading-normal [overflow-wrap:anywhere] whitespace-pre-wrap text-fg">{s.notes}</div>
          </div>
        {/if}

        {#if phase === 'available' || (phase === 'error' && s.errorStage !== 'install')}
          <p class="m-0 flex items-start gap-2 text-small leading-normal text-fg-muted">
            <Icon name="info" size={17} class="mt-0.5 shrink-0 text-accent-text" />
            <span>{t(s.os === 'windows' ? 'upd.howWindows' : 'upd.how')}</span>
          </p>
        {/if}
        {#if s.busy && ['available', 'downloaded', 'installed'].includes(phase)}
          <p class="m-0 flex items-start gap-2 text-small leading-normal text-fg">
            <Icon name="alert" size={17} class="mt-0.5 shrink-0 text-warning" />
            <span>{t('upd.busy')}</span>
          </p>
        {/if}
        {#if phase === 'downloading' || phase === 'installing'}
          <UpdateProgress />
        {:else if phase === 'downloaded'}
          <p role="status" class="m-0 flex items-start gap-2 text-small leading-normal text-fg">
            <Icon name="shield" size={17} class="mt-0.5 shrink-0 text-success" />
            <span>{t(s.os === 'windows' ? 'upd.readyWindows' : 'upd.ready')}</span>
          </p>
        {:else if phase === 'installed'}
          <p role="status" class="m-0 flex items-start gap-2 text-small leading-normal text-fg">
            <Icon name="checkCircle" size={17} class="mt-0.5 shrink-0 text-success" />
            <span>{t('upd.done', { version: s.version ?? '' })}{#if s.simulated}{' '}{t('upd.simulated')}{/if}</span>
          </p>
        {:else if phase === 'error'}
          <p role="alert" class="m-0 flex items-start gap-2 text-small leading-normal text-fg">
            <Icon name="alert" size={17} class="mt-0.5 shrink-0 text-error" />
            <span>{errorText}</span>
          </p>
        {/if}

        <div class="flex flex-wrap justify-end gap-2">
          {#if phase === 'available'}
            {#if !s.dismissed}
              <Button variant="ghost" onclick={() => updates.dismiss()}>{t('upd.later')}</Button>
            {/if}
            <Button variant="primary" icon="cloudDown" disabled={s.busy} onclick={() => updates.install()}>{t('upd.update')}</Button>
          {:else if phase === 'downloaded'}
            <Button variant="primary" disabled={s.busy} onclick={() => updates.apply()}>{t(s.os === 'windows' ? 'upd.installRestart' : 'upd.install')}</Button>
          {:else if phase === 'installed'}
            {#if !s.dismissed}
              <Button variant="ghost" onclick={() => updates.dismiss()}>{t('upd.later')}</Button>
            {/if}
            <Button variant="primary" icon="replay" disabled={s.busy || s.simulated} onclick={() => updates.restart()}>{t('upd.restart')}</Button>
          {:else if phase === 'error'}
            <Button icon="replay" onclick={() => updates.check(true)}>{t('upd.retry')}</Button>
          {/if}
        </div>
      </div>
    {/if}
  </section>
{/if}
