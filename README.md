# Pokémon GO PvP Team Generator

A coding project that generates meta battle teams from **live PvPoke
rankings** — not a hand-written tier list.

> **Hosting:** This is a personal project by Clifton Tan. Only the
> author hosts the public web app. Please do not host, deploy, or
> operate a public copy — see [LICENSE](LICENSE).

Data source: [pvpoke/pvpoke](https://github.com/pvpoke/pvpoke) on GitHub,
the open-source battle simulator behind pvpoke.com. PvPoke simulates
every matchup with each Pokémon's most-used moveset and scores it
0–100. This project downloads those pre-computed rankings and builds
3-Pokémon teams from them.

## Current season

**GO Battle League: Daydream Destinations — Season 29**
**Dec 1, 2026 – Mar 2, 2027**, rotations at 1:00 p.m. PST.

Every open league this season is a **Mega Edition**, so the live
rankings are the `mega` cup files, not the standard `all` files:

| Dates (1pm PST) | Leagues / Cups |
|---|---|
| Dec 1–8 | Great / Ultra / Master League: Mega Edition |
| Dec 8–15 | Great League: Mega Edition, Mountain Cup (GL) |
| Dec 15–22 | Ultra League: Mega Edition, Holiday Cup (GL) |
| Dec 22–29 | Master League: Mega Edition, Holiday Cup (GL) |
| Dec 29–Jan 5 | Great / Ultra / Master League: Mega Edition |
| Jan 5–12 | Great League: Mega Edition, Fighting Cup (GL) |
| Jan 12–19 | Ultra League: Mega Edition, Jungle Cup (GL) |
| Jan 19–26 | Master League: Mega Edition, Master League |
| Jan 26–Feb 2 | Great / Ultra / Master League: Mega Edition |
| Feb 2–9 | Great League: Mega Edition, Master League |
| Feb 9–16 | Ultra League: Mega Edition, Love Cup (GL), 2027 GO EUIC Cup |
| Feb 16–23 | Master League: Mega Edition, Mega Catch Cup (GL), 2027 GO EUIC Cup |
| Feb 23–Mar 2 | Great / Ultra / Master League: Mega Edition, Mega Catch Cup (GL) |

Source: Pokémon GO Hub / Dexerto season schedule, checked 2026-12-05.
The schedule says Mar 2 in one source and Mar 1 in another — the
in-game rotation time (1pm PST) is the reliable anchor.

## Formats covered

| Format | PvPoke cup / CP | #1 on 2026-12-05 |
|---|---|---|
| Little Cup | `little` / 500 | Wynaut — 97.9 |
| Great League | `all` / 1500 | Melmetal — 93.9 |
| Ultra League | `all` / 2500 | Tinkaton — 94.9 |
| Master League | `all` / 10000 | Palkia (Origin) — 98.3 |
| Great League: Mega Edition | `mega` / 1500 | Sableye (Mega) — 94.3 |
| Ultra League: Mega Edition | `mega` / 2500 | Tinkaton — 95.6 |
| Master League: Mega Edition | `mega` / 10000 | Kyogre (Primal) — 99.5 |
| Mountain Cup (GL) | type-filtered Great | Melmetal — 93.9 |
| Holiday Cup (GL) | type-filtered Great | Mimikyu — 93.5 |
| Fighting Cup (GL) | type-filtered Great | Annihilape (Shadow) — 90.2 |
| Jungle Cup (GL) | type-filtered Great | Vigoroth — 91.2 |

Note the trap this project avoids: Little Cup is `little/500`
(#1 Wynaut), **not** `all/500` (#1 Skrelp). And Mega Great League
is `mega/1500` (#1 Mega Sableye), **not** `fantasy/1500`
(#1 Melmetal 97.4 — that's Fantasy Cup).

Love Cup, Mega Catch Cup and the 2027 GO Championship Series Cup
are **not** generated: they are not type-only, they need an explicit
allowlist, and guessing one would invent the meta. They are listed
in the schedule above so the gap is visible.

## How to run

```bash
python3 fetch_pvpoke.py   # downloads live PvPoke rankings + GameMaster
python3 generator.py      # builds teams -> generated_teams.json
```

Stdlib only — no dependencies, no API key. Re-run `fetch_pvpoke.py`
at the start of a season (or after a move rebalance) to refresh.

## How the generator works

`fetch_pvpoke.py` downloads, per format:

- `rankings/{cup}/overall/rankings-{cp}.json`
- `rankings/{cup}/leads|switches|closers/rankings-{cp}.json`
- `gamemaster/pokemon.json` (types, base stats)
- `gamemaster/moves.json` (move types)

`generator.py` then, per format:

1. **Lead** — best score in the *leads* ranking, not overall.
   A great overall Pokémon can be a bad lead.
2. **Safe Switch** — best *switches* score that beats the Lead's
   counters (from PvPoke's `counters` list).
3. **Closer** — best *closers* score that covers what the first
   two still lose to, against the format's top 20.
4. Penalises **shared counters** (two members losing to the same
   Pokémon), duplicate species, duplicate type pairs, and — in
   Mega formats — more than **one Mega per team**.
5. Team score = 0.6 × mean overall + 0.35 × meta coverage −
   penalties. Meta coverage is the share of the top 20 the team
   beats with at least one member.

Six styles per format:

- **Balanced** — role-optimised, as above.
- **Meta** — highest-overall trio with the best coverage.
- **Spice** — no top-5 overall Pokémon; best role scores from ranks 6–30.
- **ABB** — lead A, then safe switch + closer (the two backline
  Pokémon, B + B) share at least one type. The first B lures out
  the opponent's counter to B, the lead A removes that counter,
  the second B sweeps. The duplicate-type penalty is not applied
  here — sharing a type is the point.
- **ABA** — lead A and closer A share at least one type; the safe
  switch B in the middle is a pivot of a different type that
  covers the lead/closer's shared weakness. Exception: Fighting
  Cup has no ABA team — every Pokémon there is Fighting-type, so
  the switch can never be a different type, and no team is
  invented for it.
- **Budget** — same role logic as Balanced, but the pool excludes
  Legendary, Mythical, Mega, Shadow and Ultra Beast Pokémon.
  Legendary/Mythical/Ultra Beast are the species' own GameMaster
  tags; a non-Shadow version of a shadow-eligible species is
  allowed (only the "(Shadow)" form is excluded), and Palkia
  (Origin) is excluded because it is Legendary by tag, not
  because "(Origin)" is blanket-excluded. See `generator.py`
  for the exact rule.

Themed cups filter the **full** Great League list (1,157 entries,
`data/great_league_full.json`) by allowed type, using GameMaster
types — a Fighting-type ranked #200 in open Great League can still
be top-10 in Fighting Cup, so the top-120 snapshot is not enough
for them.

## Honest limitations

- **Coverage is a proxy.** PvPoke's ranking JSON only publishes
  each Pokémon's top 5 matchups and top 5 counters, not the full
  matchup matrix. Coverage % is computed from those top-5 lists,
  so it understates true coverage — especially in themed cups
  (Fighting Cup reads 0% for that reason). Treat it as a
  comparison within a format, not a win-rate prediction.
- **Themed-cup role scores = overall score.** PvPoke does not
  publish a stable cup-specific leads/switches/closers file for
  every themed cup, so those teams are coverage-optimised from
  open Great League scores, not a cup-specific simulation.
- **Movesets are PvPoke's most-used moveset**, not a personal
  recommendation. Two quirks are preserved, not hidden:
  - Wynaut has only one charged move: `Counter / Mirror Coat`
    (PvPoke lists the second slot as `none`).
  - Mega Pokémon list a 4th `*_PLUS` move (e.g. Mega Sableye:
    `Shadow Claw / Foul Play / Dazzling Gleam / Night Shade+`) —
    the Mega-boosted charged move. In-game you still pick
    1 fast + 2 charged; the PLUS entry is PvPoke's Mega bonus.
- **Rankings move.** PvPoke regenerates them after move changes
  (the Dec 1 Daydream Destinations rebalance is already in the
  snapshot in `data/`). If a team looks stale, re-run the fetch.

## Files

```
fetch_pvpoke.py          download live PvPoke data
generator.py             team-building logic
data/pvpoke_snapshot.json    top-120 per format/category + GameMaster types
data/great_league_full.json full Great League overall list (themed cups)
generated_teams.json     all teams, top-10s, scores (machine-readable)
```

## Generated teams (Balanced, 2026-12-05)

See `generated_teams.json` for all styles. Headline Balanced teams:

- **Little Cup:** Hoothoot / Wynaut / Bronzor
- **Great:** Clefable / Mimikyu / Rillaboom
- **Ultra:** Seismitoad / Jellicent / Corviknight
- **Master:** Marshadow / Palkia (Origin) / Dialga (Origin)
- **Mega Great:** Florges / Sableye (Mega) / Stunfisk (Galarian)
- **Mega Ultra:** Empoleon (Shadow) / Clefable / Virizion
- **Mega Master:** Rayquaza (Mega) / Zacian (Crowned Sword) / Kyogre (Primal)
- **Mountain:** Quagsire / Stunfisk (Galarian) / Corviknight (Shadow)
- **Holiday:** Altaria / Corviknight / Vigoroth (Shadow)
- **Fighting:** Machamp (Shadow) / Flamigo / Kommo-o
- **Jungle:** Vigoroth (Shadow) / Stunfisk / Rillaboom
