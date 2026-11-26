<script lang="ts">
  import Icon from '../components/Icon.svelte';
  import Select from '../components/Select.svelte';
  import Button from '../components/Button.svelte';
  import EmptyState from '../components/EmptyState.svelte';
  import { t, fmt } from '../lib/i18n/index.svelte';
  import { session, type ExportSpec, type FontItem } from '../lib/state/session.svelte';
  import { ui } from '../lib/state/ui.svelte';
  import type { Axis } from '../lib/engine/types';

  const id = $props.id();
  const fonts = $derived(session.items.filter((i) => i.status === 'ready' && i.info?.variable));
  const preparing = $derived(session.items.some((i) => i.status === 'analysing'));
  let chosenId = $state<string | null>(null);
  const font = $derived<FontItem | undefined>(fonts.find((f) => f.id === chosenId) ?? (session.selected?.info?.variable ? session.selected : fonts[0]));
  const info = $derived(font?.info);
  const axes = $derived((info?.axes ?? []).filter((a) => !a.hidden));

  let positions = $state<Record<string, Record<string, number>>>({});
  const pos = $derived.by(() => {
    if (!font || !info) return {} as Record<string, number>;
    const base = Object.fromEntries(info.axes.map((a) => [a.tag, a.default]));
    return { ...base, ...(positions[font.id] ?? {}) };
  });
  const setAxis = (tag: string, v: number) => {
    if (!font) return;
    positions[font.id] = { ...(positions[font.id] ?? {}), [tag]: v };
  };

  let sample = $state('');
  const text = $derived(sample || t('vf.sample'));
  let size = $state(56);
  let copied = $state(false);
  let exportKind = $state<'var' | 'pos' | 'all'>('var');

  const label = (a: Axis) => (a.tag === 'wght' ? t('vf.weight') : a.tag === 'wdth' ? t('vf.width') : a.tag === 'opsz' ? t('vf.opsz') : a.name || t('vf.axisGeneric', { tag: a.tag }));
  const valueText = (a: Axis, v: number) => (a.tag === 'wdth' ? fmt.num(v, 1) + ' %' : fmt.num(v, a.max - a.min <= 2 ? 2 : 0));

  const fvs = $derived(Object.entries(pos).map(([k, v]) => `'${k}' ${Math.round(v * 100) / 100}`).join(', '));
  const cssLine = $derived.by(() => {
    const parts: string[] = [];
    const rest: string[] = [];
    for (const [k, raw] of Object.entries(pos)) {
      const v = Math.round(raw * 100) / 100;
      if (k === 'wght') parts.push(`font-weight: ${v};`);
      else if (k === 'wdth') parts.push(`font-stretch: ${v}%;`);
      else if (k === 'slnt') parts.push(`font-style: oblique ${-v}deg;`);
      else rest.push(`'${k}' ${v}`);
    }
    if (rest.length) parts.push(`font-variation-settings: ${rest.join(', ')};`);
    return parts.join(' ');
  });

  const instanceOn = (coords: Record<string, number>) => Object.entries(coords).every(([k, v]) => Math.abs((pos[k] ?? 0) - v) < 0.01);
  const matching = $derived(info?.instances.find((i) => instanceOn(i.coords)));

  const tables = $derived((info?.tables ?? []).filter((x) => ['fvar', 'gvar', 'avar', 'HVAR', 'VVAR', 'MVAR', 'STAT', 'CFF2', 'cvar'].includes(x)));
  const stats = $derived(
    info && font
      ? [
          [t('vf.glyphs'), fmt.num(info.glyphs)],
          [t('vf.instancesCount'), fmt.num(info.instances.length)],
          [t('vf.fileSize'), fmt.size(font.size)],
          [t('vf.outlines'), info.outlines],
        ]
      : [],
  );

  const posSub = $derived(
    [...axes.map((a) => `${label(a)} ${valueText(a, pos[a.tag])}`), t('vf.exportAllSub', { count: 1 })].join(' · '),
  );
  const exportsList = $derived([
    { id: 'var' as const, title: t('vf.exportVar'), sub: t('vf.exportVarSub') },
    { id: 'pos' as const, title: t('vf.exportPos'), sub: posSub },
    { id: 'all' as const, title: t('vf.exportAll', { count: info?.instances.length ?? 0 }), sub: t('vf.exportAllSub', { count: info?.instances.length ?? 0 }) },
  ]);

  function addToConversion() {
    if (!font || !info) return;
    let spec: ExportSpec = { kind: 'keep' };
    if (exportKind === 'all') spec = { kind: 'all' };
    if (exportKind === 'pos') {
      const name = matching?.name || axes.map((a) => `${a.tag}${Math.round(pos[a.tag])}`).join(' ');
      spec = { kind: 'instance', instance: { name, coords: { ...pos } } };
    }
    session.addDerived(font.id, spec);
    session.toast = { kind: 'added', count: 1 };
    ui.go('conversion');
  }

  async function copy() {
    try {
      await navigator.clipboard.writeText(cssLine);
      copied = true;
      setTimeout(() => (copied = false), 1600);
    } catch {
      copied = false;
    }
  }

  const sizes = [
    ['s', 40],
    ['m', 56],
    ['l', 72],
    ['xl', 96],
  ] as const;
