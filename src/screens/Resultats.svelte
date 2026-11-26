<script lang="ts">
  import Icon from '../components/Icon.svelte';
  import Button from '../components/Button.svelte';
  import Tabs from '../components/Tabs.svelte';
  import EmptyState from '../components/EmptyState.svelte';
  import { t, fmt } from '../lib/i18n/index.svelte';
  import { session, isComparable, resultSummary } from '../lib/state/session.svelte';
  import { ui } from '../lib/state/ui.svelte';
  import { faceRules, highlight, tailwindSnippet } from '../lib/css';
  import { reveal } from '../lib/platform';

  const id = $props.id();
  const r = $derived(session.results);
  let tab = $state<'css' | 'tw'>('css');
  let copied = $state(false);

  const rows = $derived(
    (r?.sources ?? []).map((s) => {
      const outs = r!.outputs.filter((o) => o.sourceId === s.id);
      return { ...s, outs };
    }),
  );
  // Gain affiché seulement quand il compare des fichiers complets ; le total compte tous les fichiers écrits.
  const summary = $derived(r ? resultSummary(r) : { files: 0, total: 0, gain: null });
  const formatsUsed = $derived([...new Set((r?.outputs ?? []).map((o) => o.format.toUpperCase()))]);
  const anyVariable = $derived((r?.outputs ?? []).some((o) => o.variable));
  const meta = $derived(
    [t('res.meta', { files: t('res.filesCount', { count: summary.files }), formats: fmt.list(formatsUsed) }), anyVariable ? t('res.axesKept') : '']
      .filter(Boolean)
      .join(' · '),
  );
  const code = $derived(r ? (tab === 'css' ? (r.css ?? '') : tailwindSnippet(r.outputs, t('res.twComment'))) : '');
  const lines = $derived(highlight(code.trimEnd()));
  const ruleCount = $derived(r ? faceRules(r.outputs).length : 0);
  const WARNINGS: Record<string, string> = { otfVariable: 'conv.warnOtfVariable', eotStatic: 'conv.warnEotStatic', mergeLayoutStatic: 'conv.warnMergeLayout' };
  const COLORS = { k: 'text-code-keyword', p: 'text-code-property', s: 'text-code-string', x: 'text-code-text', m: 'text-code-comment' };
  const codeTabs = [
    { key: 'css' as const, label: 'CSS' },
    { key: 'tw' as const, label: 'Tailwind v4' },
  ];
  // Retrait du texte replié : une ligne longue qui passe à la ligne s'aligne sous son propre contenu, décalée de 2 caractères.
  const indentOf = (ln: { text: string }[]) => (ln.map((p) => p.text).join('').match(/^ */)?.[0].length ?? 0) + 2;
  // Écart de poids : négatif = plus léger (succès) ; nul ou positif = donnée neutre, sans qualificatif.
  const deltaClass = (x: number) => (x < -0.005 ? 'text-success' : 'text-fg-muted');
  const destShort = $derived(r ? (session.home && r.dest.startsWith(session.home) ? '~' + r.dest.slice(session.home.length) : r.dest) : '');

  async function copy() {
    try {
      await navigator.clipboard.writeText(code);
      copied = true;
      setTimeout(() => (copied = false), 1600);
    } catch {
      copied = false;
    }
  }
</script>

