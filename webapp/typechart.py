"""The 18-type chart, and helpers to turn a moveset into advice.

This is a type-chart calculation, not a full PvPoke battle
simulation. It answers "which of my moves hits this threat
super-effectively?" — it does not account for energy, shields,
IVs, or PvPoke's simulated matchup scores. The app says so
wherever this advice is shown.
"""
import json
import os
import re

# Attacking type -> defending types it hits super-effectively (2x).
SUPER_EFFECTIVE = {
    "normal": [],
    "fire": ["grass", "ice", "bug", "steel"],
    "water": ["fire", "ground", "rock"],
    "electric": ["water", "flying"],
    "grass": ["water", "ground", "rock"],
    "ice": ["grass", "ground", "flying", "dragon"],
    "fighting": ["normal", "ice", "rock", "dark", "steel"],
    "poison": ["grass", "fairy"],
    "ground": ["fire", "electric", "poison", "rock", "steel"],
    "flying": ["grass", "fighting", "bug"],
    "psychic": ["fighting", "poison"],
    "bug": ["grass", "psychic", "dark"],
    "rock": ["fire", "ice", "flying", "bug"],
    "ghost": ["psychic", "ghost"],
    "dragon": ["dragon"],
    "dark": ["psychic", "ghost"],
    "steel": ["ice", "rock", "fairy"],
    "fairy": ["fighting", "dragon", "dark"],
}

# Attacking type -> defending types it hits not-very-effectively (0.5x).
NOT_VERY_EFFECTIVE = {
    "normal": ["rock", "steel"],
    "fire": ["fire", "water", "rock", "dragon"],
    "water": ["water", "grass", "dragon"],
    "electric": ["electric", "grass", "dragon"],
    "grass": ["fire", "grass", "poison", "flying", "bug", "dragon", "steel"],
    "ice": ["fire", "water", "ice", "steel"],
    "fighting": ["poison", "flying", "psychic", "bug", "fairy"],
    "poison": ["poison", "ground", "rock", "ghost"],
    "ground": ["grass", "bug"],
    "flying": ["electric", "rock", "steel"],
    "psychic": ["psychic", "steel"],
    "bug": ["fire", "fighting", "poison", "flying", "ghost", "steel", "fairy"],
    "rock": ["fighting", "ground", "steel"],
    "ghost": ["dark"],
    "dragon": ["steel"],
    "dark": ["fighting", "dark", "fairy"],
    "steel": ["fire", "water", "electric", "steel"],
    "fairy": ["fire", "poison", "steel"],
}

# Attacking type -> defending types it cannot hit at all (0x).
NO_EFFECT = {
    "normal": ["ghost"],
    "electric": ["ground"],
    "fighting": ["ghost"],
    "poison": ["steel"],
    "ground": ["flying"],
    "psychic": ["dark"],
    "ghost": ["normal"],
    "dragon": ["fairy"],
}


def multiplier(attack_type, defend_types):
    """Type multiplier of one move type against 1-2 defending types."""
    attack_type = (attack_type or "").lower()
    total = 1.0
    for d in defend_types or []:
        d = d.lower()
        if d in NO_EFFECT.get(attack_type, []):
            return 0.0
        if d in SUPER_EFFECTIVE.get(attack_type, []):
            total *= 2.0
        elif d in NOT_VERY_EFFECTIVE.get(attack_type, []):
            total *= 0.5
    return total


def _normalise_move_id(name):
    return re.sub(r"[^A-Z0-9]+", "_", (name or "").upper()).strip("_")


