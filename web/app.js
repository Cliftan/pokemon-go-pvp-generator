/* Pokemon GO PvP Team Generator — static web app.
   Data comes from ../generated_teams.json (single source of truth, generated
   by fetch_pvpoke.py + generator.py from live PvPoke rankings). No team data
   is copied into this file, except the 18-type chart and the move-type map
   below (both from PvPoke's GameMaster data, needed to write "how to beat it"
   plans without a server). */

"use strict";

/* ---------- Format metadata: season dates (Daydream Destinations, S29) ---------- */
const FORMAT_META = {
  little_cup:  { days: "Standard format — not in this season's rotation" },
  great:       { days: "Standard format — not in this season's rotation (Mega Edition runs instead)" },
  ultra:       { days: "Standard format — not in this season's rotation (Mega Edition runs instead)" },
  master:      { days: "Jan 19–26 and Feb 2–9" },
  mega_great:  { days: "Dec 1–8, Dec 8–15, Dec 29–Jan 5, Jan 5–12, Jan 26–Feb 2, Feb 2–9, Feb 23–Mar 2" },
  mega_ultra:  { days: "Dec 1–8, Dec 15–22, Dec 29–Jan 5, Jan 12–19, Jan 26–Feb 2, Feb 9–16, Feb 23–Mar 2" },
  mega_master: { days: "Dec 1–8, Dec 22–29, Dec 29–Jan 5, Jan 19–26, Jan 26–Feb 2, Feb 16–23, Feb 23–Mar 2" },
  mountain_cup:{ days: "Dec 8–15" },
  holiday_cup: { days: "Dec 15–22 and Dec 22–29" },
  fighting_cup:{ days: "Jan 5–12" },
  jungle_cup:  { days: "Jan 12–19" },
};
const FORMAT_ORDER = ["little_cup","great","ultra","master","mega_great","mega_ultra","mega_master","mountain_cup","holiday_cup","fighting_cup","jungle_cup"];
const STYLES = ["balanced","meta","spice"];

/* ---------- 18-type chart: attacking type -> defending type -> multiplier ---------- */
const TYPE_CHART = {
  normal:   { rock: .5, ghost: 0, steel: .5 },
  fire:     { fire: .5, water: .5, grass: 2, ice: 2, bug: 2, rock: .5, dragon: .5, steel: 2 },
  water:    { fire: 2, water: .5, grass: .5, ground: 2, rock: 2, dragon: .5 },
  electric: { water: 2, electric: .5, grass: .5, ground: 0, flying: 2, dragon: .5 },
  grass:    { fire: .5, water: 2, grass: .5, poison: .5, ground: 2, flying: .5, bug: .5, rock: 2, dragon: .5, steel: .5 },
  ice:      { fire: .5, water: .5, grass: 2, ice: .5, ground: 2, flying: 2, dragon: 2, steel: .5 },
  fighting: { normal: 2, ice: 2, poison: .5, flying: .5, psychic: .5, bug: .5, rock: 2, ghost: 0, dark: 2, steel: 2, fairy: .5 },
  poison:   { grass: 2, poison: .5, ground: .5, rock: .5, ghost: .5, steel: 0, fairy: 2 },
  ground:   { fire: 2, electric: 2, grass: .5, poison: 2, flying: 0, bug: .5, rock: 2, steel: 2 },
  flying:   { electric: .5, grass: 2, fighting: 2, bug: 2, rock: .5, steel: .5 },
  psychic:  { fighting: 2, poison: 2, psychic: .5, dark: 0, steel: .5 },
  bug:      { fire: .5, grass: 2, fighting: .5, poison: .5, flying: .5, psychic: 2, ghost: .5, dark: 2, steel: .5, fairy: .5 },
  rock:     { fire: 2, ice: 2, fighting: .5, ground: .5, flying: 2, bug: 2, steel: .5 },
  ghost:    { normal: 0, psychic: 2, ghost: 2, dark: .5 },
  dragon:   { dragon: 2, steel: .5, fairy: 0 },
  dark:     { fighting: .5, psychic: 2, ghost: 2, dark: .5, fairy: .5 },
  steel:    { fire: .5, water: .5, electric: .5, ice: 2, rock: 2, steel: .5, fairy: 2 },
  fairy:    { fire: .5, fighting: 2, poison: .5, dragon: 2, dark: 2, steel: .5 },
};
function eff(moveType, defTypes) {
  let m = 1;
  for (const t of defTypes) m *= (TYPE_CHART[moveType] && TYPE_CHART[moveType][t]) ?? 1;
  return m;
}

