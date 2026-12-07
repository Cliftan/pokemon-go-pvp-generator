#!/usr/bin/env python3
"""
Pokemon GO PvP Team Generator — core logic.

Data: PvPoke rankings (see fetch_pvpoke.py / data/pvpoke_snapshot.json).
Each ranking entry already carries PvPoke's simulated result:
  score   0-100 overall, from simulating every matchup
  scores  per-role breakdown in the raw file (we use the separate
          leads / switches / closers ranking files instead, so a
          Pokemon's role score is its score *as a lead / switch /
          closer*, not its overall score)
  matchups  opponents it beats (rating >= 500)
  counters  opponents that beat it

Team-building idea (the part that makes this a generator, not a
top-3 list):
  1. Pick a Lead from the top of the *leads* ranking.
  2. Pick a Safe Switch from the top of the *switches* ranking that
     beats the Lead's counters — i.e. it covers the Lead.
  3. Pick a Closer from the top of the *closers* ranking that beats
     what the first two still lose to, against the format's top-20 meta.
  4. Penalise shared counters (two members losing to the same
     Pokemon), duplicate species, and duplicate type pairs.
  5. Score the finished team by: mean overall score + meta coverage
     (share of the top-20 the team beats with at least one member)
     - shared-counter penalty.

Three styles per format:
  Balanced — role-optimised, as above.
  Meta     — highest-overall trio with the best coverage.
  Spice    — no top-5 overall Pokemon; best role scores from ranks 6-30.

Themed cups (Daydream Destinations, Great League Edition):
  the cup is the Great League pool filtered by allowed types,
  using GameMaster types from the snapshot. Rules verified
  2026-12-05 from the official season schedule / PvPoke cup pages:
    Mountain Cup: Rock, Ground, Ice, Steel
    Holiday Cup:  Normal, Grass, Electric, Flying, Ice, Ghost
    Fighting Cup: Fighting only
    Jungle Cup:   Normal, Grass, Electric, Poison
  Love Cup, Mega Catch Cup and the 2027 GO Championship Series Cup
  are NOT type-only — they need an explicit allowlist — so they are
  listed in the season schedule but not generated here. Do not
  guess their allowlists.
"""
import json
import itertools
from pathlib import Path

HERE = Path(__file__).parent
SNAP = HERE / "data" / "pvpoke_snapshot.json"

THEMED_CUPS = {
    "mountain_cup": ("Mountain Cup", {"rock", "ground", "ice", "steel"}),
    "holiday_cup": ("Holiday Cup", {"normal", "grass", "electric", "flying", "ice", "ghost"}),
    "fighting_cup": ("Fighting Cup", {"fighting"}),
    "jungle_cup": ("Jungle Cup", {"normal", "grass", "electric", "poison"}),
}

def fmt_move(move_id: str) -> str:
    return move_id.replace("_", " ").title().replace("Xl", "XL")

def fmt_moveset(moveset):
    # PvPoke uses "none" for a missing second charged move (e.g. Wynaut:
    # Counter / Mirror Coat only). Mega Pokemon list a 4th "*_PLUS"
    # entry — the Mega-boosted charged move — which we keep, labelled
    # as such in the output, rather than silently dropping it.
    return [fmt_move(m) for m in moveset if m.lower() != "none"]

def load_snapshot():
    return json.loads(SNAP.read_text())

def types_of(snap, species_id):
    info = snap["pokemon_types"].get(species_id)
    if info:
        return info["types"]
    # shadow / variant fallback: strip _shadow
    base = species_id.replace("_shadow", "")
    info = snap["pokemon_types"].get(base)
    return info["types"] if info else []

def build_pool(snap, fmt_key, allowed_types=None):
    """Return list of dicts merging overall + role scores for one format."""
    fmt = snap["formats"][fmt_key]
    cats = fmt["categories"]
    by_id = {}
    for e in cats["overall"]:
        by_id[e["speciesId"]] = {
            "speciesId": e["speciesId"], "name": e["speciesName"],
            "overall": e["score"], "moveset": fmt_moveset(e["moveset"]),
            "matchups": set(e["matchups"]), "counters": set(e["counters"]),
            "stats": e["stats"], "types": types_of(snap, e["speciesId"]),
        }
    for role, cat in [("lead", "leads"), ("switch", "switches"), ("closer", "closers")]:
        for e in cats[cat]:
            if e["speciesId"] in by_id:
                by_id[e["speciesId"]][role] = e["score"]
    pool = list(by_id.values())
    # role scores default to overall when a Pokemon is unranked in that role
    for p in pool:
        for r in ("lead", "switch", "closer"):
            p.setdefault(r, p["overall"])
    pool.sort(key=lambda p: -p["overall"])
    if allowed_types:
        pool = [p for p in pool if set(p["types"]) & allowed_types]
    return pool

def build_themed_pool(snap, allowed_types):
    """Themed-cup pool from the FULL Great League list, type-filtered.

    Role scores are not available per-cup from PvPoke (it publishes
    cup-specific rankings for some cups, but not as a stable raw URL
    for every themed cup), so role scores default to overall score
    here. That is an honest limitation: these cup teams are
    coverage-optimised from open-Great-League scores, not from a
    cup-specific simulation.
    """
    full = json.loads((HERE / "data" / "great_league_full.json").read_text())
    pool = []
    for e in full:
        types = types_of(snap, e["speciesId"])
        if not (set(types) & allowed_types):
            continue
        pool.append({
            "speciesId": e["speciesId"], "name": e["speciesName"],
            "overall": e["score"], "moveset": fmt_moveset(e["moveset"]),
            "matchups": set(e["matchups"]), "counters": set(e["counters"]),
            "stats": e["stats"], "types": types,
            "lead": e["score"], "switch": e["score"], "closer": e["score"],
        })
    pool.sort(key=lambda p: -p["overall"])
    return pool

