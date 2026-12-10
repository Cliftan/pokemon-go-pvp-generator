"""Pokemon GO PvP Team Generator — Flask web app with user accounts.

Run locally:
    python3 -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    flask --app app run --debug
    # or: python3 app.py

Then open http://127.0.0.1:5000. Anyone can generate teams
without an account. Register an account only to save teams
and build from your own box (e.g. a CalcyIV CSV upload).
Each account sees only its own saved teams and box, on any
device it signs in from — that is what the server database is
for. Browser localStorage is not used for saved data here.

Data: ../generated_teams.json at the repo root (built by the
Python CLI project with `python3 fetch_pvpoke.py` then
`python3 generator.py`). If that file is missing the app fails
fast with a clear message instead of serving empty teams.
"""
import csv
import io
import json
import os
import random
import re
from functools import wraps

from flask import (
    Flask, abort, flash, g, redirect, render_template, request,
    session, url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

# IntegrityError covers both backends (sqlite3 and Postgres
# UniqueViolation) — see db.py.
from db import IntegrityError, close_db, get_db, init_db
from typechart import load_move_types, threat_plan

# ---------------------------------------------------------------- data

def _find_data_file():
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(here, "..", "generated_teams.json"),
        os.path.join(here, "generated_teams.json"),
        os.path.join(os.getcwd(), "generated_teams.json"),
        os.path.join(os.getcwd(), "..", "generated_teams.json"),
    ]
    for path in candidates:
        if os.path.exists(path):
            return os.path.abspath(path)
    raise RuntimeError(
        "generated_teams.json not found. From the repo root run "
        "`python3 fetch_pvpoke.py` then `python3 generator.py` first."
    )


DATA_PATH = _find_data_file()
REPO_ROOT = os.path.dirname(DATA_PATH)
with open(DATA_PATH, encoding="utf-8") as fh:
    META = json.load(fh)
FORMATS = META["formats"]
MOVE_TYPES = load_move_types(os.path.join(REPO_ROOT, "data"))

# Format accent colours, matching the Muse space app.
FORMAT_ACCENTS = {
    "little_cup": "#3fa46a",
    "great": "#2e7fc2",
    "ultra": "#8a6d1f",
    "master": "#c0392b",
    "mega_great": "#b7791f",
    "mega_ultra": "#7c5cbf",
    "mega_master": "#8e44ad",
    "mountain_cup": "#6d7c5f",
    "holiday_cup": "#2e8b6e",
    "fighting_cup": "#c2512c",
    "jungle_cup": "#3e7c3a",
}

# Meta snapshot date, as recorded for this project's PvPoke snapshot
# (the generated_teams.json file itself carries no date field).
META_UPDATED = "Dec 2, 2026"

# Team styles, in display order: (label, one-line explainer).
# Definitions live in generator.py; the Flask app only reads the
# pre-built teams from generated_teams.json, never hardcodes them.
STYLES = {
    "balanced": ("Balanced", "Three different types and coverage — the all-rounder."),
    "meta": ("Meta", "Highest-overall trio with the best coverage."),
    "spice": ("Spice", "No top-5 Pokemon; best role scores from ranks 6-30."),
    "abb": ("ABB", "Two in the back share a type; first lures the counter, second sweeps."),
    "aba": ("ABA", "Lead and closer share a type, switch covers it."),
    "budget": ("Budget", "No Legendary, Mythical, Mega or Shadow Pokemon."),
}


def _format_sub(key, fmt):
    """Sub-line for a format card: CP cap plus edition note."""
    cap = fmt["cp_cap"]
    cap_str = f"{cap:,} CP" if cap else "No CP cap"
    if key.startswith("mega_"):
        return f"{cap_str} · Mega allowed"
    if key.endswith("_cup"):
        return f"{cap_str} · Great League Edition"
    return cap_str


def _format_name(key, fmt):
    """Short display name for a format card."""
    label = fmt["label"]
    if key.endswith("_cup"):
        return label.replace(" (Great League Edition)", "")
    return label


