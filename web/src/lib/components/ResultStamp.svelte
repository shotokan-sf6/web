<script lang="ts">
  // The result stamp (DESIGN.md): the set score pressed in headband red, with the result in words so colour never
  // carries it alone. `won` is from the named player's side (player one on set pages).
  let { score, won, who }: { score: string; won: boolean; who: string } = $props();
</script>

<div class="stamp" role="img" aria-label={`${who} ${won ? 'won' : 'lost'} ${score}`}>
  <div><span class="s num">{score}</span><span class="w">{won ? 'Won' : 'Lost'}</span></div>
</div>

<style>
  .stamp { flex: none; width: 80px; height: 80px; border: 3px solid var(--stamp); border-radius: 50%; color: var(--stamp);
    display: grid; place-items: center; text-align: center; transform: rotate(-8deg); }
  .stamp > div { display: flex; flex-direction: column; align-items: center; line-height: 1; }
  .s { font-size: 1.3rem; font-weight: 700; letter-spacing: -0.04em; }
  .w { font-family: var(--font-display); font-weight: 700; font-size: .8rem; margin-top: 3px; }
  @media (max-width: 700px) { .stamp { width: 64px; height: 64px; } .s { font-size: 1.05rem; } .w { font-size: .72rem; } }
</style>