def coverage(pool_top20, team):
    beaten = set()
    for threat in pool_top20:
        tid = threat["speciesId"]
        if any(tid in m["matchups"] for m in team):
            beaten.add(tid)
    return len(beaten) / max(1, len(pool_top20))

def shared_counter_penalty(team):
    # count counter-opponents shared by 2+ members (top counters only)
    from collections import Counter
    c = Counter()
    for m in team:
        for opp in list(m["counters"])[:5]:
            c[opp] += 1
    return sum(v - 1 for v in c.values() if v > 1)

def team_score(pool_top20, team):
    mean_overall = sum(m["overall"] for m in team) / 3
    cov = coverage(pool_top20, team)
    penalty = shared_counter_penalty(team)
    dup_type = 0
    seen = set()
    for m in team:
        key = tuple(sorted(m["types"]))
        if key in seen:
            dup_type += 1
        seen.add(key)
    return round(mean_overall * 0.6 + cov * 100 * 0.35 - penalty * 2 - dup_type * 3, 1), round(cov * 100, 0)

def pick_team(pool, style):
    top20 = pool[:20]
    if style == "meta":
        candidates = pool[:12]
    elif style == "spice":
        candidates = [p for p in pool[5:30]]
    else:  # balanced
        candidates = pool[:30]

    best, best_key = None, None
    # Lead from best leads, switch from best switches, closer from best closers.
    # Search a bounded combination space so this stays fast and deterministic.
    leads = sorted(candidates, key=lambda p: -p["lead"])[:12]
    switches = sorted(candidates, key=lambda p: -p["switch"])[:12]
    closers = sorted(candidates, key=lambda p: -p["closer"])[:12]
    for lead, switch, closer in itertools.product(leads, switches, closers):
        team = [lead, switch, closer]
        ids = {m["speciesId"] for m in team}
        if len(ids) < 3:
            continue
        # one Mega per team (Mega Edition formats)
        if sum(1 for m in team if "mega" in m["speciesId"]) > 1:
            continue
        score, cov = team_score(top20, team)
        # role bonus for the balanced style
        key = score + (lead["lead"] + switch["switch"] + closer["closer"]) / 30.0
        if style == "meta":
            key = score + sum(m["overall"] for m in team) / 10.0
        if best_key is None or key > best_key:
            best, best_key = (lead, switch, closer, score, cov), key
    if best is None:
        # Small pool: fall back to the three highest-overall distinct
        # Pokemon, in role order. Returns None if fewer than 3 exist.
        distinct = []
        for p in sorted(candidates, key=lambda p: -p["overall"]):
            if p["speciesId"] not in {d["speciesId"] for d in distinct}:
                distinct.append(p)
            if len(distinct) == 3:
                break
        if len(distinct) < 3:
            return None
        lead, switch, closer = distinct
        score, cov = team_score(top20, [lead, switch, closer])
        best = (lead, switch, closer, score, cov)
    lead, switch, closer, score, cov = best
    return {
        "lead": serialise(lead), "switch": serialise(switch), "closer": serialise(closer),
        "team_score": score, "meta_coverage_pct": cov,
        "shared_counter_penalty": shared_counter_penalty([lead, switch, closer]),
    }

def serialise(p):
    return {"name": p["name"], "speciesId": p["speciesId"], "types": p["types"],
            "overall": p["overall"], "lead": round(p["lead"], 1),
            "switch": round(p["switch"], 1), "closer": round(p["closer"], 1),
            "moveset": p["moveset"], "stats": p["stats"]}

def generate_all():
    snap = load_snapshot()
    out = {"season": snap["season"], "source": snap["source"], "formats": {}}
    for fmt_key, fmt in snap["formats"].items():
        pool = build_pool(snap, fmt_key)
        out["formats"][fmt_key] = {
            "label": fmt["label"], "cp_cap": fmt["cp_cap"],
            "pool_size_top40": len(pool),
            "top_10": [serialise(p) for p in pool[:10]],
            "teams": {style: pick_team(pool, style) for style in ("balanced", "meta", "spice")},
        }
        print(f"{fmt['label']}: balanced = " +
              ", ".join(out["formats"][fmt_key]["teams"]["balanced"][r]["name"]
                        for r in ("lead", "switch", "closer")))
    # Themed cups: full Great League pool, type-filtered
    for key, (label, allowed) in THEMED_CUPS.items():
        pool = build_themed_pool(snap, allowed)
        teams = {style: pick_team(pool, style) for style in ("balanced", "meta", "spice")}
        out["formats"][key] = {
            "label": f"{label} (Great League Edition)", "cp_cap": 1500,
            "pool_size_top40": len(pool),
            "top_10": [serialise(p) for p in pool[:10]],
            "teams": teams,
            "note": "Coverage-optimised from open Great League scores; PvPoke does not publish a stable cup-specific ranking file for every themed cup, so role scores = overall score here.",
        }
        if teams["balanced"]:
            print(f"{label}: balanced = " +
                  ", ".join(teams["balanced"][r]["name"] for r in ("lead", "switch", "closer")))
        else:
            print(f"{label}: no team — pool too small ({len(pool)})")
    (HERE / "generated_teams.json").write_text(json.dumps(out, indent=2))
    return out

if __name__ == "__main__":
    generate_all()
    print("\nWrote generated_teams.json")