# Season dates, from the official Daydream Destinations schedule.
SEASON_DATES = {
    "little_cup": "Little Cup is not in the weekly rotation this season",
    "great": "Dec 1-8, Dec 29-Jan 5, Jan 26-Feb 2, Feb 23-Mar 2",
    "ultra": "Dec 1-8, Dec 29-Jan 5, Jan 26-Feb 2, Feb 23-Mar 2",
    "master": "Dec 1-8, Jan 19-26, Feb 2-9, Feb 23-Mar 2",
    "mega_great": "Dec 1-8, Dec 8-15, Dec 29-Jan 5, Jan 26-Feb 2, Feb 23-Mar 2",
    "mega_ultra": "Dec 1-8, Dec 15-22, Dec 29-Jan 5, Jan 26-Feb 2, Feb 23-Mar 2",
    "mega_master": "Dec 1-8, Dec 22-29, Dec 29-Jan 5, Jan 19-26, Jan 26-Feb 2, Feb 23-Mar 2",
    "mountain_cup": "Dec 8-15",
    "holiday_cup": "Dec 15-22 and Dec 22-29",
    "fighting_cup": "Jan 5-12",
    "jungle_cup": "Jan 12-19",
}

# ---------------------------------------------------------------- app

def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get(
        "SECRET_KEY", "dev-only-change-me-in-production"
    )
    app.config["DATABASE"] = os.environ.get(
        "DATABASE_PATH",
        os.path.join(app.instance_path, "app.db"),
    )
    app.teardown_appcontext(close_db)
    init_db(app)

    # ------------------------------------------------------------ auth
    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                flash("Sign in to use that page.")
                return redirect(url_for("login", next=request.path))
            return view(*args, **kwargs)
        return wrapped

    def current_user():
        if "user_id" not in session:
            return None
        db = get_db()
        return db.execute(
            "SELECT id, username FROM users WHERE id = ?",
            (session["user_id"],),
        ).fetchone()

    app.jinja_env.globals["current_user"] = current_user

    @app.context_processor
    def inject_branding():
        """Format accents / names / sub-lines and nav counts for every page."""
        box_count = 0
        saved_count = 0
        if "user_id" in session:
            try:
                db = get_db()
                box_count = db.execute(
                    "SELECT COUNT(*) AS n FROM box_pokemon WHERE user_id = ?",
                    (session["user_id"],),
                ).fetchone()["n"]
                saved_count = db.execute(
                    "SELECT COUNT(*) AS n FROM saved_teams WHERE user_id = ?",
                    (session["user_id"],),
                ).fetchone()["n"]
            except Exception:
                box_count = 0
                saved_count = 0
        return {
            "format_accents": FORMAT_ACCENTS,
            "format_names": {k: _format_name(k, f) for k, f in FORMATS.items()},
            "format_subs": {k: _format_sub(k, f) for k, f in FORMATS.items()},
            "meta_updated": META_UPDATED,
            "nav_box_count": box_count,
            "nav_saved_count": saved_count,
            "styles": STYLES,
        }

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            username = (request.form.get("username") or "").strip()
            password = request.form.get("password") or ""
            if not username or len(password) < 8:
                flash("Pick a username and a password of at least 8 characters.")
            else:
                db = get_db()
                try:
                    db.execute(
                        "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                        (username, generate_password_hash(password)),
                    )
                    db.commit()
                except IntegrityError:
                    flash("That username is already taken.")
                    return render_template("register.html")
                flash("Account created — sign in.")
                return redirect(url_for("login"))
        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            username = (request.form.get("username") or "").strip()
            password = request.form.get("password") or ""
            db = get_db()
            user = db.execute(
                "SELECT * FROM users WHERE username = ?", (username,)
            ).fetchone()
            if user and check_password_hash(user["password_hash"], password):
                # Keep the team a signed-out visitor just generated, so
                # "Sign in to save this team" actually saves that team.
                kept_team = session.get("current_team")
                kept_reroll = session.get("reroll")
                session.clear()
                if kept_team:
                    session["current_team"] = kept_team
                if kept_reroll:
                    session["reroll"] = kept_reroll
                session["user_id"] = user["id"]
                session["username"] = user["username"]
                return redirect(request.args.get("next") or url_for("generator"))
            flash("Wrong username or password.")
        return render_template("login.html")

    @app.route("/logout")
    def logout():
        session.clear()
        flash("Signed out.")
        return redirect(url_for("login"))

    # ------------------------------------------------------------ helpers
    def pool_for_format(format_key):
        """All Pokemon the generator may use for one format.

        The ranked top-120 pool from generated_teams.json when
        present (the old top-10 + team-members pool is the
        fallback for an older data file). Cached per request: the
        generator page rebuilds this pool once per box row per
        format while counting eligibility, so rebuilding it every
        time made signed-in pages slow."""
        cache = getattr(g, "_pool_cache", None)
        if cache is None:
            cache = g._pool_cache = {}
        if format_key not in cache:
            fmt = FORMATS[format_key]
            if fmt.get("pool"):
                cache[format_key] = list(fmt["pool"])
            else:
                seen = {}
                for p in fmt["top_10"]:
                    seen[p["speciesId"]] = p
                for team in fmt["teams"].values():
                    if not team:
                        # A style can legitimately have no team for a format
                        # (Fighting Cup ABA) — skip it, never crash on None.
                        continue
                    for role in ("lead", "switch", "closer"):
                        p = team[role]
                        seen[p["speciesId"]] = p
                cache[format_key] = list(seen.values())
        return cache[format_key]

    def team_for(format_key, style):
        fmt = FORMATS[format_key]
        team = fmt["teams"].get(style) or fmt["teams"]["balanced"]
        return [team["lead"], team["switch"], team["closer"]], team

    def find_anchor(pool, name):
        """Find the Pokemon an anchor name refers to, in `pool`.

        Exact name first ("Galarian Stunfisk" also matches
        "Stunfisk (Galarian)"). A name with no form in it ("Stunfisk")
        matches the highest-ranked form of that species — but a name
        that names a form ("Sableye (Mega)") never silently swaps to
        a different form ("Sableye (Shadow)"): if that exact form is
        not in this format's pool, it is not found."""
        norm = _norm(name)
        for p in pool:
            if _norm(p["name"]) == norm:
                return p
            if _norm(p["name"].replace("(", " ").replace(")", " ")) == norm:
                return p
        if "(" in name:
            return None
        base = _base_name(name)
        for p in sorted(pool, key=lambda p: -p["overall"]):
            if base and _base_name(p["name"]) == base:
                return p
        return None

    def _is_mega(p):
        # Mega-equivalent: a Mega Evolution or a Primal Reversion
        # (Primal counts as your Mega in GO Battle League). Crowned
        # forms are form changes, not Mega Evolutions, so they do
        # not count against the one-Mega-per-team limit.
        return ("mega" in p["speciesId"] or "primal" in p["speciesId"]
                or "(Mega)" in p["name"] or "(Primal)" in p["name"])

    def _enforce_one_mega(pool, picks):
        """Drop extra Mega-equivalents from `picks`, replacing the
        lowest-overall extra Mega/Primal with the highest-overall
        non-Mega from `pool` that is not already picked and is a
        different base species. Returns a legal trio (or the input
        unchanged if no replacement exists)."""
        picks = list(picks)
        while sum(1 for p in picks if _is_mega(p)) > 1:
            megas = [p for p in picks if _is_mega(p)]
            drop = min(megas, key=lambda p: p["overall"])
            picked_ids = {p["speciesId"] for p in picks}
            picked_base = {_base_species(p["name"]) for p in picks}
            rest = [p for p in sorted(pool, key=lambda p: -p["overall"])
                    if p["speciesId"] not in picked_ids
                    and _base_species(p["name"]) not in picked_base
                    and not _is_mega(p)]
            if not rest:
                break
            picks[picks.index(drop)] = rest[0]
        return picks

    def _base_species(name):
        return name.split("(")[0].strip().lower()

    def anchor_team(pool, format_key, style, anchor):
        """Build a team around one Pokemon (the anchor), picking the
        other two from `pool` by role score and type diversity.

        The anchor takes whichever role (Lead / Safe Switch / Closer)
        it scores best in; the partners fill the other two roles.
        Style rules still apply where they can: ABB needs the back
        two to share a type, ABA needs lead + closer to share one,
        Budget needs all three Budget-eligible (the "budget" flag
        comes from generator.py's GameMaster tags), Spice excludes
        top-5 overall Pokemon. Returns (team, meta, error) — error
        is a human-readable string when no team satisfies the rule,
        and the caller falls back to a normal team.

        Honest limit: the Flask site only has the top-10 + pre-built
        team members per format (no full matchup data), so partners
        are chosen by role score and type diversity, not by simulated
        matchups the way generator.py does it."""
        top5 = {p["speciesId"] for p in FORMATS[format_key]["top_10"][:5]}
        if style == "spice" and anchor["speciesId"] in top5:
            return [], None, (
                f"{anchor['name']} is top-5 in {FORMATS[format_key]['label']}, "
                "and Spice excludes top-5 Pokemon — showing a normal team instead."
            )
        if style == "budget" and not anchor.get("budget", True):
            return [], None, (
                f"{anchor['name']} is not Budget-eligible (Legendary, Mythical, "
                "Mega, Shadow or Ultra Beast) — showing a normal team instead."
            )
        roles = ("lead", "switch", "closer")
        others = [p for p in pool if p["speciesId"] != anchor["speciesId"]]
        best, best_key = None, None
        for anchor_role in roles:
            rest_roles = [r for r in roles if r != anchor_role]
            for i, p1 in enumerate(others):
                for p2 in others[i + 1:]:
                    for a, b in ((p1, p2), (p2, p1)):
                        team = {anchor_role: anchor,
                                rest_roles[0]: a, rest_roles[1]: b}
                        members = [team["lead"], team["switch"], team["closer"]]
                        if len({_base_species(m["name"]) for m in members}) < 3:
                            continue
                        if sum(1 for m in members if _is_mega(m)) > 1:
                            continue
                        if style == "budget" and not all(
                                m.get("budget", True) for m in members):
                            continue
                        if style == "spice" and any(
                                m["speciesId"] in top5 for m in members):
                            continue
                        shared = set()
                        if style == "abb":
                            shared = set(team["switch"]["types"]) & set(team["closer"]["types"])
                            if not shared:
                                continue
                        elif style == "aba":
                            shared = set(team["lead"]["types"]) & set(team["closer"]["types"])
                            if not shared or (set(team["switch"]["types"]) & shared):
                                continue
                        # Role scores, plus a bonus for the shared type
                        # in ABB/ABA and a penalty for duplicated type
                        # pairs in the other styles.
                        key = sum(m[r] for m, r in
                                  ((team["lead"], "lead"), (team["switch"], "switch"),
                                   (team["closer"], "closer")))
                        if style in ("abb", "aba"):
                            key += 3 * len(shared)
                        else:
                            seen = set()
                            for m in members:
                                t = tuple(sorted(m["types"]))
                                if t in seen:
                                    key -= 3
                                seen.add(t)
                        if style == "meta":
                            key += sum(m["overall"] for m in members) / 10.0
                        if best_key is None or key > best_key:
                            best, best_key = members, key
        if best is None:
            return [], None, (
                f"No {STYLES[style][0]} team can be built around "
                f"{anchor['name']} for {FORMATS[format_key]['label']} — "
                "showing a normal team instead."
            )
        meta = {"team_score": round(sum(m["overall"] for m in best) / 3, 1),
                "meta_coverage_pct": None, "shared_counter_penalty": None}
        return best, meta, None

    def reroll_team(format_key, style, anchor=None, pool=None, box=False):
        """A different trio from the format's top 10, seeded by a
        per-format reroll counter in the session. Deterministic for
        a given counter, so refresh does not reshuffle the team.
        With an anchor, the anchor stays and only the other two
        are re-rolled. With `pool` (a box-only reroll), the trio
        is sampled from that pool instead — only Pokemon the user
        owns — and the seed differs so a box reroll is not just a
        repeat of the normal reroll."""
        if pool is None:
            pool = sorted(
                pool_for_format(format_key), key=lambda p: -p["overall"]
            )[:10]
        else:
            # Strongest owned Pokemon first, same top-10 window as
            # a normal reroll so box rerolls stay competitive.
            pool = sorted(pool, key=lambda p: -p["overall"])[:10]
        if len(pool) < 3:
            return team_for(format_key, style)
        count = session.get("reroll", {}).get(format_key, 0)
        rng = random.Random(
            f"{format_key}:{style}:{count}:{'box' if box else 'all'}")
        if anchor is not None:
            # Partners must be different base species from the anchor
            # and from each other (Quagsire + Quagsire (Shadow) is
            # the same species twice, not a team of three). If the
            # anchor is a Mega/Primal, partners must not be — one
            # Mega-equivalent per team. With too few partners (a
            # small owned box), fall through to a plain reroll
            # rather than serving a one-Pokemon team.
            others = [p for p in pool
                      if p["speciesId"] != anchor["speciesId"]
                      and _base_species(p["name"]) != _base_species(anchor["name"])
                      and not (_is_mega(anchor) and _is_mega(p))]
            if len(others) < 2:
                anchor = None
        if anchor is not None:
            first = rng.choice(others)
            second_pool = [p for p in others
                           if _base_species(p["name"]) != _base_species(first["name"])
                           and not (_is_mega(first) and _is_mega(p))]
            if not second_pool:
                # Degenerate pool (essentially never with a top-10):
                # fall through to a plain reroll rather than serving
                # a two-Pokemon team.
                picks = rng.sample(pool, 3)
                picks.sort(key=lambda p: -p["lead"])
                lead = picks[0]
                rest = sorted(picks[1:], key=lambda p: -p["switch"])
                switch, closer = rest[0], rest[1]
                score = round(sum(p["overall"] for p in picks) / 3, 1)
                return [lead, switch, closer], {
                    "team_score": score, "meta_coverage_pct": None,
                    "shared_counter_penalty": None,
                }
            picks = [anchor, first, rng.choice(second_pool)]
            # Anchor keeps its best role; partners take the rest by role score.
            anchor_role = max(("lead", "switch", "closer"),
                              key=lambda r: anchor[r])
            rest_roles = [r for r in ("lead", "switch", "closer") if r != anchor_role]
            rest = sorted([p for p in picks if p is not anchor],
                          key=lambda p: -p[rest_roles[0]])
            team = {anchor_role: anchor, rest_roles[0]: rest[0],
                    rest_roles[1]: rest[1]}
            members = [team["lead"], team["switch"], team["closer"]]
            score = round(sum(p["overall"] for p in members) / 3, 1)
            return members, {"team_score": score,
                             "meta_coverage_pct": None,
                             "shared_counter_penalty": None}
        picks = rng.sample(pool, 3)
        # One Mega-equivalent per team: a random sample from a Mega
        # format's top 10 can easily contain two Megas/Primals.
        picks = _enforce_one_mega(pool, picks)
        # Order by role scores: best lead first, then switch, closer.
        picks.sort(key=lambda p: -p["lead"])
        lead = picks[0]
        rest = sorted(picks[1:], key=lambda p: -p["switch"])
        switch, closer = rest[0], rest[1]
        score = round(sum(p["overall"] for p in picks) / 3, 1)
        return [lead, switch, closer], {
            "team_score": score,
            "meta_coverage_pct": None,
            "shared_counter_penalty": None,
        }

    def threats_for(format_key, team):
        team_ids = {p["speciesId"] for p in team}
        return [p for p in FORMATS[format_key]["top_10"]
                if p["speciesId"] not in team_ids][:5]

    # Box matching -------------------------------------------------
    _FORM_WORDS = {"galarian", "alolan", "hisuian", "paldean", "shadow",
                   "mega", "origin", "altered", "complete", "forme",
                   "crowned", "primal", "white", "black", "busted"}

    def _norm(text):
        return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()

    def _base_name(text):
        words = _norm(text).split()
        return " ".join(w for w in words if w not in _FORM_WORDS)

    def _pool_index(fmt):
        """Name indexes for one format's pool, cached per request.

        exact: normalized name (both "Stunfisk (Galarian)" and
        "Galarian Stunfisk" spellings) -> Pokemon.
        base: form-stripped species name -> the highest-overall
        Pokemon of that species in the pool.
        Built once; the old version rescanned the whole pool (and
        re-sorted it) for every box row, which is what made the
        eligibility counts slow."""
        cache = getattr(g, "_pool_index_cache", None)
        if cache is None:
            cache = g._pool_index_cache = {}
        if fmt not in cache:
            pool = pool_for_format(fmt)
            exact = {}
            for p in pool:
                exact.setdefault(_norm(p["name"]), p)
                exact.setdefault(
                    _norm(p["name"].replace("(", " ").replace(")", " ")), p)
            base = {}
            for p in sorted(pool, key=lambda p: -p["overall"]):
                base.setdefault(_base_name(p["name"]), p)
            cache[fmt] = (exact, base)
        return cache[fmt]

    def match_box_entry(name, fmt):
        """Match a box name to a pool Pokemon.

        Returns (pokemon, status) where status is 'exact',
        'form unconfirmed' (species matches, form does not), or None.
        Same matches as before, just index lookups instead of
        scanning the pool for every row."""
        exact, base_idx = _pool_index(fmt)
        norm = _norm(name)
        if norm in exact:
            return exact[norm], "exact"
        if "(" in name:
            return None, None
        base = _base_name(name)
        if base and base in base_idx:
            return base_idx[base], "form unconfirmed"
        return None, None

    def box_rows():
        db = get_db()
        return db.execute(
            "SELECT * FROM box_pokemon WHERE user_id = ? ORDER BY species_name",
            (session["user_id"],),
        ).fetchall()

    def eligible_counts():
        # Anonymous visitors have no box: report zero, never touch
        # session['user_id'] (box_rows() would raise KeyError).
        if "user_id" not in session:
            return {key: 0 for key in FORMATS}
        counts = {}
        rows = box_rows()
        for key, fmt in FORMATS.items():
            cap = fmt["cp_cap"]
            n = 0
            for row in rows:
                if cap is not None and row["cp"] is not None and row["cp"] > cap:
                    continue
                pokemon, _status = match_box_entry(row["species_name"], key)
                if pokemon:
                    n += 1
            counts[key] = n
        return counts

    # ------------------------------------------------------------ pages
    @app.route("/")
    def index():
        return redirect(url_for("generator"))

    @app.route("/generator", methods=["GET", "POST"])
    def generator():
        # Public: anyone can generate, no account needed. Only
        # /box and /saved require sign-in (see login_required).
        # Reroll uses only a session cookie, so it works anonymous.
        format_key = request.values.get("format", "great")
        style = request.values.get("style", "balanced")
        box_only = request.values.get("box_only") == "1"
        anchor_name = (request.values.get("anchor") or "").strip()
        if format_key not in FORMATS:
            format_key = "great"
        if style not in STYLES:
            style = "balanced"
        # Anchor: one Pokemon the team is built around. It must be in
        # this format's meta pool (or in the user's box when box-only);
        # otherwise fall back to a normal team and say so.
        anchor = None
        if anchor_name:
            anchor = find_anchor(pool_for_format(format_key), anchor_name)
            if not anchor:
                flash(
                    f"Couldn't find {anchor_name} in "
                    f"{FORMATS[format_key]['label']} — showing a normal "
                    "team instead."
                )
                anchor_name = ""
        if FORMATS[format_key]["teams"].get(style) is None:
            # No team satisfies this style's rule for this format
            # (e.g. ABA in Fighting Cup: every Pokemon there is
            # Fighting-type, so the switch can never be a different
            # type). Say so and fall back to Balanced, never serve
            # a silently different team.
            flash(
                f"No {STYLES[style][0]} team can be built for "
                f"{FORMATS[format_key]['label']} — showing a Balanced "
                "team instead."
            )
            style = "balanced"
        if box_only and "user_id" not in session:
            # Signed-out visitor asked for box-only (e.g. by editing
            # the URL): fall back to a normal team, never crash.
            flash("Sign in to build from your box — showing a normal team instead.")
            box_only = False
        if request.method == "POST" and "reroll" in request.form:
            counters = session.get("reroll", {})
            counters[format_key] = counters.get(format_key, 0) + 1
            session["reroll"] = counters
            if box_only:
                # A reroll of a box team must stay inside the box.
                # This was the bug: the reroll form never sent
                # box_only, so rerolling served a random trio from
                # the format's top 10 — Pokemon the user does not
                # own (e.g. a Cramorant in a box that has none).
                owned, error = owned_pool_for_format(format_key)
                if error:
                    flash(error)
                    team, meta = reroll_team(format_key, style, anchor)
                else:
                    reroll_anchor = anchor
                    if reroll_anchor is not None:
                        reroll_anchor = _owned_anchor(owned, reroll_anchor)
                        if reroll_anchor is None:
                            flash(
                                f"{anchor['name']} isn't in your box for "
                                f"{FORMATS[format_key]['label']} — rerolling "
                                "from your box without an anchor."
                            )
                    team, meta = reroll_team(
                        format_key, style, reroll_anchor, pool=owned, box=True)
            else:
                team, meta = reroll_team(format_key, style, anchor)
        elif box_only:
            team, meta, error = box_team(format_key, style, anchor)
            if error:
                flash(error)
                team, meta = team_for(format_key, style)
        elif anchor:
            team, meta, error = anchor_team(
                pool_for_format(format_key), format_key, style, anchor)
            if error:
                flash(error)
                team, meta = team_for(format_key, style)
        else:
            team, meta = team_for(format_key, style)
        # Store the current team in the session so /saved can save it.
        session["current_team"] = {
            "format": format_key, "style": style,
            "lead": team[0], "switch": team[1], "closer": team[2],
        }
        plans = [
            threat_plan(team, t, MOVE_TYPES)
            for t in threats_for(format_key, team)
        ]
        return render_template(
            "generator.html", formats=FORMATS, format_key=format_key,
            style=style, team=team, meta=meta, plans=plans,
            box_only=box_only, counts=eligible_counts(),
            season_dates=SEASON_DATES, anchor=anchor_name,
            anchor_pokemon=anchor,
            anchor_options=sorted(pool_for_format(format_key),
                                  key=lambda p: -p["overall"]),
        )

    def owned_pool_for_format(format_key):
        """The user's box Pokemon that are legal for one format:
        matched to the format's pool and under the CP cap.
        Returns (owned, error) — error is set when fewer than 3
        are eligible, so the caller can say so instead of serving
        a team the user does not own."""
        fmt = FORMATS[format_key]
        cap = fmt["cp_cap"]
        owned = []
        for row in box_rows():
            if cap is not None and row["cp"] is not None and row["cp"] > cap:
                continue
            pokemon, status = match_box_entry(row["species_name"], format_key)
            if pokemon and pokemon not in owned:
                owned.append(pokemon)
        if len(owned) < 3:
            return [], (
                f"Only {len(owned)} Pokemon from your box are eligible for "
                f"{fmt['label']} (need 3). Add more to your box first — "
                "showing a normal team instead."
            )
        return owned, None

    def _owned_anchor(owned, anchor):
        """The owned version of an anchor: exact form first, then
        the same species in another form. None if the user does
        not own it for this format."""
        owned_anchor = next(
            (p for p in owned if p["speciesId"] == anchor["speciesId"]), None)
        if owned_anchor is None:
            owned_anchor = next(
                (p for p in owned
                 if _base_species(p["name"]) == _base_species(anchor["name"])),
                None)
        return owned_anchor

    def box_team(format_key, style, anchor=None):
        """Build a team only from the user's owned, CP-legal Pokemon."""
        owned, error = owned_pool_for_format(format_key)
        if error:
            return [], None, error
        if anchor is not None:
            # The anchor must be one the user actually owns (and is
            # CP-legal here); otherwise fall back to a normal box team.
            owned_anchor = _owned_anchor(owned, anchor)
            if owned_anchor is None:
                return [], None, (
                    f"{anchor['name']} isn't in your box for "
                    f"{FORMATS[format_key]['label']} — showing a normal box team instead."
                )
            return anchor_team(owned, format_key, style, owned_anchor)
        owned.sort(key=lambda p: -p["overall"])
        lead = max(owned, key=lambda p: p["lead"])
        rest = [p for p in owned if p is not lead]
        switch = max(rest, key=lambda p: p["switch"])
        closer = max([p for p in rest if p is not switch],
                     key=lambda p: p["closer"])
        team = [lead, switch, closer]
        # One Mega-equivalent per team, same as everywhere else.
        team = _enforce_one_mega(owned, team)
        meta = {"team_score": round(sum(p["overall"] for p in team) / 3, 1),
                "meta_coverage_pct": None, "shared_counter_penalty": None}
        return team, meta, None

    @app.route("/box", methods=["GET", "POST"])
    @login_required
    def box():
        db = get_db()
        if request.method == "POST":
            action = request.form.get("action")
            if action == "add":
                name = (request.form.get("name") or "").strip()
                cp = request.form.get("cp") or None
                form = (request.form.get("form") or "").strip()
                if name:
                    db.execute(
                        "INSERT INTO box_pokemon (user_id, species_name, cp, form)"
                        " VALUES (?, ?, ?, ?)",
                        (session["user_id"], name,
                         int(cp) if cp and cp.isdigit() else None, form),
                    )
                    db.commit()
                    flash(f"Added {name} to your box.")
            elif action == "paste":
                added = 0
                for line in (request.form.get("names") or "").splitlines():
                    parts = [p.strip() for p in line.split(",")]
                    if not parts or not parts[0]:
                        continue
                    cp = None
                    if len(parts) > 1 and parts[1].isdigit():
                        cp = int(parts[1])
                    db.execute(
                        "INSERT INTO box_pokemon (user_id, species_name, cp)"
                        " VALUES (?, ?, ?)",
                        (session["user_id"], parts[0], cp),
                    )
                    added += 1
                db.commit()
                flash(f"Added {added} Pokemon from your list.")
            elif action == "csv" and "csv_file" in request.files:
                f = request.files["csv_file"]
                if f and f.filename:
                    text = io.StringIO(f.read().decode("utf-8-sig", errors="ignore"))
                    reader = csv.DictReader(text)
                    if reader.fieldnames is None:
                        flash("That CSV has no header row.")
                    else:
                        headers = {h.lower().strip(): h for h in reader.fieldnames if h}
                        name_h = next((headers[h] for h in headers
                                       if h in ("name", "pokemon", "species", "speciesname")), None)
                        cp_h = next((headers[h] for h in headers if h in ("cp", "combat power")), None)
                        form_h = next((headers[h] for h in headers if h in ("form", "variant")), None)
                        if not name_h:
                            flash("CSV needs a Name column.")
                        else:
                            added = 0
                            for row in reader:
                                name = (row.get(name_h) or "").strip()
                                if not name:
                                    continue
                                cp = None
                                if cp_h and (row.get(cp_h) or "").strip().isdigit():
                                    cp = int((row.get(cp_h) or "").strip())
                                db.execute(
                                    "INSERT INTO box_pokemon (user_id, species_name, cp, form)"
                                    " VALUES (?, ?, ?, ?)",
                                    (session["user_id"], name, cp,
                                     (row.get(form_h) or "").strip() if form_h else ""),
                                )
                                added += 1
                            db.commit()
                            flash(f"Imported {added} Pokemon from your CSV.")
            elif action == "delete":
                db.execute(
                    "DELETE FROM box_pokemon WHERE id = ? AND user_id = ?",
                    (request.form.get("id"), session["user_id"]),
                )
                db.commit()
            elif action == "clear":
                db.execute(
                    "DELETE FROM box_pokemon WHERE user_id = ?",
                    (session["user_id"],),
                )
                db.commit()
                flash("Box cleared.")
            return redirect(url_for("box"))
        return render_template(
            "box.html", rows=box_rows(), counts=eligible_counts(),
            formats=FORMATS,
        )

    @app.route("/saved", methods=["GET", "POST"])
    @login_required
    def saved():
        db = get_db()
        if request.method == "POST":
            action = request.form.get("action")
            if action == "save":
                current = session.get("current_team")
                if not current:
                    flash("Generate a team first, then save it.")
                else:
                    db.execute(
                        "INSERT INTO saved_teams (user_id, name, format_key, style,"
                        " lead_json, switch_json, closer_json, note)"
                        " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        (session["user_id"],
                         (request.form.get("name") or "My team").strip(),
                         current["format"], current["style"],
                         json.dumps(current["lead"]),
                         json.dumps(current["switch"]),
                         json.dumps(current["closer"]),
                         (request.form.get("note") or "").strip()),
                    )
                    db.commit()
                    flash("Team saved.")
            elif action == "delete":
                db.execute(
                    "DELETE FROM saved_teams WHERE id = ? AND user_id = ?",
                    (request.form.get("id"), session["user_id"]),
                )
                db.commit()
            elif action == "edit":
                db.execute(
                    "UPDATE saved_teams SET name = ?, note = ?"
                    " WHERE id = ? AND user_id = ?",
                    ((request.form.get("name") or "").strip(),
                     (request.form.get("note") or "").strip(),
                     request.form.get("id"), session["user_id"]),
                )
                db.commit()
                flash("Team updated.")
            return redirect(url_for("saved"))
        teams = db.execute(
            "SELECT * FROM saved_teams WHERE user_id = ? ORDER BY created_at DESC",
            (session["user_id"],),
        ).fetchall()
        teams = [
            {**dict(t),
             "lead": json.loads(t["lead_json"]),
             "switch": json.loads(t["switch_json"]),
             "closer": json.loads(t["closer_json"])}
            for t in teams
        ]
        return render_template("saved.html", teams=teams, formats=FORMATS)

    @app.route("/rankings")
    def rankings():
        format_key = request.args.get("format", "great")
        if format_key not in FORMATS:
            format_key = "great"
        return render_template(
            "rankings.html", formats=FORMATS, format_key=format_key,
            fmt=FORMATS[format_key],
        )

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
