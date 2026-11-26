<script lang="ts" generics="K extends string">
  // Onglets soulignés (aperçu de la conversion, code des résultats). Le panneau associé porte
  // l'id « {id}-panel » et aria-labelledby « {id}-tab-{onglet actif} ».
  import { tabKeys } from '../lib/tabs';

  type Props = {
    tabs: readonly { key: K; label: string }[];
    value: K;
    id: string;
    label?: string;
    labelledby?: string;
    class?: string;
    onchange?: (k: K) => void;
  };
  let { tabs, value = $bindable(), id, label, labelledby, class: klass = '', onchange }: Props = $props();

  function select(k: K) {
    value = k;
    onchange?.(k);
  }
</script>

<div
  role="tablist"
  tabindex="-1"
  aria-label={label}
  aria-labelledby={labelledby}
  onkeydown={(e) => tabKeys(e, tabs.map((x) => x.key), value, select, (k) => `${id}-tab-${k}`)}
  class="flex min-w-0 flex-wrap gap-0.5 {klass}"
>
  {#each tabs as tb (tb.key)}
    {@const on = value === tb.key}
    <button
      type="button"
      role="tab"
      id="{id}-tab-{tb.key}"
      aria-selected={on}
      aria-controls="{id}-panel"
      tabindex={on ? 0 : -1}
      onclick={() => select(tb.key)}
      class="relative min-h-9 rounded-t-chip px-3 text-body whitespace-nowrap transition-colors duration-150 ease-standard {on ? 'font-semibold text-fg' : 'text-fg-muted hover:text-fg'}"
    >
      {tb.label}
      {#if on}<span aria-hidden="true" class="absolute inset-x-2 bottom-0 h-[2px] rounded-full bg-accent"></span>{/if}
    </button>
  {/each}
</div>