<div class="@container mx-auto flex w-full max-w-[1240px] flex-col gap-5 px-page pt-6 pb-8">
  {#if !r}
    <header class="flex flex-col gap-1.5">
      <h1 class="m-0 font-display text-display font-semibold text-fg">{t('res.title')}</h1>
    </header>
    <EmptyState icon="layers" title={t('res.emptyTitle')} body={t('res.emptyBody')} class="min-h-[360px]">
      <Button variant="primary" icon="convert" onclick={() => ui.go('conversion')}>{t('vf.goConvert')}</Button>
    </EmptyState>
  {:else}
    <header class="flex flex-wrap items-end justify-between gap-x-4 gap-y-3">
      <div class="flex min-w-0 flex-col gap-1.5">
        <h1 class="m-0 font-display text-display font-semibold text-fg">{t('res.heading', { count: rows.length })}</h1>
        <p class="m-0 text-body text-fg-muted">{meta}</p>
      </div>
      <div class="flex flex-wrap gap-2.5">
        <Button icon="folder" onclick={() => reveal(r.cssPath ?? r.outputs[0]?.path ?? r.dest)}>{t('res.open')}</Button>
        <Button
          variant="primary"
          icon="plus"
          onclick={() => {
            session.newSession();
            ui.go('conversion');
          }}>{t('res.newConversion')}</Button
        >
      </div>
    </header>

    <!-- Bilan global, au-dessus du détail des fichiers -->
    <section aria-labelledby="sum-{id}" class="bg-card shadow-card overflow-hidden rounded-card border border-line">
      <h2 id="sum-{id}" class="sr-only">{t('res.summary')}</h2>
      <dl class="m-0 grid gap-px bg-line" style:grid-template-columns="repeat({summary.gain !== null ? 3 : 2}, minmax(0, 1fr))">
        {#if summary.gain !== null}
          <div class="bg-card flex flex-col gap-1 px-5 py-4">
            <dt class="text-small text-fg-muted">{t('res.gainLabel')}</dt>
            <dd class="m-0 font-display text-[26px] leading-tight font-semibold tabular-nums {summary.gain < -0.005 ? 'text-success' : 'text-fg'}">{fmt.pct(summary.gain)}</dd>
            <dd class="m-0 text-caption text-fg-subtle">{t('res.gainHint')}</dd>
          </div>
        {/if}
        <div class="bg-card flex flex-col gap-1 px-5 py-4">
          <dt class="text-small text-fg-muted">{t('res.statTotal')}</dt>
          <dd class="m-0 font-display text-[26px] leading-tight font-semibold text-fg tabular-nums">{fmt.size(summary.total)}</dd>
          <dd class="m-0 text-caption text-fg-subtle">{t('res.filesCount', { count: summary.files })}</dd>
        </div>
        <div class="bg-card flex min-w-0 flex-col gap-1 px-5 py-4">
          <dt class="text-small text-fg-muted">{t('res.statFolder')}</dt>
          <dd class="m-0 font-mono text-small leading-snug [overflow-wrap:anywhere] text-fg">{destShort}</dd>
        </div>
      </dl>
    </section>

    <div class="grid grid-cols-1 items-start gap-5 @min-[900px]:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)]">
      <section aria-labelledby="files-{id}" class="bg-card shadow-card min-w-0 overflow-hidden rounded-card border border-line">
        <div class="flex items-center gap-2.5 border-b border-line px-4 py-3.5">
          <Icon name="doc" size={18} class="text-fg-muted" />
          <h2 id="files-{id}" class="m-0 flex-1 font-display text-heading font-semibold text-fg">{t('res.files')}</h2>
          <span class="text-small text-fg-subtle tabular-nums">{t('res.filesCount', { count: summary.files })}</span>
        </div>
        <ul class="m-0 list-none p-0">
          {#each rows as s (s.id)}
            <li class="flex flex-col gap-2.5 border-b border-line px-4 py-3 last:border-b-0">
              <div class="flex min-w-0 items-center gap-3">
                <span aria-hidden="true" class="flex size-10 shrink-0 items-center justify-center rounded-chip border border-line bg-elevated text-[18px] text-fg" style:font-family={s.previewFamily ?? 'inherit'}>Aa</span>
                <div class="flex min-w-0 flex-1 flex-col gap-0.5">
                  <span class="truncate text-body font-semibold text-fg">{s.family}</span>
                  <span class="text-small [overflow-wrap:anywhere] text-fg-muted">
                    {s.mergedFrom ? t('res.fromMerged', { count: s.mergedFrom.length, files: fmt.list(s.mergedFrom) }) : t('res.from', { file: s.name })} · <span class="whitespace-nowrap tabular-nums">{fmt.size(s.size)}</span>
                  </span>
                </div>
              </div>
              <div class="flex flex-wrap gap-1.5 pl-[52px]">
                {#each s.outs as o (o.path)}
                  {@const whole = isComparable(o, s)}
                  <button
                    type="button"
                    onclick={() => reveal(o.path)}
                    title={t('res.reveal', { name: o.name })}
                    class="inline-flex min-h-8 items-center gap-2 rounded-chip bg-sunken px-2.5 text-small whitespace-nowrap shadow-[inset_0_0_0_1px_var(--ftn-border-strong)] transition-shadow duration-150 ease-standard tabular-nums hover:shadow-[inset_0_0_0_1px_var(--ftn-text-secondary)]"
                  >
                    <span class="font-semibold text-accent-text">{o.format.toUpperCase()}</span>
                    {#if !whole}<span class="text-fg">{o.styleName || t('conv.static')}</span>{/if}
                    <span class="text-fg">{fmt.size(o.size)}</span>
                    {#if whole}<span class="font-semibold {deltaClass(o.size / s.size - 1)}">{fmt.pct(o.size / s.size - 1)}</span>{/if}
                  </button>
                {/each}
              </div>
            </li>
          {/each}
        </ul>
        {#if r.warnings.length || r.failures.length}
          <div class="flex flex-col gap-2 border-t border-line bg-sunken px-4 py-3.5">
            <h3 class="m-0 text-small font-semibold text-fg">{t('res.notes')}</h3>
            {#each r.failures as f, i (i)}
              <p class="m-0 flex items-start gap-2 text-small text-error"><Icon name="alert" size={16} class="mt-px shrink-0" />{f.name} · {t(f.error)}</p>
            {/each}
            {#each r.warnings as w, i (i)}
              <p class="m-0 flex items-start gap-2 text-small text-warning">
                <Icon name="info" size={16} class="mt-px shrink-0" />{t(WARNINGS[w.code] ?? 'conv.warnEotStatic', { file: w.file })}
              </p>
            {/each}
          </div>
        {/if}
      </section>

      <section aria-labelledby="code-{id}" class="min-w-0 overflow-hidden rounded-card border border-line bg-sunken">
        <h2 id="code-{id}" class="sr-only">{t('res.codeTabs')}</h2>
        <div class="flex flex-wrap items-center gap-x-2 gap-y-1 border-b border-line pt-1.5 pr-1.5 pl-2">
          <Tabs tabs={codeTabs} bind:value={tab} id="code-{id}" labelledby="code-{id}" class="flex-1" onchange={() => (copied = false)} />
          <span class="mb-1 text-caption whitespace-nowrap text-fg-subtle tabular-nums">{t('res.cssRules', { count: ruleCount })}</span>
          <Button size="sm" icon={copied ? 'checkCircle' : 'copy'} class="mb-1" onclick={copy}>{copied ? t('res.copied') : t('res.copy')}</Button>
          <span role="status" class="sr-only">{copied ? t('res.copied') : ''}</span>
        </div>
        <!-- Lignes longues repliées (retrait suspendu) : tout reste lisible ; la copie prend le code d'origine, sans retours ajoutés. -->
        <div role="tabpanel" id="code-{id}-panel" aria-labelledby="code-{id}-tab-{tab}" tabindex="0" class="max-h-[560px] overflow-auto py-3">
          <pre data-selectable class="m-0 font-mono text-[13px] leading-[1.6] text-code-text">{#each lines as ln, i (i)}{@const ind = indentOf(ln)}<span class="flex gap-4 pr-4"><span aria-hidden="true" class="w-[34px] shrink-0 text-right text-fg-subtle tabular-nums select-none">{i + 1}</span><code class="min-w-0 flex-1 font-[inherit] whitespace-pre-wrap [overflow-wrap:anywhere]" style:padding-left="{ind}ch" style:text-indent="-{ind}ch">{#each ln as p, j (j)}<span class={COLORS[p.k]}>{p.text}</span>{/each}</code></span>{/each}</pre>
        </div>
      </section>
    </div>
  {/if}
</div>