/* Move -> type, for every move used in generated_teams.json (PvPoke GameMaster). */
const MOVE_TYPE = {"Air Cutter":"flying","Ancient Power":"rock","Aqua Tail":"water","Astonish":"ghost","Avalanche":"ice","Behemoth Blade":"steel","Bite":"dark","Body Slam":"normal","Bone Club":"ground","Brave Bird":"flying","Breaking Swipe":"dragon","Brick Break":"fighting","Brine":"water","Brutal Swing":"dark","Bubble Beam":"water","Bug Bite":"bug","Bug Buzz":"bug","Bulldoze":"ground","Chilling Water":"water","Clanging Scales":"dragon","Close Combat":"fighting","Counter":"fighting","Cross Chop":"fighting","Crunch":"dark","Dazzling Gleam":"fairy","Discharge":"electric","Double Iron Bash":"steel","Double Kick":"fighting","Draco Meteor":"dragon","Dragon Ascent":"flying","Dragon Breath":"dragon","Dragon Tail":"dragon","Drain Punch":"fighting","Drill Peck":"flying","Drill Run":"ground","Drum Beating":"grass","Dynamic Punch":"fighting","Earth Power":"ground","Earthquake":"ground","Ember":"fire","Energy Ball":"grass","Fairy Wind":"fairy","Fire Punch":"fire","Flamethrower":"fire","Fly":"flying","Foul Play":"dark","Freeze Shock":"ice","Fusion Bolt":"electric","Fusion Flare":"fire","Future Sight Plus":"psychic","Gigaton Hammer":"steel","Grass Knot":"grass","Gyro Ball":"steel","Hex":"ghost","Hydro Cannon":"water","Ice Beam":"ice","Ice Burn":"ice","Ice Punch":"ice","Icy Wind":"ice","Infestation":"bug","Iron Head":"steel","Karate Chop":"fighting","Leaf Blade":"grass","Low Kick":"fighting","Metal Claw":"steel","Metal Sound":"steel","Meteor Mash":"steel","Mirror Coat":"psychic","Moonblast":"fairy","Mud Bomb":"ground","Mud Shot":"ground","Mud Slap":"ground","Mystical Fire":"fire","Night Shade":"ghost","Night Shade Plus":"ghost","Night Slash":"dark","Origin Pulse":"water","Outrage Plus":"dragon","Payback":"dark","Peck":"flying","Play Rough":"fairy","Poison Jab":"poison","Poison Sting":"poison","Power Gem":"rock","Precipice Blades":"ground","Psycho Cut":"psychic","Psyshock":"psychic","Psystrike":"psychic","Psywave":"psychic","Rage Fist":"ghost","Roar Of Time":"dragon","Rock Slide":"rock","Rock Tomb":"rock","Rollout":"rock","Sacred Sword":"fighting","Sand Attack":"ground","Scratch":"normal","Shadow Ball":"ghost","Shadow Claw":"ghost","Shadow Sneak":"ghost","Silver Wind":"bug","Sky Attack":"flying","Sludge Wave":"poison","Spacial Rend":"dragon","Sparkling Aria":"water","Stone Edge":"rock","Sucker Punch":"dark","Super Power":"fighting","Surf":"water","Swift":"normal","Tackle":"normal","Thunder":"electric","Thunder Punch":"electric","Thunder Shock":"electric","Thunderbolt":"electric","Trailblaze":"grass","Triple Axel":"ice","Twister":"dragon","Upper Hand":"fighting","Volt Switch":"electric","Water Pulse":"water","Waterfall":"water","Weather Ball Fire":"fire","Weather Ball Rock":"rock","Wing Attack":"flying","X Scissor":"bug"};

const TYPE_COLORS = { normal:"#A8A77A", fire:"#EE8130", water:"#6390F0", electric:"#F7D02C", grass:"#7AC74C", ice:"#96D9D6", fighting:"#C22E28", poison:"#A33EA1", ground:"#E2BF65", flying:"#A98FF3", psychic:"#F95587", bug:"#A6B91A", rock:"#B6A136", ghost:"#735797", dragon:"#6F35FC", dark:"#705746", steel:"#B7B7CE", fairy:"#D685AD" };

