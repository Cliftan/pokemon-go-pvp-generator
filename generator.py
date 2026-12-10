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

Styles per format:
  Balanced — role-optimised, as above.
  Meta     — highest-overall trio with the best coverage.
  Spice    — no top-5 overall Pokemon; best role scores from ranks 6-30.
  ABB      — lead A, then safe switch + closer (the two backline
             Pokemon, B + B) share at least one type. The first B
             lures out the opponent's counter to B, the lead A
             removes that counter, the second B sweeps. Scored like
             Balanced, plus a bonus for the shared backline type and
             for the lead beating the backline's shared counters.
             The duplicate-type-pair penalty is NOT applied here:
             sharing a type is the point of ABB, not a flaw.
  ABA      — lead A and closer A share at least one type; the safe
             switch B in the middle is a pivot of a different type
             that covers the lead/closer's shared weakness (it beats
             the counters the lead and closer share). Same scoring
             as ABB, with the shared type on lead + closer.
  Budget   — same role logic as Balanced, but the candidate pool is
             filtered first to exclude Legendary, Mythical, Mega and
             Shadow Pokemon. Rule, exactly:
               * Legendary / Mythical — the species' own GameMaster
                 tags (from data/pvpoke_snapshot.json, which stores
                 PvPoke's gamemaster tags) contain "legendary" or
                 "mythical". Checked on the exact speciesId, then
                 on the base species (speciesId minus "_shadow").
                 Palkia (Origin) is Legendary by tag, so it is
                 excluded; "(Origin)" is NOT blanket-excluded by
                 string — a non-legendary Origin form would pass.
               * Mega — tags contain "mega", or speciesId contains
                 "mega", or the name contains "(Mega)", "(Primal)"
                 or "(Crowned". Primal/Crowned forms are Mega-
                 equivalent forms; Kyogre (Primal) is also
                 Legendary by tag, Zacian (Crowned Sword) too.
               * Shadow — the name contains "(Shadow)" or the
                 speciesId ends in "_shadow". A non-Shadow version
                 of a shadow-eligible species IS allowed: the tag
                 "shadoweligible" on its own does not exclude it.
               * Ultra Beast — tags contain "ultrabeast". This is
                 an addition to the four named categories, not in
                 the original list: Ultra Beasts (e.g. Necrozma
                 (Dawn Wings), Kartana) are raid-only like
                 Legendaries, so a "common, cheap-to-build" team
                 must not contain them. PvPoke's GameMaster tags
                 Necrozma as "ultrabeast", not "legendary", so
                 without this rule it would wrongly pass as Budget.
             If a format has fewer than 3 budget-eligible Pokemon
             in its pool, no Budget team is generated for it (the
             output records None) rather than inventing one.
  ABB/ABA also require the three members to be three different
  base species (e.g. Altaria and Altaria (Shadow) count as the
  same species) and at most one Mega-equivalent per team
  (a speciesId containing "mega" or "primal", or a name with
  "(Mega)" or "(Primal)" — Primal Reversion counts as a Mega
  Evolution in GO Battle League, so it counts here too).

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

def tags_of(snap, species_id):
    """GameMaster tags for a species, exact id first, then base id."""
    info = snap["pokemon_types"].get(species_id)
    if info and info.get("tags"):
        return info["tags"]
    base = species_id.replace("_shadow", "")
    info = snap["pokemon_types"].get(base)
    return info.get("tags", []) if info else []

def is_budget_eligible(snap, p):
    """Budget rule (see module docstring): no Legendary, Mythical,
    Mega or Shadow Pokemon. A non-Shadow version of a
    shadow-eligible species is allowed."""
    name = p["name"]
    sid = p["speciesId"]
    if "(Shadow)" in name or sid.endswith("_shadow"):
        return False
    tags = tags_of(snap, sid)
    if "legendary" in tags or "mythical" in tags:
        return False
    if "ultrabeast" in tags:
        return False
    if "mega" in tags or "mega" in sid:
        return False
    if "(Mega)" in name or "(Primal)" in name or "(Crowned" in name:
        return False
    return True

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

def team_score(pool_top20, team, apply_dup_penalty=True):
    mean_overall = sum(m["overall"] for m in team) / 3
    cov = coverage(pool_top20, team)
    penalty = shared_counter_penalty(team)
    dup_type = 0
    if apply_dup_penalty:
        seen = set()
        for m in team:
            key = tuple(sorted(m["types"]))
            if key in seen:
                dup_type += 1
            seen.add(key)
    return round(mean_overall * 0.6 + cov * 100 * 0.35 - penalty * 2 - dup_type * 3, 1), round(cov * 100, 0)

def _shared_counters(a, b):
    """Counters (top 5 each) shared by two team members."""
    return set(list(a["counters"])[:5]) & set(list(b["counters"])[:5])

def _covers(attacker, opponents):
    """How many of `opponents` the attacker beats (PvPoke matchups)."""
    return sum(1 for o in opponents if o in attacker["matchups"])

def _base_species(name):
    """Base species of a display name: 'Altaria (Shadow)' -> 'altaria',
    'Sableye (Mega)' -> 'sableye'. Form variants count as the same
    species for ABB/ABA team-building."""
    return name.split("(")[0].strip().lower()

def _mega_equivalents(team):
    """Mega + Primal forms in a team (both count as one Mega
    Evolution in GO Battle League)."""
    n = 0
    for m in team:
        if "mega" in m["speciesId"] or "primal" in m["speciesId"]:
            n += 1
        elif "(Mega)" in m["name"] or "(Primal)" in m["name"]:
            n += 1
    return n

def _search_constrained(pool, constraint, bonus, snap=None):
    """Bounded search like pick_team, but only teams satisfying
    `constraint(lead, switch, closer)`, scored with the duplicate-
    type penalty switched off (sharing a type is the point here)
    plus `bonus(lead, switch, closer)`. The three members must be
    three different base species, and at most one Mega-equivalent
    is allowed. Returns the pick_team-style dict, or None if no
    combination satisfies the constraint."""
    top20 = pool[:20]
    candidates = pool[:30]
    for width in (12, 20):
        leads = sorted(candidates, key=lambda p: -p["lead"])[:width]
        switches = sorted(candidates, key=lambda p: -p["switch"])[:width]
        closers = sorted(candidates, key=lambda p: -p["closer"])[:width]
        best, best_key = None, None
        for lead, switch, closer in itertools.product(leads, switches, closers):
            team = [lead, switch, closer]
            if len({_base_species(m["name"]) for m in team}) < 3:
                continue
            if _mega_equivalents(team) > 1:
                continue
            if not constraint(lead, switch, closer):
                continue
            score, cov = team_score(top20, team, apply_dup_penalty=False)
            key = (score + (lead["lead"] + switch["switch"] + closer["closer"]) / 30.0
                   + bonus(lead, switch, closer))
            if best_key is None or key > best_key:
                best, best_key = (lead, switch, closer, score, cov), key
        if best is not None:
            lead, switch, closer, score, cov = best
            return {
                "lead": serialise(lead, snap), "switch": serialise(switch, snap),
                "closer": serialise(closer, snap), "team_score": score,
                "meta_coverage_pct": cov,
                "shared_counter_penalty": shared_counter_penalty([lead, switch, closer]),
            }
    return None

def pick_abb(pool, snap=None):
    """ABB: switch + closer share a type; lead beats their shared counters."""
    def constraint(lead, switch, closer):
        return bool(set(switch["types"]) & set(closer["types"]))
    def bonus(lead, switch, closer):
        shared = set(switch["types"]) & set(closer["types"])
        sc = _shared_counters(switch, closer)
        return 3 * len(shared) + 2 * _covers(lead, sc)
    return _search_constrained(pool, constraint, bonus, snap)

def pick_aba(pool, snap=None):
    """ABA: lead + closer share a type; switch is a different-type
    pivot that beats the counters lead and closer share."""
    def constraint(lead, switch, closer):
        shared = set(lead["types"]) & set(closer["types"])
        return bool(shared) and not (set(switch["types"]) & shared)
    def bonus(lead, switch, closer):
        shared = set(lead["types"]) & set(closer["types"])
        sc = _shared_counters(lead, closer)
        return 3 * len(shared) + 2 * _covers(switch, sc)
    return _search_constrained(pool, constraint, bonus, snap)

def pick_budget(pool, snap):
    """Budget: Balanced role logic on a pool filtered to exclude
    Legendary / Mythical / Mega / Shadow Pokemon (see
    is_budget_eligible). Returns None if fewer than 3 eligible."""
    budget_pool = [p for p in pool if is_budget_eligible(snap, p)]
    if len(budget_pool) < 3:
        return None
    return pick_team(budget_pool, "balanced", snap)

def pick_team(pool, style, snap=None):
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
        # One Mega-equivalent per team: a Mega Evolution or a Primal
        # Reversion (Primal counts as your Mega in GO Battle League).
        # The old check here only looked for "mega" in the speciesId,
        # so it missed Primals — Mega Master teams shipped with both
        # Mega Rayquaza and Primal Kyogre. Crowned forms (Zacian /
        # Zamazenta) are form changes, not Mega Evolutions, so they
        # do not count against the limit.
        if _mega_equivalents(team) > 1:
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
        # One Mega-equivalent per team here too: drop the
        # lowest-overall extra Mega/Primal for the best remaining
        # non-Mega candidate.
        while _mega_equivalents(distinct) > 1:
            megas = [m for m in distinct if _mega_equivalents([m]) > 0]
            drop = min(megas, key=lambda m: m["overall"])
            rest = [p for p in sorted(candidates, key=lambda p: -p["overall"])
                    if p["speciesId"] not in {d["speciesId"] for d in distinct}
                    and _mega_equivalents([p]) == 0]
            if not rest:
                break
            distinct[distinct.index(drop)] = rest[0]
        lead, switch, closer = distinct
        score, cov = team_score(top20, [lead, switch, closer])
        best = (lead, switch, closer, score, cov)
    lead, switch, closer, score, cov = best
    return {
        "lead": serialise(lead, snap), "switch": serialise(switch, snap),
        "closer": serialise(closer, snap), "team_score": score,
        "meta_coverage_pct": cov,
        "shared_counter_penalty": shared_counter_penalty([lead, switch, closer]),
    }

def serialise(p, snap=None):
    # "budget" is the Budget-style eligibility flag (no Legendary /
    # Mythical / Mega / Shadow / Ultra Beast, per is_budget_eligible).
    # The Flask site reads it when building an anchored Budget team,
    # since it has no GameMaster tags of its own. Without a snapshot
    # it defaults to True — never silently exclude a Pokemon.
    return {"name": p["name"], "speciesId": p["speciesId"], "types": p["types"],
            "overall": p["overall"], "lead": round(p["lead"], 1),
            "switch": round(p["switch"], 1), "closer": round(p["closer"], 1),
            "moveset": p["moveset"], "stats": p["stats"],
            "budget": is_budget_eligible(snap, p) if snap is not None else True}

STYLES = ("balanced", "meta", "spice", "abb", "aba", "budget")

def build_teams(pool, snap):
    """All six styles for one pool. ABB/ABA/Budget return None if
    no team satisfies their rule (never an invented team)."""
    teams = {style: pick_team(pool, style, snap) for style in ("balanced", "meta", "spice")}
    teams["abb"] = pick_abb(pool, snap)
    teams["aba"] = pick_aba(pool, snap)
    teams["budget"] = pick_budget(pool, snap)
    return teams

def generate_all():
    snap = load_snapshot()
    out = {"season": snap["season"], "source": snap["source"], "formats": {}}
    for fmt_key, fmt in snap["formats"].items():
        pool = build_pool(snap, fmt_key)
        out["formats"][fmt_key] = {
            "label": fmt["label"], "cp_cap": fmt["cp_cap"],
            "pool_size_top40": len(pool),
            "top_10": [serialise(p, snap) for p in pool[:10]],
            "teams": build_teams(pool, snap),
            # Full ranked pool (top 120) for the Flask site: box
            # matching, anchor partners and the anchor picker. The
            # prebuilt teams are still built from the top 30 only,
            # so this does not change any team — it just lets far
            # more of a user's box count as eligible. Listed last
            # so the diff stays purely additive.
            "pool": [serialise(p, snap) for p in pool[:120]],
        }
        for style in STYLES:
            t = out["formats"][fmt_key]["teams"][style]
            if t:
                print(f"{fmt['label']}: {style} = " +
                      ", ".join(t[r]["name"] for r in ("lead", "switch", "closer")))
            else:
                print(f"{fmt['label']}: {style} = NONE (no team satisfies the rule)")
    # Themed cups: full Great League pool, type-filtered
    for key, (label, allowed) in THEMED_CUPS.items():
        pool = build_themed_pool(snap, allowed)
        teams = build_teams(pool, snap)
        out["formats"][key] = {
            "label": f"{label} (Great League Edition)", "cp_cap": 1500,
            "pool_size_top40": len(pool),
            "top_10": [serialise(p, snap) for p in pool[:10]],
            "teams": teams,
            # Same top-120 pool as the open leagues (Fighting Cup
            # only has 95 eligible Pokemon in total, so it is all
            # of them). See the open-league branch above.
            "pool": [serialise(p, snap) for p in pool[:120]],
            "note": "Coverage-optimised from open Great League scores; PvPoke does not publish a stable cup-specific ranking file for every themed cup, so role scores = overall score here.",
        }
        for style in STYLES:
            t = teams[style]
            if t:
                print(f"{label}: {style} = " +
                      ", ".join(t[r]["name"] for r in ("lead", "switch", "closer")))
            else:
                print(f"{label}: {style} = NONE (no team satisfies the rule)")
    (HERE / "generated_teams.json").write_text(json.dumps(out, indent=2))
    return out

if __name__ == "__main__":
    generate_all()
    print("\nWrote generated_teams.json")
