# Pokémon GO PvP Team Generator — web version

> **Hosting:** Personal project by Clifton Tan. Only the author hosts the public version. Do not host, deploy, or operate a public copy — see [LICENSE](../LICENSE).
A standalone static web app for the Pokémon GO PvP Team Generator. No build
step, no dependencies except Google Fonts (Archivo + IBM Plex Mono). Vanilla
HTML / CSS / JavaScript.

It is the web front-end for the Python project in the repo root
(`fetch_pvpoke.py` + `generator.py`), styled like the original web demo
(navy `#0A2438`, teal `#0E7C7B`, yellow `#FFCB05`, coral `#E4572E`).

## Run it locally

```bash
cd ..   # the repo root, ~/workspace/pokemon-go-pvp-generator
python3 -m http.server
# open http://localhost:8000/web/
```

Do **not** open `index.html` directly as a file (`file://`) — the browser
blocks the data fetch and the page will show an error telling you to run a
local server instead.

## GitHub Pages

Repo Settings → Pages → Build and deployment → Source: **Deploy from a
branch** → Branch: `main`, Folder: **`/web`**. The site is then served at
`https://Cliftan.github.io/pokemon-go-pvp-generator/web/`.

## How the data is loaded

`app.js` fetches `../generated_teams.json` (relative path) at load time.
That file is the single source of truth for teams, top-10s, movesets and
scores — it is **not** copied into `app.js`. The only data embedded in
`app.js` is the 18-type chart and a move→type map for the moves used in the
data (both from PvPoke's GameMaster data), which the "Watch out for" plans
need to run without a server.

To refresh the meta, re-run `python3 fetch_pvpoke.py && python3 generator.py`
in the repo root and commit the regenerated `generated_teams.json`.

## What it does

- **11 formats** — Little Cup, Great, Ultra, Master, Mega Great, Mega Ultra,
  Mega Master, Mountain, Holiday, Fighting and Jungle Cups — with CP caps and
  season dates for Daydream Destinations, Season 29 (Dec 1, 2026 – Mar 2, 2027).
- **Balanced / Meta / Spice** styles from `generated_teams.json`, plus
  **Reroll**, which cycles Balanced → Meta → Spice → Top-10 mixes. The mixes
  are assembled only from that format's PvPoke top 10, by lead / switch /
  closer scores. Nothing is invented.
- **Team cards** — Lead / Safe Switch / Closer with types, PvPoke overall
  score, moveset and stat product, plus a copy-team button.
- **"Watch out for" dropdowns** — the format's top-10 threats not on your
  team, each with a plan: which team member is the best answer and which of
  its moves hits super-effectively, plus shield / swap advice and which
  teammates to keep away. These plans are computed from the 18-type chart
  and your team's real movesets — type-chart based, **not** a full PvPoke
  simulation.
- **Build from my box** — paste names (one per line, optional CP after a
  comma) or upload a CSV (Name column required, CP and Form used when
  present). Names are matched against the format pool, handling
  "Stunfisk (Galarian)" vs "Galarian Stunfisk" spellings; a species-only
  match is flagged **form unconfirmed**. CP is checked against the league
  cap. "Build a team from my box" only uses Pokémon you own; if you own
  fewer than 3 eligible Pokémon in a format it says so instead of inventing
  a team. **No screenshot upload / OCR in this version** — paste or CSV only.
- **Saved teams** — save the current team with a name, load or delete it.
- **Rankings table** — PvPoke overall top 10 per format with scores and
  movesets.

## No sign-in, no shared database — read this

This static version has **no server, no sign-in and no shared database**.
Saved teams and your box are stored in the visitor's own browser
(`localStorage`) — per user, per device. They do not sync between devices
and nobody else can see them. If you want accounts, shared saves, or
server-side sign-in, that is a different (hosted, full-stack) build — this
folder deliberately is not that.