/* ---------- State ---------- */
let DATA = null;
let formatKey = "great";
let style = "balanced";
let rerollIndex = 0;          // index into the candidate-team list for this format
let boxMode = false;
let loadedTeam = null; // a saved team restored by "Load"; cleared on any format/style change
let box = loadJSON("pvp-box-v1", []);
let saved = loadJSON("pvp-saved-teams-v1", []);

function loadJSON(key, fallback) {
  try { const v = JSON.parse(localStorage.getItem(key)); return Array.isArray(v) ? v : fallback; }
  catch (e) { return fallback; }
}
function saveJSON(key, v) { try { localStorage.setItem(key, JSON.stringify(v)); } catch (e) {} }
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;" }[c]));

/* ---------- Data loading ---------- */
async function loadData() {
  try {
    const res = await fetch("../generated_teams.json");
    if (!res.ok) throw new Error("HTTP " + res.status);
    DATA = await res.json();
  } catch (e) {
    const el = $("error");
    el.classList.add("show");
    el.innerHTML = "<strong>Could not load the team data.</strong> This page needs to be served over " +
      "HTTP — opening it as a file (<span class='mono'>file://</span>) blocks the data fetch. " +
      "Run <span class='mono'>python3 -m http.server</span> in the project folder, then open " +
      "<span class='mono'>http://localhost:8000/web/</span>. On GitHub Pages this works automatically.";
    return;
  }
  $("data-date").textContent = "Data: " + esc(DATA.season || "PvPoke rankings");
  $("app").classList.remove("hidden");
  renderAll();
}

/* ---------- Team candidates (deterministic; nothing invented) ---------- */
function teamOf(fmt, styleName) {
  const t = fmt.teams[styleName];
  return { label: styleName[0].toUpperCase() + styleName.slice(1), team: t, score: t.team_score, coverage: t.meta_coverage_pct };
}
function candidatesFor(fmtKey) {
  const fmt = DATA.formats[fmtKey];
  const list = STYLES.map((s) => teamOf(fmt, s));
  // Extra deterministic variations, assembled only from the format's top 10
  // by their PvPoke lead / switch / closer scores. No Pokemon outside the top 10.
  const top = fmt.top_10;
  const by = (role) => [...top].sort((a, b) => (b[role] ?? b.overall) - (a[role] ?? a.overall));
  const leads = by("lead"), switches = by("switch"), closers = by("closer");
  const seen = new Set(list.map((c) => [c.team.lead, c.team.switch, c.team.closer].map((m) => m.speciesId).sort().join("|")));
  for (let off = 0; off < 3; off++) {
    const pick = (arr, used) => arr.find((p) => !used.has(p.speciesId));
    const used = new Set();
    const lead = pick(leads.slice(off), used); if (lead) used.add(lead.speciesId);
    const sw = pick(switches.slice(off), used); if (sw) used.add(sw.speciesId);
    const cl = pick(closers.slice(off), used); if (cl) used.add(cl.speciesId);
    if (!lead || !sw || !cl) continue;
    const key = [lead, sw, cl].map((m) => m.speciesId).sort().join("|");
    if (seen.has(key)) continue;
    seen.add(key);
    const trio = { lead, switch: sw, closer: cl,
      team_score: Math.round(((lead.overall + sw.overall + cl.overall) / 3) * 10) / 10,
      meta_coverage_pct: null, shared_counter_penalty: null };
    list.push({ label: "Top-10 mix " + (list.length - 2), team: trio, score: trio.team_score, coverage: null });
  }
  return list;
}
function currentCandidate() {
  if (loadedTeam) return loadedTeam;
  if (boxMode) return boxCandidate();
  const list = candidatesFor(formatKey);
  return list[rerollIndex % list.length];
}
function boxCandidate() {
  const owned = ownedPool(formatKey);
  if (owned.length < 3) return null;
  const by = (role) => [...owned].sort((a, b) => (b[role] ?? b.overall) - (a[role] ?? a.overall));
  const used = new Set();
  const pick = (arr) => arr.find((p) => !used.has(p.speciesId));
  const lead = pick(by("lead")); if (lead) used.add(lead.speciesId);
  const sw = pick(by("switch")); if (sw) used.add(sw.speciesId);
  const cl = pick(by("closer")); if (cl) used.add(cl.speciesId);
  if (!lead || !sw || !cl) return null;
  const trio = { lead, switch: sw, closer: cl,
    team_score: Math.round(((lead.overall + sw.overall + cl.overall) / 3) * 10) / 10,
    meta_coverage_pct: null, shared_counter_penalty: null };
  return { label: "From my box", team: trio, score: trio.team_score, coverage: null };
}

