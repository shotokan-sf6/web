# Reports (`/reports`, `/reports/{id}`)

Standalone write-ups, for example a coaching report comparing two players for a training group. They're written locally as
HTML files, shipped in the snapshot like observations, and never stored in this repo.

- **List** (`/reports`): newest first, with date, players covered, title and summary. The nav shows a **Reports** link only
  when the snapshot has at least one report, so a build without reports looks exactly as before.
- **Report** (`/reports/{id}`): the report's own HTML in a sandboxed frame (`sandbox="allow-same-origin"`, no scripts),
  sized to its content, under a line linking each covered player to their page.
- **Player pages**: the header lists the reports that cover the player ("Reports: ...").

## Writing a report
One self-contained `.html` file per report in the folder named by the publish config's `reports_dir` (a path relative to the
config file, or absolute). Inline CSS only. The publish step skips (and prints) any file with a `<script>` tag, an inline
event handler (`onclick=` ...), an external `src` / `href` / `url()`, a CSS `@import`, or an `iframe` / `object` / `embed` / `form`.

```html
<title>Player A vs Player B: what a higher-MR player does differently</title>
<meta name="shotokan-date" content="2026-11-30">
<meta name="shotokan-players" content="Player A, Player B">
<meta name="shotokan-summary" content="One or two lines for the list page.">
<meta name="shotokan-id" content="player-a-vs-player-b">   <!-- optional; default: the file name without .html -->
```
Player names are matched to players in the snapshot (case-insensitive, other names included); unmatched names are shown
without a link. The id is the URL: lowercase letters, digits and dashes. Reports are left out of anonymized snapshots,
since they name players in free text.

## API
- `GET /api/v1/reports[?player=ID]`: the list (no HTML).
- `GET /api/v1/reports/{id}`: one report's details.
- `GET /api/v1/reports/{id}/html`: the HTML itself, sent with `Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'; img-src data:; ...; frame-ancestors 'self'`, so even a report that slipped past the publish check can't run scripts or load anything.

Snapshots before schema 1.4 have no `reports` table; the API returns an empty list for them.

## Who can see them
Reports are as visible as the rest of the site. While the whole site is behind the shared login, everyone with the login
sees them. For a public site with group-only reports, publish **two snapshots**: a public one from a config without
`reports_dir`, and a group one with it, served by a second container on its own host name (for example `group.` + the
site's name) behind its own login. Protecting only `/reports` and `/api/v1/reports` on a public host isn't recommended:
the nav asks the API whether reports exist on every page, so public visitors would be shown a login prompt.
