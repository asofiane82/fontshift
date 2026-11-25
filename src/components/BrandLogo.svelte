<script lang="ts">
  // Logo Fontshift vectoriel, identique dans tous les thèmes : forme haute Lemon (--ftn-brand-mark), forme basse et
  // logotype en Carbon sur fond clair et en Ice White sur fond sombre (--ftn-brand-ink). Sur fond clair, un filet
  // intérieur olive (--ftn-brand-edge) détache la forme Lemon du fond ; il est transparent en sombre.
  import { MONOGRAM, WORDMARK, LOGO, EDGE } from '../lib/brand';

  let {
    variant = 'lockup',
    height = 40,
    label,
    class: klass = '',
  }: { variant?: 'lockup' | 'monogram' | 'wordmark'; height?: number; label?: string; class?: string } = $props();

  const uid = $props.id();
  const clip = `fs-logo-edge-${uid}`;

  // Cadrage de chaque variante dans le repère du logo (hauteur du monogramme = 100).
  const view = $derived(
    variant === 'monogram'
      ? { x: 0, y: 0, w: MONOGRAM.w, h: MONOGRAM.h }
      : variant === 'wordmark'
        ? { x: WORDMARK.x, y: WORDMARK.capTop - 3.5, w: WORDMARK.w, h: WORDMARK.baseline - WORDMARK.capTop + 4.2 }
        : { x: 0, y: 0, w: LOGO.w, h: LOGO.h },
  );
  const width = $derived((height * view.w) / view.h);
  // Le trait est centré sur le contour et limité à l'intérieur de la forme : seule sa moitié se voit. Filet visible
  // d'au moins 1 px à l'écran, et de la même proportion que les fichiers de marque au-delà (EDGE, design/brand).
  const stroke = $derived(2 * Math.max(EDGE, view.h / height));
</script>

<svg
  role={label ? 'img' : undefined}
  aria-label={label}
  aria-hidden={label ? undefined : 'true'}
  width={width}
  {height}
  viewBox="{view.x} {view.y} {view.w} {view.h}"
  class="shrink-0 {klass}"
>
  {#if variant !== 'wordmark'}
    <defs><clipPath id={clip}><path d={MONOGRAM.upper} /></clipPath></defs>
    <path fill="var(--ftn-brand-ink)" d={MONOGRAM.lower} />
    <path fill="var(--ftn-brand-mark)" d={MONOGRAM.upper} />
    <path fill="none" stroke="var(--ftn-brand-edge)" stroke-width={stroke} clip-path="url(#{clip})" d={MONOGRAM.upper} />
  {/if}
  {#if variant !== 'monogram'}
    <path fill="var(--ftn-brand-ink)" d={WORDMARK.d} />
  {/if}
</svg>
