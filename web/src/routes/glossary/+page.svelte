<script lang="ts">
  // Glossary (2026-12-04): the terms the site uses and how its numbers are calculated. The text is the API's
  // /glossary, the same text the MCP server serves (api/app/mcp_glossary.py), so the two can't drift apart.
  import { api } from '$lib/api';
  import { md } from '$lib/md';
  import Loading from '$lib/components/Loading.svelte';
  import TocLayout from '$lib/components/TocLayout.svelte';

  let data = $derived(api('/glossary'));
  const TITLES: Record<string, string> = { terms: 'Terms', spectra: 'Spectra', labels: 'Style labels', scoring: 'How scores are calculated',
    archetypes: 'Archetypes and set styles', situations: 'Where damage was taken' };
  // a topic's text can hold several "# Heading" sections: split them so each gets a heading
  function sections(text: string): { title: string | null; body: string }[] {
    const out: { title: string | null; body: string }[] = [];
    let cur: { title: string | null; body: string } = { title: null, body: '' };
    for (const line of text.split('\n')) {
      const m = /^# (.+)$/.exec(line);
      if (m) { if (cur.title || cur.body.trim()) out.push(cur); cur = { title: m[1], body: '' }; } else cur.body += line + '\n';
    }
    out.push(cur);
    return out;
  }
  const slug = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, '-');
</script>

<svelte:head><title>Glossary · SHOTOKAN</title></svelte:head>
{#await data}<Loading />{:then r}
  {@const topics = r.data}
  <TocLayout items={[['top', 'Return to top'], ...topics.map((t: any): [string, string] => [slug(t.topic), TITLES[t.topic] ?? t.topic])]}>
    <h1 id="top">Glossary</h1>
    <p class="muted">The words the reviews and this site use, and how the numbers behind them are calculated.</p>
    {#each topics as t}
      <section id={slug(t.topic)}>
        {#each sections(t.text) as sec, i}
          {#if i === 0}<h2>{TITLES[t.topic] ?? sec.title ?? t.topic}</h2>{#if sec.title && TITLES[t.topic]}<p class="muted small">{sec.title}</p>{/if}
          {:else}<h3>{sec.title}</h3>{/if}
          <div class="card prose">{@html md(sec.body)}</div>
        {/each}
      </section>
    {/each}
  </TocLayout>
{:catch e}<Loading error={e} />{/await}

<style>
  section { margin-bottom: var(--gap, 16px); }
  .prose :global(li) { margin: 4px 0; }
</style>
