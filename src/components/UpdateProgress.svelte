<script lang="ts">
  // Progression du téléchargement d'une mise à jour : réelle quand la taille est connue, indéterminée sinon
  // (et pendant l'installation). Rail et aplat de la barre de conversion (bg-line, bg-progress).
  import { t, fmt } from '../lib/i18n/index.svelte';
  import { updates } from '../lib/state/updates.svelte';

  let { compact = false }: { compact?: boolean } = $props();

  const s = $derived(updates.s);
  const installing = $derived(s?.phase === 'installing');
  const frac = $derived(installing ? null : updates.fraction);
  const label = $derived.by(() => {
    if (!s) return '';
    if (installing) return t('upd.installing');
    if (frac === null) return t('upd.downloadingSize', { done: fmt.size(s.downloaded) });
    return compact
      ? t('upd.downloadingPct', { pct: fmt.pct(frac).replace('+', '') })
      : t('upd.downloadingOf', { pct: fmt.pct(frac).replace('+', ''), done: fmt.size(s.downloaded), total: fmt.size(s.total ?? 0) });
  });
</script>

<div class="flex flex-col gap-1.5">
  <span class="text-small text-fg-muted tabular-nums" aria-hidden="true">{label}</span>
  <span
    role="progressbar"
    aria-label={label}
    aria-valuemin={frac === null ? undefined : 0}
    aria-valuemax={frac === null ? undefined : 100}
    aria-valuenow={frac === null ? undefined : Math.round(frac * 100)}
    class="block h-1 overflow-hidden rounded-full bg-line"
  >
    {#if frac === null}
      <span class="bg-progress progress-indeterminate block h-full rounded-full"></span>
    {:else}
      <span class="bg-progress block h-full transition-[width] duration-200 ease-standard" style:width="{frac * 100}%"></span>
    {/if}
  </span>
</div>