/* ---------- Rendering ---------- */
function renderAll() {
  renderFormats();
  renderTeam();
  renderThreats();
  renderRankings();
  renderBox();
  renderSaved();
}
function fmtLabel(key) { return DATA.formats[key].label; }
function capText(fmt) { return fmt.cp_cap ? fmt.cp_cap + " CP" : "No CP cap"; }

function renderFormats() {
  $("format-grid").innerHTML = FORMAT_ORDER.map((key) => {
    const fmt = DATA.formats[key];
    const meta = FORMAT_META[key] || {};
    return `<button type="button" class="format-card ${key === formatKey ? "active" : ""}" data-fmt="${key}">
      <span class="fname">${esc(fmt.label)}</span>
      <span class="fmeta">${capText(fmt)} · #1 ${esc(fmt.top_10[0].name)} (${fmt.top_10[0].overall})</span>
      <span class="fdays">${esc(meta.days || "")}</span>
    </button>`;
  }).join("");
  document.querySelectorAll(".format-card").forEach((b) => b.addEventListener("click", () => {
    formatKey = b.dataset.fmt; rerollIndex = 0; style = "balanced"; loadedTeam = null; renderAll();
  }));
}

function teamCard(member, role, roleClass) {
  const chips = member.types.map((t) => `<span class="type-chip" style="background:${TYPE_COLORS[t] || "#888"}">${esc(t)}</span>`).join("");
  const pct = Math.max(0, Math.min(100, member.overall));
  return `<article class="team-card ${roleClass}">
    <span class="role-tag">${role}</span>
    <h3>${esc(member.name)}</h3>
    <div class="type-chips">${chips}</div>
    <div class="score-line">PvPoke overall <b>${member.overall}</b></div>
    <div class="score-bar"><span style="width:${pct}%"></span></div>
    <ul class="moves">${member.moveset.map((m, i) => `<li>${i === 0 ? "<b>Fast:</b> " : "<b>Charged:</b> "}${esc(m)}</li>`).join("")}</ul>
    <div class="stat-line">Stat product ${member.stats.product} · Atk ${member.stats.atk} · Def ${member.stats.def} · HP ${member.stats.hp}</div>
  </article>`;
}

function renderTeam() {
  const fmt = DATA.formats[formatKey];
  $("format-title").textContent = fmt.label;
  $("format-sub").textContent = capText(fmt) + " · " + (FORMAT_META[formatKey].days || "") +
    (fmt.note ? " · " + fmt.note : "");
  const activeStyle = (!boxMode && !loadedTeam && rerollIndex < STYLES.length) ? STYLES[rerollIndex] : null;
  $("style-pills").innerHTML = STYLES.map((s) =>
    `<button type="button" class="${s === activeStyle ? "active" : ""}" data-style="${s}">${s[0].toUpperCase() + s.slice(1)}</button>`).join("");
  document.querySelectorAll("#style-pills button").forEach((b) => b.addEventListener("click", () => {
    style = b.dataset.style; boxMode = false; loadedTeam = null; rerollIndex = STYLES.indexOf(style); renderAll();
  }));
  $("reroll-note").textContent = "Reroll cycles Balanced → Meta → Spice → Top-10 mixes. " +
    "Every variation is built only from this format's PvPoke top 10 — nothing is invented.";
  const cand = currentCandidate();
  if (!cand) {
    $("team-grid").innerHTML = "";
    $("team-label").textContent = "";
    $("team-summary").textContent = "";
    $("team-meta").textContent = "";
    return;
  }
  const t = cand.team;
  $("team-label").textContent = cand.label + " team · " + fmt.label;
  $("team-grid").innerHTML =
    teamCard(t.lead, "Lead", "") + teamCard(t.switch, "Safe Switch", "role-switch") + teamCard(t.closer, "Closer", "role-closer");
  const cov = cand.coverage == null ? "n/a" : cand.coverage + "%";
  $("team-summary").textContent = "Team score " + cand.score + " · Meta coverage " + cov +
    (t.shared_counter_penalty != null ? " · Shared-counter penalty " + t.shared_counter_penalty : "");
  $("team-meta").textContent = "Showing: " + cand.label + " · " + [t.lead.name, t.switch.name, t.closer.name].join(" / ");
}

