// The character filter's first choice on a player's tabs (2026-12-28): the character of their newest reviewed game.
// '' = all characters: with one character there is nothing to pick, and an older API doesn't send latest_character.
export const defaultChar = (p: any): string => {
  const cs = (p?.by_character ?? []).map((c: any) => c.character);
  return cs.length > 1 && cs.includes(p.latest_character) ? p.latest_character : '';
};
