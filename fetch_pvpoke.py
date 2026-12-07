#!/usr/bin/env python3
"""
Fetch live PvPoke data for the Pokemon GO PvP Team Generator.

Source: pvpoke/pvpoke on GitHub (open source, MIT-style project by PvPoke).
  https://github.com/pvpoke/pvpoke
  Raw files:
    src/data/rankings/{cup}/overall/rankings-{cp}.json
    src/data/rankings/{cup}/leads|switches|closers/rankings-{cp}.json
    src/data/gamemaster/pokemon.json  (types, base stats)
    src/data/gamemaster/moves.json    (move types)

No API key needed. PvPoke regenerates these rankings when the
GameMaster / move values change, so re-running this script at the
start of a season refreshes the meta.

Current season at time of writing (checked 2026-12-05):
  GO Battle League: Daydream Destinations, Season 29
  Dec 1, 2026 - Mar 2, 2027, 1:00pm PST rotations.
  Every open league this season is a Mega Edition, so the
  `mega` cup rankings are the live ones for Great/Ultra/Master.
  Themed cups are type-filtered Great League (see generator.py).
"""
import json
import urllib.request
from pathlib import Path

BASE = "https://raw.githubusercontent.com/pvpoke/pvpoke/master/src/data"
OUT = Path(__file__).parent / "data"
OUT.mkdir(parents=True, exist_ok=True)

# cup, cp, label
FORMATS = {
    "little_cup":  ("little", 500,   "Little Cup", 500),
    "great":       ("all",    1500,  "Great League", 1500),
    "ultra":       ("all",    2500,  "Ultra League", 2500),
    "master":      ("all",    10000, "Master League", None),
    "mega_great":  ("mega",   1500,  "Great League: Mega Edition", 1500),
    "mega_ultra":  ("mega",   2500,  "Ultra League: Mega Edition", 2500),
    "mega_master": ("mega",   10000, "Master League: Mega Edition", None),
}

CATEGORIES = ["overall", "leads", "switches", "closers"]
# 120, not 40: type-filtered themed cups (e.g. Fighting Cup) have only
# a handful of eligible Pokemon in the Great League top 40, so a
# larger pool is needed for them to field a full team.
TOP_N = 120


def get_json(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def main():
    snapshot = {"source": "pvpoke/pvpoke (raw.githubusercontent.com)",
                "season": "Daydream Destinations (Season 29, Dec 1 2026 - Mar 2 2027)",
                "formats": {}}

    # GameMaster: species -> types, base stats
    print("Fetching gamemaster/pokemon.json ...")
    gm = get_json(f"{BASE}/gamemaster/pokemon.json")
    types = {}
    for p in gm:
        types[p["speciesId"]] = {
            "name": p["speciesName"],
            "types": [t for t in p.get("types", []) if t != "none"],
            "baseStats": p.get("baseStats", {}),
            # GameMaster tags (legendary, mythical, mega, shadow, ...).
            # generator.py uses these for the Budget style: a species
            # is Legendary/Mythical only if its own tags say so, and
            # a Shadow form is only the "(Shadow)" form, not every
            # shadow-eligible species (see Budget rule in generator.py).
            "tags": p.get("tags", []),
        }
    snapshot["pokemon_types"] = types
    print(f"  {len(types)} species")

    print("Fetching gamemaster/moves.json ...")
    moves = get_json(f"{BASE}/gamemaster/moves.json")
    snapshot["move_types"] = {m["moveId"]: m.get("type") for m in moves}
    print(f"  {len(moves)} moves")

    for key, (cup, cp, label, cap) in FORMATS.items():
        print(f"Fetching {label} ({cup}/{cp}) ...")
        fmt = {"cup": cup, "cp": cp, "label": label, "cp_cap": cap, "categories": {}}
        for cat in CATEGORIES:
            url = f"{BASE}/rankings/{cup}/{cat}/rankings-{cp}.json"
            data = get_json(url)
            # keep top N, with only the fields the generator needs
            kept = []
            for e in data[:TOP_N]:
                kept.append({
                    "speciesId": e["speciesId"],
                    "speciesName": e["speciesName"],
                    "score": e.get("score"),
                    "rating": e.get("rating"),
                    "moveset": e.get("moveset", []),
                    "matchups": [m["opponent"] for m in e.get("matchups", []) if m.get("rating", 0) >= 500],
                    "counters": [c["opponent"] for c in e.get("counters", [])],
                    "stats": e.get("stats", {}),
                })
            fmt["categories"][cat] = kept
            print(f"  {cat}: {len(data)} total, kept {len(kept)}, #1 {kept[0]['speciesName']} {kept[0]['score']}")
        snapshot["formats"][key] = fmt

    # Full Great League overall list (all 1157 entries, trimmed fields).
    # Needed for themed cups: a Fighting-type that is #200 in open
    # Great League can still be top-10 in Fighting Cup, so the
    # top-120 snapshot above is not enough to field those cups.
    print("Fetching full Great League overall list for themed cups ...")
    full = get_json(f"{BASE}/rankings/all/overall/rankings-1500.json")
    trimmed = [{
        "speciesId": e["speciesId"], "speciesName": e["speciesName"],
        "score": e.get("score"), "moveset": e.get("moveset", []),
        "matchups": [m["opponent"] for m in e.get("matchups", []) if m.get("rating", 0) >= 500],
        "counters": [c["opponent"] for c in e.get("counters", [])],
        "stats": e.get("stats", {}),
    } for e in full]
    full_path = OUT / "great_league_full.json"
    full_path.write_text(json.dumps(trimmed, indent=2))
    print(f"  {len(trimmed)} entries -> {full_path}")

    out_path = OUT / "pvpoke_snapshot.json"
    out_path.write_text(json.dumps(snapshot, indent=2))
    print(f"\nWrote {out_path} ({out_path.stat().st_size/1024:.0f} KB)")


if __name__ == "__main__":
    main()