/* ---------- Watch out for: type-chart plans ---------- */
function bestMoveVs(member, threat) {
  let best = null;
  for (const mv of member.moveset) {
    const type = MOVE_TYPE[mv];
    if (!type) continue;
    const m = eff(type, threat.types);
    if (!best || m > best.mult || (m === best.mult && type === member.moveset[0])) best = { move: mv, type, mult: m };
  }
  return best;
}
function worstHitFrom(threat, member) {
  let worst = { mult: 0, move: null };
  for (const mv of threat.moveset) {
    const type = MOVE_TYPE[mv];
    if (!type) continue;
    const m = eff(type, member.types);
    if (m > worst.mult) worst = { mult: m, move: mv };
  }
  return worst;
}
function planFor(threat, team) {
  const members = [ ["Lead", team.lead], ["Safe Switch", team.switch], ["Closer", team.closer] ];
  const scored = members.map(([role, m]) => {
    const best = bestMoveVs(m, threat);
    const incoming = worstHitFrom(threat, m);
    return { role, member: m, best, incoming };
  });
  scored.sort((a, b) => (b.best ? b.best.mult : 0) - (a.best ? a.best.mult : 0) || a.incoming.mult - b.incoming.mult);
  const answer = scored[0];
  const keepAway = scored.filter((s) => s.incoming.mult >= 2).map((s) => s.member.name + " (" + s.role + ")");
  let html = "";
  if (answer.best && answer.best.mult >= 2) {
    html += `<p><span class="answer">${esc(answer.member.name)} is your answer</span> — ${esc(answer.best.move)} ` +
      `(${esc(answer.best.type)}) hits ${esc(threat.name)} super-effectively.</p>`;
  } else if (answer.best) {
    html += `<p>No one on this team hits ${esc(threat.name)} super-effectively. Your best neutral option is ` +
      `<span class="answer">${esc(answer.member.name)}</span> with ${esc(answer.best.move)} — play for shields and energy, don't force the matchup.</p>`;
  } else {
    html += `<p>No usable move type is known for this team against ${esc(threat.name)} — play safe and swap to your bulkiest answer.</p>`;
  }
  if (answer.incoming.mult >= 2) {
    html += `<p><span class="danger">Careful:</span> ${esc(threat.name)} hits ${esc(answer.member.name)} super-effectively ` +
      `with ${esc(answer.incoming.move || "its charged moves")}. Shield that hit, or swap ${esc(answer.member.name)} out after it throws.</p>`;
  } else if (answer.incoming.mult <= 0.5) {
    html += `<p>${esc(answer.member.name)} resists ${esc(threat.name)}'s hardest hit, so you can usually save a shield here and farm energy.</p>`;
  } else {
    html += `<p>${esc(answer.member.name)} takes neutral damage from ${esc(threat.name)}, so one shield is usually enough to stay in.</p>`;
  }
  if (keepAway.length) {
    html += `<p><span class="danger">Keep away:</span> ${esc(keepAway.join(", "))} — ${esc(threat.name)} hits them super-effectively.</p>`;
  }
  html += `<p class="muted"><small>Type-chart based plan, not a full PvPoke simulation. In a real match, shields, energy and switch timing matter as much as typing.</small></p>`;
  return html;
}
function renderThreats() {
  const cand = currentCandidate();
  const box = $("threats");
  if (!cand) { box.innerHTML = "<p class='muted'>No team yet — build one from your box first.</p>"; return; }
  const fmt = DATA.formats[formatKey];
  const onTeam = new Set([cand.team.lead.speciesId, cand.team.switch.speciesId, cand.team.closer.speciesId]);
  const threats = fmt.top_10.filter((p) => !onTeam.has(p.speciesId));
  box.innerHTML = threats.map((p) =>
    `<details><summary><span>${esc(p.name)} <span class="mono">(${p.overall})</span></span><span>${p.types.map(esc).join(" / ")}</span></summary>
     <div class="plan">${planFor(p, cand.team)}</div></details>`).join("") ||
    "<p class='muted'>Your team already covers the whole top 10.</p>";
}