</script>

<div class="@container mx-auto flex w-full max-w-[1240px] flex-col gap-5 px-page pt-6 pb-8">
  <header class="flex flex-wrap items-end justify-between gap-x-4 gap-y-3">
    <div class="flex min-w-0 flex-col gap-1.5">
      <h1 class="m-0 font-display text-display font-semibold text-fg">{t('vf.title')}</h1>
      <p class="m-0 text-body text-fg-muted">{t('vf.subtitle')}</p>
    </div>
    {#if font}
      <div class="min-w-[220px] flex-[0_1_300px]">
        <span id="font-{id}" class="sr-only">{t('vf.font')}</span>
        <Select
          value={font.id}
          labelledby="font-{id}"
          menuWidth="w-full"
          triggerClass="min-h-12 py-1.5 pl-2"
          options={fonts.map((f) => ({ id: f.id, label: f.info?.family ?? f.fileName, hint: `${f.fileName} · ${t('conv.axes', { count: f.info?.axes.length ?? 0 })}` }))}
          onchange={(v) => (chosenId = v)}
        >
          {#snippet lead()}
            <span class="flex size-[34px] shrink-0 items-center justify-center rounded-chip bg-sunken text-[17px] text-fg" style:font-family={font?.previewFamily ?? 'inherit'}>Aa</span>
          {/snippet}
        </Select>
      </div>
    {/if}
  </header>

  {#if (!font || !info) && preparing}
    <EmptyState busy body={t('vf.preparing')} dashed={false} class="min-h-[360px]" />
  {:else if !font || !info}
    <EmptyState icon="variables" title={t('vf.emptyTitle')} body={t('vf.emptyBody')} class="min-h-[360px]">
      <Button variant="primary" icon="convert" onclick={() => ui.go('conversion')}>{t('vf.goConvert')}</Button>
      <Button icon="google" onclick={() => ui.go('google', 'variables')}>{t('nav.google')}</Button>
    </EmptyState>
  {:else}
    <div class="flex flex-wrap items-start gap-5">
      <section aria-label={t('conv.previewTabs')} class="flex min-w-0 flex-[999_1_440px] flex-col gap-4 rounded-card border border-line bg-sunken p-card">
        <div class="flex flex-wrap items-end gap-3">
          <label class="flex flex-[1_1_260px] flex-col gap-1.5">
            <span class="text-small text-fg-muted">{t('vf.sampleLabel')}</span>
            <span class="field"><input type="text" bind:value={sample} placeholder={t('vf.sample')} /></span>
          </label>
          <div class="flex flex-[0_1_190px] flex-col gap-1.5">
            <span id="size-{id}" class="text-small text-fg-muted">{t('vf.size')}</span>
            <div role="group" aria-labelledby="size-{id}" class="grid grid-cols-4 gap-1">
              {#each sizes as [k, v] (k)}
                <button
                  type="button"
                  aria-pressed={size === v}
                  title="{t('vf.sizeHint.' + k)} · {t('vf.px', { value: fmt.num(v) })}"
                  onclick={() => (size = v)}
                  class="choice min-h-10 justify-center text-small tabular-nums {size === v ? 'font-semibold' : 'font-medium'}"
                >
                  {fmt.num(v)}
                </button>
              {/each}
            </div>
          </div>
        </div>

        <div class="flex min-h-44 items-center overflow-hidden rounded-control border border-line bg-surface px-2 py-3">
          <p data-selectable class="m-0 px-3 leading-[1.12] [overflow-wrap:anywhere] text-specimen" style:font-family={font.previewFamily ?? 'inherit'} style:font-size="{size}px" style:font-variation-settings={fvs}>
            {text}
          </p>
        </div>

        <div class="flex flex-col gap-1">
          {#each axes as a (a.tag)}
            <div class="flex items-center gap-3.5">
              <label for="ax-{id}-{a.tag}" class="flex w-[130px] shrink-0 flex-col gap-0.5">
                <span class="text-body font-semibold text-fg">{label(a)}</span>
                <span class="font-mono text-caption text-accent-text tabular-nums">{a.tag} · {fmt.num(a.min)}–{fmt.num(a.max)}</span>
              </label>
              <input
                id="ax-{id}-{a.tag}"
                type="range"
                min={a.min}
                max={a.max}
                step={a.max - a.min <= 2 ? 0.01 : a.tag === 'wdth' ? 0.5 : 1}
                value={pos[a.tag]}
                oninput={(e) => setAxis(a.tag, parseFloat((e.currentTarget as HTMLInputElement).value))}
                class="h-11 min-w-0 flex-1 cursor-pointer accent-[var(--ftn-accent)]"
              />
              <span class="min-w-14 shrink-0 text-right text-heading font-semibold whitespace-nowrap text-fg tabular-nums">{valueText(a, pos[a.tag])}</span>
            </div>
          {/each}
        </div>

        {#if info.instances.length}
          <div class="flex flex-col gap-2">
            <span class="text-small text-fg-muted">{t('vf.instances')}</span>
            <div class="flex flex-wrap gap-1.5">
              {#each info.instances as inst, i (i)}
                {@const on = instanceOn(inst.coords)}
                <button type="button" aria-pressed={on} onclick={() => font && (positions[font.id] = { ...inst.coords })} class="choice min-h-9 px-3 text-small whitespace-nowrap {on ? 'font-semibold' : 'font-medium'}">
                  {inst.name || '—'}
                </button>
              {/each}
            </div>
          </div>
        {/if}

        <div class="flex items-center justify-between gap-2.5 rounded-control border border-line bg-surface py-1.5 pr-1.5 pl-3.5">
          <code class="min-w-0 font-mono text-small [overflow-wrap:anywhere] text-code-text">{cssLine}</code>
          <Button size="sm" icon={copied ? 'checkCircle' : 'copy'} class="shrink-0" onclick={copy}>{copied ? t('vf.copied') : t('vf.copy')}</Button>
          <span role="status" class="sr-only">{copied ? t('vf.copied') : ''}</span>
        </div>
      </section>

      <div class="flex min-w-0 flex-[1_1_300px] flex-col gap-4">
        <section aria-labelledby="det-{id}" class="bg-card shadow-card flex flex-col gap-3.5 rounded-card border border-line p-card">
          <div class="flex items-center gap-2.5">
            <Icon name="info" size={18} class="text-fg-muted" />
            <h2 id="det-{id}" class="m-0 font-display text-heading font-semibold text-fg">{t('vf.details')}</h2>
          </div>
          <dl class="m-0 grid grid-cols-2 gap-2">
            {#each stats as [l, v] (l)}
              <div class="flex flex-col gap-1 rounded-chip border border-line bg-sunken px-3 py-2.5">
                <dt class="text-caption text-fg-subtle">{l}</dt>
                <dd class="m-0 font-display text-[20px] leading-tight font-semibold text-fg tabular-nums">{v}</dd>
              </div>
            {/each}
          </dl>
          {#if tables.length}
            <span class="text-small leading-normal text-fg-muted">{t('vf.tables', { list: fmt.list(tables) })}</span>
          {/if}
        </section>

        <section aria-labelledby="exp-{id}" class="bg-card shadow-card flex flex-col gap-3 rounded-card border border-line p-card">
          <div class="flex items-center gap-2.5">
            <Icon name="layers" size={18} class="text-fg-muted" />
            <h2 id="exp-{id}" class="m-0 font-display text-heading font-semibold text-fg">{t('vf.exportTitle')}</h2>
          </div>
          <div role="radiogroup" aria-labelledby="exp-{id}" class="flex flex-col gap-2">
            {#each exportsList as e (e.id)}
              {@const on = exportKind === e.id}
              <button
                type="button"
                role="radio"
                aria-checked={on}
                disabled={e.id === 'all' && !info.instances.length}
                onclick={() => (exportKind = e.id)}
                class="choice min-h-[58px] gap-3 px-3 py-2.5 text-left disabled:opacity-50"
              >
                <span aria-hidden="true" class="size-[18px] shrink-0 rounded-full {on ? 'bg-accent shadow-[inset_0_0_0_5px_var(--ftn-selected),0_0_0_1px_var(--ftn-accent)]' : 'border-[1.5px] border-line-strong'}"></span>
                <span class="flex min-w-0 flex-col gap-0.5">
                  <span class="text-body font-semibold text-fg">{e.title}</span>
                  <span class="text-small text-fg-muted">{e.sub}</span>
                </span>
              </button>
            {/each}
          </div>
          <Button variant="primary" size="lg" icon="plus" full class="mt-1" onclick={addToConversion}>{t('vf.cta')}</Button>
        </section>
      </div>
    </div>
  {/if}
</div>
