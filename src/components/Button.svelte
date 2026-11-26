<script lang="ts">
  // Bouton commun : variantes principale (aplat d'action), secondaire (contour) et discrète ; trois tailles.
  // États harmonisés dans app.css (.btn) : survol, appui, focus clavier, désactivé et chargement (aria-busy).
  import type { Snippet } from 'svelte';
  import type { HTMLButtonAttributes } from 'svelte/elements';
  import Icon from './Icon.svelte';
  import type { IconName } from '../lib/icons';

  type Props = Omit<HTMLButtonAttributes, 'children'> & {
    variant?: 'primary' | 'secondary' | 'ghost';
    size?: 'sm' | 'md' | 'lg';
    icon?: IconName;
    iconEnd?: IconName;
    loading?: boolean;
    full?: boolean;
    /** Classes du libellé : permet de le masquer visuellement (sr-only) sous une largeur, le nom accessible restant. */
    labelClass?: string;
    children?: Snippet;
  };

  let {
    variant = 'secondary',
    size = 'md',
    icon,
    iconEnd,
    loading = false,
    full = false,
    labelClass = '',
    disabled = false,
    type = 'button',
    class: klass = '',
    children,
    ...rest
  }: Props = $props();

  const iconSize = $derived(size === 'lg' ? 19 : size === 'sm' ? 15 : 17);
</script>

<button {...rest} {type} disabled={disabled || loading} aria-busy={loading || undefined} class="btn btn-{variant} btn-{size} {full ? 'w-full' : ''} {klass}">
  {#if loading}
    <span class="btn-spinner" aria-hidden="true"></span>
  {:else if icon}
    <Icon name={icon} size={iconSize} stroke={1.6} />
  {/if}
  {#if children}<span class="min-w-0 truncate {labelClass}">{@render children()}</span>{/if}
  {#if iconEnd && !loading}<Icon name={iconEnd} size={iconSize} stroke={1.7} />{/if}
</button>
