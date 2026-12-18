<script lang="ts">
  import { ABOUT } from '$lib/about';
  const sections = [...new Set(ABOUT.map((a) => a.section))];
</script>

<h1>About SHOTOKAN</h1>
<p class="muted">How the system behind these reviews works, how it reads the game and players, and which habits it thinks matter most.</p>
{#each sections as sec}
  <h2>{sec}</h2>
  <div class="grid">
    {#each ABOUT.filter((a) => a.section === sec) as a}
      <div class="card"><h3>{#if a.href}<a href={a.href}>{a.title}</a>{:else}{a.title}{/if}</h3><p class="small">{a.body}</p>{#if a.list}<ul class="small">{#each a.list as li}<li>{li}</li>{/each}</ul>{/if}</div>
    {/each}
  </div>
{/each}
