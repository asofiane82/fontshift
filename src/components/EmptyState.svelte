<script lang="ts">
  // État d'écran sans contenu : vide (invitation, contour pointillé), chargement ou erreur (contour plein).
  import type { Snippet } from 'svelte';
  import Icon from './Icon.svelte';
  import type { IconName } from '../lib/icons';

  type Props = {
    icon?: IconName;
    title?: string;
    body?: string;
    busy?: boolean;
    dashed?: boolean;
    class?: string;
    children?: Snippet;
  };
  let { icon, title, body, busy = false, dashed = true, class: klass = '', children }: Props = $props();
</script>

<div
  role={busy ? 'status' : undefined}
  class="flex min-h-[300px] flex-col items-center justify-center gap-2.5 rounded-card bg-sunken px-8 py-10 text-center {dashed ? 'border-[1.5px] border-dashed border-accent-dash' : 'border border-line'} {klass}"
>
  {#if busy}
    <span aria-hidden="true" class="mb-1 size-7 animate-spin rounded-full border-[2.5px] border-line-strong border-t-accent"></span>
  {:else if icon}
    <Icon name={icon} size={40} stroke={1.2} class="mb-1 text-accent-text" />
  {/if}
  {#if title}<p class="m-0 font-display text-title font-semibold text-fg">{title}</p>{/if}
  {#if body}<p class="m-0 max-w-md text-body text-fg-muted">{body}</p>{/if}
  {#if children}<div class="mt-2 flex flex-wrap justify-center gap-2.5">{@render children()}</div>{/if}
</div>
