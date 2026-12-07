import json
d = json.load(open("generated_teams.json"))
lines = ["# Generated teams — Daydream Destinations (Season 29)", "",
"Generated 2026-12-05 from live PvPoke rankings (pvpoke/pvpoke on GitHub).",
"See README.md for method and limitations. Coverage % is a proxy from",
"PvPoke's published top-5 matchups/counters only.", ""]
for k, v in d["formats"].items():
    lines.append("## " + v["label"] + " — CP cap " + str(v["cp_cap"] or "none"))
    lines.append("Top 10: " + ", ".join(p["name"] for p in v["top_10"]))
    lines.append("")
    for style, t in v["teams"].items():
        if not t:
            continue
        lines.append("### " + style.title() + " — team score " + str(t["team_score"]) + ", meta coverage " + str(t["meta_coverage_pct"]) + "%")
        for r in ("lead", "switch", "closer"):
            p = t[r]
            moves = " / ".join(p["moveset"])
            lines.append("- **" + r.title() + ": " + p["name"] + "** (" + ", ".join(p["types"]) + ") — overall " + str(p["overall"]) + ", lead " + str(p["lead"]) + " / switch " + str(p["switch"]) + " / closer " + str(p["closer"]) + " — " + moves)
        lines.append("")
    if "note" in v:
        lines.append("Note: " + v["note"])
        lines.append("")
open("generated_teams.md", "w").write("\n".join(lines))
print("wrote generated_teams.md")
