# TeamForge GO — Pokemon GO PvP Team Generator (Flask web app)

> **Hosting:** Personal project by Clifton Tan. Only the author hosts the public version. Do not host, deploy, or operate a public copy — see [LICENSE](../LICENSE).
A full web app version of the PvP Team Generator, with **user
accounts** so other people can sign up, sign in, and see their own
saved teams and box on multiple devices.

This is the server version. The repo also has `web/` — a static
GitHub Pages version that saves teams in the browser only, with no
sign-in and no sync. Use this `webapp/` version when accounts and
multi-device sync matter.

## What it does

- All 11 Daydream Destinations formats (Little, Great, Ultra,
  Master, Mega Great/Ultra/Master, Mountain, Holiday, Fighting,
  Jungle Cups), Balanced / Meta / Spice / ABB / ABA / Budget teams
  from live PvPoke rankings in `../generated_teams.json`.
  ABB: the two backline Pokemon share a type (first lures the
  counter, second sweeps). ABA: lead and closer share a type, the
  switch covers it — except Fighting Cup, which has no ABA team
  (every Pokemon there is Fighting-type, so the switch can never
  be a different type). Budget: no Legendary, Mythical, Mega,
  Shadow or Ultra Beast Pokemon.
- Anyone can generate teams, reroll, and view rankings without an
  account. Reroll fetches in the background and swaps only the
  team and threat sections in place — no full page reload.
  Register / sign in / sign out is only needed to save teams and
  to build from your own box. Passwords are hashed with
  Werkzeug (`generate_password_hash`) and never stored in plain text.
- Anchor: type a Pokemon (e.g. Quagsire) and the team is built
  around it — it takes whichever role it scores best in, and the
  other two are picked from the format's meta pool by role score
  and type diversity, still following the chosen style (ABB/ABA
  sharing rules, Budget eligibility, Spice's top-5 exclusion).
  Reroll keeps the anchor and re-rolls only the other two. If the
  anchor is not in that format's pool, or breaks the style's rule
  (e.g. a Legendary anchor with Budget), the site says so and
  shows a normal team instead — it never silently swaps forms
  (anchoring "Sableye (Mega)" in Great League falls back rather
  than becoming Sableye (Shadow)). With "Build from my box" the
  anchor must be one you own.
- My Box: add one by one, paste a list, or upload a CSV (Name
  required, CP/Form when present). CP is checked against each
  league cap; species-only matches are flagged "form unconfirmed".
  "Build from my box" generates teams only from what you own.
- Saved Teams: save, rename, annotate, delete. Each user sees
  only their own teams and box — every query filters on `user_id`.
- Rankings per format, and "Watch out for" dropdowns with
  type-chart-based advice (which team member is the best answer,
  which move hits super-effectively). That advice is type-chart
  based, not a full PvPoke simulation.

## Why multi-device works here

Accounts + a server database. When you sign in on a phone, a
laptop, or another computer, the server looks up *your* rows in
the database and shows them. Nothing is stored in
browser localStorage for saved data, so clearing one browser does
not lose your teams. In production the database is Postgres
(Neon, free tier) via the `DATABASE_URL` env var; locally, with
no `DATABASE_URL` set, the app falls back to SQLite in
`instance/app.db`.

## Run locally

```bash
cd webapp
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
flask --app app run --debug
# or: python3 run.py
```

Open http://127.0.0.1:5000 and generate a team — no account needed.
Create an account only to save teams and upload your box.
The app needs `../generated_teams.json` at the repo root — if it
is missing, the app fails fast and tells you to run
`python3 fetch_pvpoke.py` then `python3 generator.py` from the
repo root first.

Set a real secret key in production:

```bash
export SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
```

The built-in dev default (`dev-only-change-me-in-production`) is
only for local testing — anyone who knows it could forge sessions.

## Deploy on Render (free tier)

1. Push this repo to GitHub.
2. In Render: New > Blueprint, connect the repo, and point it at
   `webapp/render.yaml` — or create a Web Service manually with
   Root Directory `webapp`, Build Command
   `pip install -r requirements.txt`, Start Command
   `gunicorn app:app --bind 0.0.0.0:$PORT`.
3. Render generates a `SECRET_KEY` for you (see `render.yaml`).
4. For persistent accounts and boxes, create a free Postgres
   database (the live site uses Neon) and set its pooled
   connection string as the `DATABASE_URL` env var on the Render
   service. Without it the app falls back to SQLite on Render's
   ephemeral disk, and every deploy wipes all accounts, boxes,
   and saved teams.
5. Open the Render URL, create an account, and use it from any device.

## Honest limitations

- **SQLite on a server can reset.** On Render's free tier the
  SQLite file lives on the server's ephemeral disk, so it is
  lost on a redeploy or restart. That is why production uses
  Postgres (Neon, free tier) via `DATABASE_URL` — deploys no
  longer touch accounts, boxes, or saved teams (verified
  Dec 9, 2026: a test account, box, and saved team all survived
  a redeploy). Local dev still runs on SQLite with no setup.
- **No password reset by email.** There is no email service in
  this app, so a forgotten password cannot be reset yet. That is
  a deliberate scope cut, not a bug to hide.
- **No screenshot OCR.** The static demo reads screenshots in
  the browser; this server version takes CSV / paste only.
- **Meta is a snapshot.** Teams come from
  `generated_teams.json`, regenerated by the CLI project. The
  app does not re-fetch PvPoke on every request.

## Stack

Python 3.11+, Flask, Werkzeug, `psycopg` for Postgres (when
`DATABASE_URL` is set) or stdlib `sqlite3` locally. No ORM, no
paid services. See `app.py`, `db.py`, `typechart.py` — each file
is short and commented for a portfolio review.
