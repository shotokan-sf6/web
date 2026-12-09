<script lang="ts">
  // Error page (2026-12-09): says what went wrong in plain words and where to go next, instead of the bare framework 404.
  import { page } from '$app/stores';
  const missing = $derived($page.status === 404);
</script>

<h1>{missing ? 'Page not found' : 'Something went wrong'}</h1>
<p class="lede">{missing
  ? `Nothing lives at ${$page.url.pathname}. The link may be old: set pages moved to short keys on 2026-12-08.`
  : `The page failed to load (error ${$page.status}). Reload to try again; if it keeps failing, the site may be updating.`}</p>
<ul class="next">
  <li><a href="/sets">Find a set</a> by player or replay ID</li>
  <li><a href="/players">Browse players</a></li>
  <li><a href="/">Back to the home page</a></li>
</ul>

<style>
  .lede { max-width: 62ch; }
  .next { padding-left: 1.1em; line-height: 1.9; }
</style>