function renderRankings() {
  const fmt = DATA.formats[formatKey];
  $("rank-title").textContent = fmt.label;
  $("rank-body").innerHTML = fmt.top_10.map((p, i) =>
    `<tr><td class="mono">${i + 1}</td><td><b>${esc(p.name)}</b></td>
     <td>${p.types.map((t) => `<span class="type-chip" style="background:${TYPE_COLORS[t] || "#888"}">${esc(t)}</span>`).join(" ")}</td>
     <td class="mono">${p.overall}</td><td>${p.moveset.map(esc).join(" / ")}</td></tr>`).join("");
}

/* ---------- Box: name matching, CP, CSV/paste ---------- */
const FORM_WORDS = ["shadow","galarian","alolan","hisuian","mega","origin","primal","crowned","busted","complete","white","black","super","forme","form"];
function parseName(raw) {
  const lower = raw.toLowerCase().replace(/[’']/g, "");
  const forms = new Set();
  let s = lower;
  const paren = s.match(/\(([^)]+)\)/);
  if (paren) { paren[1].split(/[^a-z]+/).forEach((w) => { if (FORM_WORDS.includes(w)) forms.add(w); }); s = s.replace(/\([^)]+\)/g, " "); }
  const words = s.split(/[^a-z0-9]+/).filter(Boolean);
  const baseWords = [];
  for (const w of words) { if (FORM_WORDS.includes(w)) forms.add(w); else baseWords.push(w); }
  return { base: baseWords.join(" "), forms };
}
function matchPoolEntry(boxEntry, poolEntry) {
  const p = parseName(poolEntry.name);
  if (p.base !== boxEntry.base) return null;
  const sameForms = p.forms.size === boxEntry.forms.size && [...p.forms].every((f) => boxEntry.forms.has(f));
  if (sameForms) return { entry: poolEntry, certain: true };
  // Species matches but the form is missing or different on one side.
  return { entry: poolEntry, certain: false };
}
function poolFor(formatKey) {
  const fmt = DATA.formats[formatKey];
  const map = new Map();
  for (const p of fmt.top_10) map.set(p.speciesId, p);
  for (const t of Object.values(fmt.teams)) for (const r of ["lead","switch","closer"]) map.set(t[r].speciesId, t[r]);
  return [...map.values()];
}
function matchBoxEntry(boxEntry, formatKey) {
  let best = null;
  for (const p of poolFor(formatKey)) {
    const m = matchPoolEntry(boxEntry, p);
    if (m && (!best || (m.certain && !best.certain))) best = m;
  }
  return best;
}
function ownedPool(formatKey) {
  const fmt = DATA.formats[formatKey];
  const out = [];
  const seen = new Set();
  for (const b of box) {
    const m = matchBoxEntry(b, formatKey);
    if (!m) continue;
    if (fmt.cp_cap && b.cp != null && b.cp > fmt.cp_cap) continue; // over cap for this format
    if (seen.has(m.entry.speciesId)) continue;
    seen.add(m.entry.speciesId);
    out.push(m.entry);
  }
  return out;
}
function boxCountFor(formatKey) {
  const fmt = DATA.formats[formatKey];
  let n = 0, over = 0;
  for (const b of box) {
    const m = matchBoxEntry(b, formatKey);
    if (!m) continue;
    if (fmt.cp_cap && b.cp != null && b.cp > fmt.cp_cap) { over++; continue; }
    n++;
  }
  return { n, over };
}
function parseBoxText(text) {
  const added = [];
  for (const line of text.split(/\r?\n/)) {
    const t = line.trim();
    if (!t) continue;
    const parts = t.split(",").map((s) => s.trim()).filter(Boolean);
    const name = parts[0];
    let cp = null;
    for (const part of parts.slice(1)) { const num = parseInt(part.replace(/[^0-9]/g, ""), 10); if (!isNaN(num)) { cp = num; break; } }
    const parsed = parseName(name);
    added.push({ raw: name, name, cp, base: parsed.base, forms: [...parsed.forms] });
  }
  return added;
}
function parseCSV(text) {
  const rows = [];
  let row = [], cur = "", inQ = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (inQ) {
      if (c === '"') { if (text[i + 1] === '"') { cur += '"'; i++; } else inQ = false; }
      else cur += c;
    } else if (c === '"') inQ = true;
    else if (c === ",") { row.push(cur); cur = ""; }
    else if (c === "\n" || c === "\r") { if (cur !== "" || row.length) { row.push(cur); rows.push(row); } row = []; cur = ""; if (c === "\r" && text[i + 1] === "\n") i++; }
    else cur += c;
  }
  if (cur !== "" || row.length) { row.push(cur); rows.push(row); }
  const clean = rows.map((r) => r.map((s) => s.trim())).filter((r) => r.some((s) => s));
  if (!clean.length) return [];
  const header = clean[0].map((s) => s.toLowerCase());
  const hasHeader = header.some((h) => ["name","pokemon","species"].includes(h));
  const idx = (names, fallback) => { const i = header.findIndex((h) => names.includes(h)); return i >= 0 ? i : fallback; };
  const nameI = hasHeader ? idx(["name","pokemon","species"], 0) : 0;
  const cpI = hasHeader ? idx(["cp","combat power"], 1) : 1;
  const formI = hasHeader ? idx(["form","forme","variant"], -1) : -1;
  const dataRows = hasHeader ? clean.slice(1) : clean;
  return dataRows.filter((r) => r[nameI]).map((r) => {
    let name = r[nameI];
    if (formI >= 0 && r[formI] && !/^(none|-|normal)$/i.test(r[formI]) && !name.toLowerCase().includes(r[formI].toLowerCase())) {
      name += " (" + r[formI] + ")";
    }
    const cpNum = cpI >= 0 ? parseInt(String(r[cpI]).replace(/[^0-9]/g, ""), 10) : NaN;
    const parsed = parseName(name);
    return { raw: name, name, cp: isNaN(cpNum) ? null : cpNum, base: parsed.base, forms: [...parsed.forms] };
  });
}
function addToBox(entries) {
  let added = 0;
  for (const e of entries) {
    if (!e.base) continue;
    if (box.some((b) => b.base === e.base && b.forms.join() === e.forms.join() && b.cp === e.cp)) continue;
    box.push(e); added++;
  }
  saveJSON("pvp-box-v1", box);
  return added;
}
function renderBox() {
  $("box-chips").innerHTML = FORMAT_ORDER.map((key) => {
    const { n, over } = boxCountFor(key);
    const label = DATA.formats[key].label.replace(" League", "").replace(" (Great League Edition)", "");
    return `<button type="button" class="box-chip ${n === 0 ? "zero" : ""}" data-fmt="${key}" ${n === 0 ? "disabled" : ""}>${esc(label)}: ${n} owned${over ? ` · ${over} over cap` : ""}</button>`;
  }).join("");
  document.querySelectorAll(".box-chip").forEach((b) => b.addEventListener("click", () => {
    formatKey = b.dataset.fmt; rerollIndex = 0; renderAll();
  }));
  $("box-status").textContent = box.length ? box.length + " Pokémon in my box (saved in this browser)." : "Your box is empty. Paste names or upload a CSV to start.";
  $("box-list").innerHTML = box.map((b, i) => {
    const m = matchBoxEntry(b, formatKey);
    const flag = m ? (m.certain ? "" : ` <span class="flag">form unconfirmed</span>`) : ` <span class="flag">not in ${esc(fmtLabel(formatKey))} pool</span>`;
    const fmt = DATA.formats[formatKey];
    const over = fmt.cp_cap && b.cp != null && b.cp > fmt.cp_cap ? ` <span class="overcap">over ${fmt.cp_cap} CP cap</span>` : "";
    return `<li><span>${esc(b.name)}${b.cp != null ? ` · <span class="mono">${b.cp} CP</span>` : ""}${flag}${over}</span>
      <button type="button" class="btn ghost small" data-remove="${i}">Remove</button></li>`;
  }).join("");
  document.querySelectorAll("[data-remove]").forEach((btn) => btn.addEventListener("click", () => {
    box.splice(Number(btn.dataset.remove), 1); saveJSON("pvp-box-v1", box); renderAll();
  }));
  $("box-mode-note").textContent = boxMode
    ? "Box mode is ON for " + fmtLabel(formatKey) + " — teams use only Pokémon you own. Switch format or turn it off to return to the full meta pool."
    : "";
}

/* ---------- Saved teams ---------- */
function renderSaved() {
  const el = $("saved-list");
  if (!saved.length) { el.innerHTML = "<p class='muted'>No saved teams yet. Generate a team, name it above, and save it.</p>"; return; }
  el.innerHTML = saved.map((s, i) =>
    `<div class="saved-item"><h4>${esc(s.name)}</h4>
     <div class="muted">${esc(s.formatLabel)} · ${esc(s.styleLabel)} · saved ${esc(new Date(s.savedAt).toLocaleDateString())}</div>
     <div>${s.team.map((m) => esc(m)).join(" / ")}</div>
     ${s.note ? `<div class="note-text">${esc(s.note)}</div>` : ""}
     <div class="row"><button type="button" class="btn small" data-load="${i}">Load</button>
     <button type="button" class="btn ghost small" data-del="${i}">Delete</button></div></div>`).join("");
  document.querySelectorAll("[data-load]").forEach((b) => b.addEventListener("click", () => {
    const s = saved[Number(b.dataset.load)];
    formatKey = s.formatKey; style = s.styleKey; boxMode = false; rerollIndex = STYLES.indexOf(s.styleKey);
    loadedTeam = { label: "Saved team", team: s.teamMembers, score: s.teamMembers.team_score ?? null, coverage: null };
    renderAll();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }));
  document.querySelectorAll("[data-del]").forEach((b) => b.addEventListener("click", () => {
    saved.splice(Number(b.dataset.del), 1); saveJSON("pvp-saved-teams-v1", saved); renderSaved();
  }));
}

/* ---------- Actions ---------- */
function wireActions() {
  $("reroll-btn").addEventListener("click", () => {
    // Reroll cycles through the candidate list (Balanced -> Meta -> Spice ->
    // Top-10 mixes). In box mode there is one best box team per format, so
    // reroll just re-renders it. Any reroll clears a loaded saved team.
    loadedTeam = null;
    if (!boxMode) rerollIndex = (rerollIndex + 1) % candidatesFor(formatKey).length;
    renderAll();
  });
  $("copy-btn").addEventListener("click", async () => {
    const cand = currentCandidate();
    if (!cand) return;
    const t = cand.team;
    const text = `${DATA.formats[formatKey].label} — ${cand.label} team\n` +
      `Lead: ${t.lead.name} — ${t.lead.moveset.join(" / ")}\n` +
      `Safe Switch: ${t.switch.name} — ${t.switch.moveset.join(" / ")}\n` +
      `Closer: ${t.closer.name} — ${t.closer.moveset.join(" / ")}\n` +
      `Team score ${cand.score} · Data: PvPoke (pvpoke.com)`;
    try { await navigator.clipboard.writeText(text); $("copy-btn").textContent = "Copied ✓"; setTimeout(() => { $("copy-btn").textContent = "Copy team"; }, 1500); }
    catch (e) { window.prompt("Copy this team:", text); }
  });
  $("save-btn").addEventListener("click", () => {
    const cand = currentCandidate();
    if (!cand) return;
    const name = $("save-name").value.trim() || (DATA.formats[formatKey].label + " — " + cand.label + " team");
    saved.push({ name, note: "", formatKey, formatLabel: DATA.formats[formatKey].label,
      styleKey: style, styleLabel: cand.label,
      team: [cand.team.lead.name, cand.team.switch.name, cand.team.closer.name],
      teamMembers: cand.team, savedAt: new Date().toISOString() });
    saveJSON("pvp-saved-teams-v1", saved);
    $("save-name").value = "";
    renderSaved();
  });
  $("box-add-btn").addEventListener("click", () => {
    const n = addToBox(parseBoxText($("box-paste").value));
    $("box-paste").value = "";
    $("box-status").textContent = n ? "Added " + n + " Pokémon to your box." : "Nothing new added — check the names (one per line).";
    renderAll();
  });
  $("box-csv").addEventListener("change", async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    const n = addToBox(parseCSV(await file.text()));
    $("box-status").textContent = n ? "Added " + n + " Pokémon from " + file.name + "." : "No Pokémon found in that CSV — it needs a Name column.";
    e.target.value = "";
    renderAll();
  });
  $("box-clear-btn").addEventListener("click", () => {
    if (!box.length || window.confirm("Clear your whole box?")) { box = []; boxMode = false; saveJSON("pvp-box-v1", box); renderAll(); }
  });
  $("box-build-btn").addEventListener("click", () => {
    const owned = ownedPool(formatKey);
    if (owned.length < 3) {
      $("box-mode-note").textContent = "You own only " + owned.length + " eligible Pokémon for " + fmtLabel(formatKey) +
        " (need at least 3). Add more to your box — the team below is still the full meta pool.";
      boxMode = false; renderAll(); return;
    }
    boxMode = true; loadedTeam = null; renderAll();
  });
  $("box-off-btn").addEventListener("click", () => { boxMode = false; loadedTeam = null; renderAll(); });
}

wireActions();
loadData();