# Fallback move -> type for the moves that appear in the top-10 pools.
# Used only if data/pvpoke_snapshot.json (which carries the full
# PvPoke move list) is not available next to generated_teams.json.
FALLBACK_MOVE_TYPES = {
    "Counter": "fighting", "Mirror Coat": "psychic", "Peck": "flying",
    "Sky Attack": "flying", "Night Shade": "ghost", "Tackle": "normal",
    "Gyro Ball": "steel", "Payback": "dark", "Fairy Wind": "fairy",
    "Mystical Fire": "fire", "Moonblast": "fairy", "Shadow Claw": "ghost",
    "Shadow Sneak": "ghost", "Play Rough": "fairy", "Scratch": "normal",
    "Drum Beating": "grass", "Earth Power": "ground", "Mud Shot": "ground",
    "Earth Power": "ground", "Icy Wind": "ice", "Hex": "ghost",
    "Surf": "water", "Shadow Ball": "ghost", "Sand Attack": "ground",
    "Air Cutter": "flying", "Iron Head": "steel", "Shadow Claw": "ghost",
    "Close Combat": "fighting", "Rock Slide": "rock", "Dragon Breath": "dragon",
    "Aqua Tail": "water", "Spacial Rend": "dragon", "Roar Of Time": "dragon",
    "Thunder Shock": "electric", "Double Iron Bash": "steel",
    "Dynamic Punch": "fighting", "Rock Slide": "rock", "Earthquake": "ground",
    "Mud Shot": "ground", "Foul Play": "dark", "Dazzling Gleam": "fairy",
    "Night Shade Plus": "ghost", "Chilling Water": "water",
    "Metal Sound": "steel", "Hydro Cannon": "water", "Drill Peck": "flying",
    "Double Kick": "fighting", "Leaf Blade": "grass", "Sacred Sword": "fighting",
    "Dragon Tail": "dragon", "Breaking Swipe": "dragon",
    "Dragon Ascent": "flying", "Metal Claw": "steel", "Behemoth Blade": "steel",
    "Waterfall": "water", "Avalanche": "ice", "Thunder": "electric",
    "Wing Attack": "flying", "Brave Bird": "flying", "Aerial Ace": "flying",
    "Bubble Beam": "water", "Stone Edge": "rock", "Karate Chop": "fighting",
    "Cross Chop": "fighting", "Dragon Tail": "dragon",
    "Clanging Scales": "dragon", "Upper Hand": "fighting",
    "Triple Axel": "ice", "Brick Break": "fighting",
    "Flamethrower": "fire", "Thunderbolt": "electric",
    "Ice Beam": "ice", "Fire Punch": "fire", "Thunder Punch": "electric",
    "Super Power": "fighting", "Outrage Plus": "dragon",
    "Origin Pulse": "water", "Precipice Blades": "ground",
    "Brutal Swing": "dark", "Trailblaze": "grass", "Volt Switch": "electric",
    "Psycho Cut": "psychic", "Psystrike": "psychic",
    "Future Sight Plus": "psychic", "Dazzling Gleam": "fairy",
}


def load_move_types(data_dir):
    """Best-effort move-name -> type map from the PvPoke snapshot."""
    path = os.path.join(data_dir, "pvpoke_snapshot.json")
    try:
        with open(path, encoding="utf-8") as fh:
            snap = json.load(fh)
        out = {}
        for move_id, mtype in snap.get("move_types", {}).items():
            # ACID_SPRAY -> "Acid Spray"
            name = move_id.replace("_", " ").title().replace("Xl", "XL")
            # Title() mangles "Roar Of Time" -> "Roar Of Time" is fine;
            # fix the "Of" capitalisation to match generated_teams.json.
            name = name.replace(" Of ", " Of ")
            out[name] = mtype
            out[move_id] = mtype
        return out
    except Exception:
        return dict(FALLBACK_MOVE_TYPES)


def move_type(move_name, move_types):
    """Type of a move, given its display name (e.g. 'Shadow Claw')."""
    if not move_name:
        return None
    if move_name in move_types:
        return move_types[move_name]
    key = _normalise_move_id(move_name)
    if key in move_types:
        return move_types[key]
    return FALLBACK_MOVE_TYPES.get(move_name)


def best_move_against(member, threat_types, move_types):
    """Return (move, multiplier) for the member's best move vs threat."""
    best = (None, 0.0)
    for move in member.get("moveset", []):
        mtype = move_type(move, move_types)
        if not mtype:
            continue
        mult = multiplier(mtype, threat_types)
        if mult > best[1]:
            best = (move, mult)
    return best


def threat_plan(team, threat, move_types):
    """How to beat one threat with this team (type-chart based).

    Returns a dict with the best answer, its best move and
    multiplier, the threat's hardest hit back, and which teammates
    to keep away (threat hits them super-effectively).
    """
    threat_types = threat.get("types", [])
    best_answer = None
    best_mult = 0.0
    best_move = None
    for member in team:
        move, mult = best_move_against(member, threat_types, move_types)
        if mult > best_mult or (mult == best_mult and best_answer is None):
            best_answer, best_mult, best_move = member, mult, move
    # How hard does the threat hit each member back?
    hit_back = []
    keep_away = []
    for member in team:
        move, mult = best_move_against(threat, member.get("types", []), move_types)
        hit_back.append((member["name"], move, mult))
        if mult >= 2.0:
            keep_away.append(member["name"])
    hit_back.sort(key=lambda x: -x[2])
    hardest = hit_back[0] if hit_back else (None, None, 0.0)
    return {
        "threat": threat,
        "answer": best_answer,
        "answer_move": best_move,
        "answer_mult": best_mult,
        "hardest_back": {"name": hardest[0], "move": hardest[1], "mult": hardest[2]},
        "keep_away": keep_away,
    }
